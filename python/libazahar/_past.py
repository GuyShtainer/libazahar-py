"""Backwards debugging (``Rewind(debug=True)``, docs/USING.md 12x): the ordered history of what was sent to the guest,
its replay with a check that the replay went the same way, and ``emu.past``.

The history is kept per point in ``Journal.ops``: every request that can change the guest, in the order it was made,
and what came of it (stops, a crash, an unmapped access). A replay sends the same requests again from the point.

Nothing here imports emulator.py at the top: _rewind.py imports this module.
"""
from __future__ import annotations

import shutil
import sys
from array import array
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Tuple

from . import _abi, _hot, _split
from ._client import Wait
from ._journal import Journal, Point
from .errors import (ArgumentError, HostCrashed, HostError, HostTimeout, LibAzaharError, NeedsLazpyCore,
                     StateError)
from .inputs import Held, held_after
from .results import Change, PastFault, Place

if TYPE_CHECKING:
    from ._journal import Point
    from ._rewind import Rewinder

NOTE_EVERY = 10             # frames between two notes of the guest clock and the busy counts
MB = 1 << 20
_STORE = 128            # the most one instruction stores (VSTM of 16 doubles)
MAX_HITS = 64               # the most writes of one frame that get a stack
_FRAME_IGNORED = 0          # the frame word of a set_input record, which the host does not read
_DEBUG_STOPS = (_abi.AZH_STOP_BREAKPOINT, _abi.AZH_STOP_WATCHPOINT, _abi.AZH_STOP_THREAD_SWITCH)
_TO_STOP_FRAMES = 3                          # how far a run to a place may go past the frame it was in
_SLICE_PAGE = 4096
_MOVES = ("run", "step")                    # the entries after which the guest stands somewhere else
_PLACES = ("stop", "step")                  # what stop() goes back to
# the requests that are kept as they are; "run", "step", "set_input" and "save_state" have their own handling
_KEPT = frozenset(("write", "set_reg", "break", "watch", "set_input", "camera", "nfc_place", "nfc_remove", "lid_set",
                   "battery_set", "power_press", "slider", "steps", "voice_mask", "tex_watch", "cheat_set",
                   "calls_watch", "draw_watch", "net_mode", "home_resume", "home_close", "cover_watch",
                   "keyboard_answer", "keyboard_clear", "sd_fault", "hot"))
CHECK_CAUSES = ("likely causes (USING 10a): the app reads the network, the microphone or files that changed, or the "
                "emulator's state does not hold something the guest uses")


@dataclass
class Entry:
    """One thing that happened: ``kind`` is a worker op, or "stop", "crash" or "fault"; ``at`` is ``frame_total``
    when it happened. ``held`` is the input asked for before it (None: not known). A run holds the whole frames it ran,
    ``open`` 1 when it ended inside the next one, and how it ended. ``note`` is (cycles, busy or None) after a run."""

    kind: str
    at: int
    args: tuple = ()
    held: Optional[Held] = None
    frames: int = 0
    open: int = 0
    stopped: str = ""
    note: Optional[tuple] = None             # of a step: the steps it took
    data: Any = None                         # None: not known yet, a replay fills it in
    mark: Optional[tuple] = None             # a run that ends at a place the past went to: see Walk._marked


class Diverged(Exception):
    def __init__(self, first: int, last: int, what: str) -> None:
        super().__init__(f"the replay went another way between frame {first} and {last}: {what}")
        self.first, self.last = first, last


class _Found(Exception):
    """A walk has reached what it looked for."""


def _raw_of(payload: Any) -> "_abi.Result":
    return _abi.Result.from_buffer_copy(payload[0] if isinstance(payload, tuple) else payload)


def _stop_data(raw: "_abi.Result") -> tuple:
    return (raw.stop_reason, raw.stop_pc, raw.stop_tid)


def _crash_data(raw: "_abi.Result") -> Optional[tuple]:
    if not raw.err_type:
        return None
    return (raw.err_type.decode("utf-8", "replace"), raw.err_pc, raw.err_lr, raw.err_tid)


class Recorder:
    """Stands between the Emulator and its worker and puts what changes the guest into the newest point's history."""

    def __init__(self, rewinder: "Rewinder") -> None:
        self._rewinder = rewinder
        client = rewinder._emu._client
        self.send = client.request                  # past the history: what the replay uses
        self.quiet = False
        client.request = self.request               # type: ignore[method-assign]
        self._counts: Optional[bool] = None

    def counts(self) -> bool:
        """The core can count the debugger's hits (lazpy.13) here: it needs ``exact_watch``."""
        if not self._rewinder._emu._exact_watch:
            return False
        if self._counts is None:
            try:
                self.send("past_read", (_abi.AZH_PAST_STATUS, 0, 1), Wait(total=self._rewinder._emu.timeout))
                self._counts = True
            except NeedsLazpyCore:
                self._counts = False
        return self._counts

    def request_send(self, op: str, args: tuple) -> Any:
        """A request that goes into the history."""
        return self.request(op, args, Wait(total=self._rewinder._emu.timeout))[1]

    def request(self, op: str, args: Any, wait: Wait, frame_before: int = 0) -> Tuple[str, Any]:
        journal = None if self.quiet else self._rewinder._journal()
        if journal is None or (op != "run" and op != "step" and op != "save_state" and op not in _KEPT):
            return self.send(op, args, wait, frame_before=frame_before)
        emu = self._rewinder._emu
        at, held = emu.frame_total, emu._held
        if op in _MOVES and self.counts():
            # A breakpoint that stops ends its block of translated code, a counted one does not, and the two differ in
            # guest time. So a run with breakpoints or watchpoints counts their hits from the start: its replay can
            # count too.
            on = bool(len(emu.breakpoints) or len(emu.watchpoints))
            self.send("past_aim", (on, 1, 0, 0, 0), Wait(total=emu.timeout))
        try:
            reply = self.send(op, args, wait, frame_before=frame_before)
        except LibAzaharError:
            if op in _MOVES:
                self._rewinder._break("a refused run")
            raise
        kind, payload = reply
        if op == "run":
            self._ran(journal, at, held, tuple(args), kind, payload)
        elif op == "step":
            raw = _raw_of(payload[0])
            if raw.stop_reason == _abi.AZH_STOP_CALL:
                self._rewinder._break("a call stop")
            else:
                self._add(journal, Entry("step", at, tuple(args), held, note=payload[1], data=_stop_data(raw)))
        else:
            self._add(journal, Entry(op, at, tuple(args), held), len(args[1]) if op == "write" else 0)
        return reply

    def _ran(self, journal: Any, at: int, held: Held, args: tuple, kind: str, payload: Any) -> None:
        if kind != "ok":
            self._rewinder._break("the app exited")
            return
        raw = _raw_of(payload)
        if raw.stop_reason == _abi.AZH_STOP_CALL:       # a replay has no call list and could not stop there again
            self._rewinder._break("a call stop")
            return
        stopped = _abi.STOP_NAMES.get(raw.stop_reason, str(raw.stop_reason))
        entry = Entry("run", at, args, held, raw.frames_run, raw.frame_open, stopped, data=_stop_data(raw))
        entry.note = self.note(bool(raw.frame_open))
        self._add(journal, entry, len(args[0]))
        end = self._rewinder._emu.frame_total
        if raw.stop_reason in _DEBUG_STOPS:
            self._add(journal, Entry("stop", end, data=_stop_data(raw)))
        crash = _crash_data(raw)
        if crash is not None:
            self._add(journal, Entry("crash", end, data=crash))
        if raw.fault_count > 0:
            self._add(journal, Entry("fault", end, data=(raw.fault_addr, raw.fault_kind)))

    def note(self, is_open: bool) -> tuple:
        wait = Wait(total=self._rewinder._emu.timeout)
        cycles = self.send("cycles", (), wait)[1]
        return (cycles, None if is_open else tuple(self.send("busy", (), wait)[1]))

    def _add(self, journal: Any, entry: Entry, data: int = 0) -> None:
        from ._journal import ENTRY_BYTES

        journal.ops.append(entry)
        journal.bytes += ENTRY_BYTES + data
        self._rewinder._weigh(journal)


class Watch:
    """A walk's watch on one value from the start of ``frame``: the writes it sees."""

    def __init__(self, frame: int, addr: int, length: int) -> None:
        self.frame, self.addr, self.length = frame, addr, length
        self.args = (_abi.AZH_DBG_ADD, addr, length, _abi.AZH_WATCH_WRITE)
        self.count = 0
        self.last: dict = {}                    # the newest write seen
        self.run: tuple = ()                    # the run (and frame of it) that ``here`` belongs to
        self.here: List[tuple] = []             # the stop data of the writes seen in it
        self.set = False
        self.stop_at: Optional[int] = None      # stay at this hit (1 is the first)
        self.stays = False                      # the walk that stays there: its watch is counted like the script's

    def touched(self, raw: "_abi.Result") -> bool:
        return (raw.stop_reason == _abi.AZH_STOP_WATCHPOINT and raw.stop_addr < self.addr + self.length
                and raw.stop_addr + max(raw.stop_size, 1) > self.addr)


class Walk:
    """One replay from ``point``. ``on_frame(frame)`` is called after every whole frame."""

    def __init__(self, rewinder: "Rewinder", point: "Point") -> None:
        self.r, self.point = rewinder, point
        self.emu = rewinder._emu
        self.agreed = point.frame                   # the last frame whose note was equal
        self.faults = False
        self.fault: Optional[PastFault] = None
        self.fault_data: Optional[tuple] = None
        self.watch: Optional[Watch] = None
        self.on_frame: Callable[[int], None] = lambda frame: None
        self.on_entry: Callable[[Entry], None] = lambda entry: None
        self.before_write: Callable[[], None] = lambda: None
        self.done: List[Entry] = []                 # what play() has sent whole
        self.running: Optional[Tuple[Entry, int]] = None    # the run being sent and the frame of it
        self.fresh: Optional[Tuple[Entry, int]] = None      # a frame of a run to turn the counting off before
        self.breaks: set = set()                    # the script's lists, as the history has them
        self.watches: set = set()                   # (addr, length, kind), as the core tells them apart

    def send(self, op: str, args: tuple) -> Any:
        return self.r.recorder.send(op, args, Wait(total=self.emu.timeout))[1]

    # ---- the start ----
    def enter(self) -> None:
        """Load the point and set what a load does not."""
        r, emu, point = self.r, self.emu, self.point
        r._enter(point)
        for addr in point.lists[0]:
            self.send("break", (_abi.AZH_DBG_ADD, addr))
        for addr, (length, kind) in sorted(point.lists[1].items()):
            self.send("watch", (_abi.AZH_DBG_ADD, addr, length, kind))
        self.send("set_input", (point.held.as_record(_FRAME_IGNORED),))
        emu._held = point.held
        self.breaks = set(point.lists[0])
        self.watches = {(addr, length, kind) for addr, (length, kind) in point.lists[1].items()}

    def _listed(self, kind: str, args: tuple) -> None:
        """Follow a change of the script's lists."""
        action = args[0]
        where: set = self.breaks if kind == "break" else self.watches
        item: Any = args[1] if kind == "break" else tuple(args[1:])
        if action == _abi.AZH_DBG_ADD:
            where.add(item)
        elif action == _abi.AZH_DBG_DEL:
            where.discard(item)
        else:
            where.clear()

    def _aim(self) -> None:
        """Before a run or a step: count the hits when the first run counted them."""
        if not self.r.recorder.counts():
            return
        on = bool(self.breaks or self.watches or (self.watch is not None and self.watch.set and self.watch.stays))
        self.send("past_aim", (on, 1, 0, 0, 0))

    # ---- the history ----
    def replay(self, ops: List[Entry]) -> None:
        """Play a whole stretch."""
        self.play(ops)

    def play(self, ops: List[Entry], target: Optional[int] = None) -> List[Entry]:
        """Send ``ops`` again, up to the end of frame ``target`` when given; return the history of what was sent."""
        done = self.done
        emu = self.emu
        for entry in ops:
            if target is not None and emu.frame_total >= target and not emu._frame_is_open():
                break
            if entry.kind == "run":
                done.append(self._run(entry, target))
                if done[-1] is not entry:
                    break
                continue
            done.append(entry)
            if entry.kind == "step":
                self._step(entry)
            elif entry.kind == "write":
                self.before_write()
                self.send(entry.kind, entry.args)
            elif entry.kind == "save_state":
                self._save_again()
            elif entry.kind in _KEPT:
                self.send(entry.kind, entry.args)
                if entry.kind in ("break", "watch"):
                    self._listed(entry.kind, entry.args)
                if entry.kind == "watch" and self.watch is not None:
                    self.watch.set = False          # the script's change may have taken it off: set it again
                if entry.kind == "set_input":
                    emu._held = Held(*entry.args[0][1:])
                elif entry.kind == "camera":
                    cam, rgb, width, height = entry.args
                    self.r._pictures[cam] = (rgb, width, height)
                else:
                    self.r._note_control(entry.kind, entry.args)
            self.on_entry(entry)
        return done

    def _bytes(self) -> Optional[bytes]:
        """The watched bytes now; None where they are not mapped."""
        watch = self.watch
        assert watch is not None
        try:
            self.emu._drop_domains()
            return bytes(self.emu.memory.read(watch.addr, watch.length))
        except ArgumentError:
            return None

    def _users(self) -> bool:
        """The script has this very watch set right now in the history: it stays where it is."""
        watch = self.watch
        assert watch is not None
        theirs = self.point.lists[1].get(watch.addr)
        for entry in self.done:
            if entry.kind == "watch":
                action, addr, length, kind = entry.args
                if action == _abi.AZH_DBG_ADD and addr == watch.addr:
                    theirs = (length, kind)
                elif action != _abi.AZH_DBG_ADD and (action != _abi.AZH_DBG_DEL or addr == watch.addr):
                    theirs = None
        return theirs == watch.args[2:]

    def _stands(self) -> Tuple[Optional[int], Optional[int]]:
        """The pc and thread a step will start from: read before it, as the script may have moved the pc. Nones where no
        thread is current: a step still works there."""
        try:
            regs = self.emu.regs()
        except ArgumentError:
            return None, None
        return regs.pc, regs.tid

    def _step(self, entry: Entry) -> None:
        """A step again. While a value is watched it is sent one instruction at a time and the value is compared after
        each: a watch hit inside a step would end it early. Other cores and timed events run during a step too, so such
        a hit is never exact."""
        emu, watch = self.emu, self.watch
        count = entry.args[0]
        start = emu.frame_total
        if watch is not None:
            if watch.set and not self._users():
                self.send("watch", (_abi.AZH_DBG_DEL, *watch.args[1:]))
                watch.set = False
            count = 1
        before = None if watch is None else self._bytes()
        restored = False
        self.running = (entry, 0)
        for k in range(1, entry.args[0] + 1 if watch is not None else 2):
            pc, tid = (None, None) if watch is None else self._stands()
            frame = emu.frame_total + 1
            self._aim()
            raw = _raw_of(self.send("step", (count,))[0])
            emu._stop, emu._open_frame = emu._stop_info(raw), raw.frame_open
            if watch is not None:
                after = self._bytes()
                # a counted stop puts the old value back, and going on stores again: one write, not two
                hit = after != before and not restored
                restored = watch.stays and after == before and watch.touched(raw)
                if (hit or restored) and frame >= watch.frame:
                    self.running = (entry, k)
                    if watch.touched(raw):              # the script's own watch met the write
                        pc, tid = raw.stop_pc, raw.stop_tid
                    self._found(raw, pc, False, tid, step=k)
                before = after
                if raw.stop_reason != _abi.AZH_STOP_FRAMES:
                    break
        if entry.data is not None and _stop_data(raw) != entry.data:
            raise Diverged(self.agreed, emu.frame_total, "a step ended at another place")
        self.running = None
        if emu.frame_total > start and not raw.frame_open:
            self.on_frame(emu.frame_total)

    def _save_again(self) -> None:
        """A save drains the guest, so a replay saves too, into a file that is deleted."""
        from ._rewind import _delete

        path = self.r._folder / "replayed-save"
        try:
            self.send("save_state", (str(path),))
        finally:
            _delete(path)

    def settle(self) -> None:
        """Do at the end of a stretch what the run did where its next point stands: save, then load what was saved."""
        from ._rewind import _delete

        path = self.r._folder / "replayed-save"
        try:
            self.send("save_state", (str(path),))
            self.r._load(Point(path, self.emu.frame_total, 0, 0, {}, Journal(self.emu.frame_total), {}, None))
        finally:
            _delete(path)

    @staticmethod
    def trimmed(entry: Entry, frames: int) -> Entry:
        """The first ``frames`` whole frames of a run."""
        step = _abi.AZH_INPUT_INTS
        records, kept = array("i", entry.args[0]), array("i")
        for start in range(0, len(records), step):
            if records[start] <= frames:
                kept.extend(records[start:start + step])
        args: Tuple[Any, ...] = (kept.tobytes(), entry.args[1])
        if len(entry.args) > 3:
            args += (None, tuple(event for event in entry.args[3] if event[0] <= frames))
        return Entry("run", entry.at, args, entry.held, frames, 0, "frames", data=(0, 0, 0))

    def _batch(self, entry: Entry) -> bytes:
        batch = _abi.Batch.from_buffer_copy(entry.args[1])
        batch.frames, batch.n_shots, batch.n_watch, batch.wall_limit_ms = 1, 0, 0, 0
        batch.sd_file = batch.sd_text = batch.debug_text = b""
        if self.faults:
            batch.stop_on_fault = 1
        return bytes(batch)

    def _piece(self, batch: bytes, records: "array[int]", events: tuple) -> "_abi.Result":
        """One run of at most one frame."""
        self._aim()
        return self._one(batch, records, events)

    def _one(self, batch: bytes, records: "array[int]", events: tuple) -> "_abi.Result":
        """The same, counting as it was last told to."""
        emu = self.emu
        request: Tuple[Any, ...] = (records.tobytes(), batch)
        if events:
            request += (None, events)
        before, prev = emu.frame_total, emu._held
        raw = _raw_of(self.send("run", request))
        emu._held = held_after(records, raw.frames_run + raw.frame_open, prev)
        emu._stop = emu._stop_info(raw) if raw.stop_reason in _DEBUG_STOPS else None
        emu._open_frame = raw.frame_open
        if _abi.STOP_NAMES.get(raw.stop_reason) == "app_crashed":
            emu._crashed = True
        for frame, kind, cam, width, height, data in events:
            if kind == 1:                                       # AZH_EV_CAMERA
                self.r._pictures[cam] = (data, width, height)
        if self.faults and raw.fault_count > 0:
            found = emu._fault(raw)
            self.fault_data = (raw.fault_addr, raw.fault_kind)
            self.fault = PastFault(before + 1, found.addr, found.kind, found.size, found.pc, emu._place(found.pc))
            raise _Found
        return raw

    def _rows(self, entry: Entry, k: int) -> "array[int]":
        """The input records of the k-th frame of a run, for a run of that one frame."""
        step = _abi.AZH_INPUT_INTS
        records, rows = array("i", entry.args[0]), array("i")
        for start in range(0, len(records), step):
            if records[start] == k:
                rows.extend((1, *records[start + 1:start + step]))
        return rows

    @staticmethod
    def _events(entry: Entry, k: int) -> tuple:
        events = entry.args[3] if len(entry.args) > 3 else ()
        return tuple((1, *event[1:]) for event in events if event[0] == k)

    def _alone(self, on: bool) -> None:
        """A walk that lists more than the script does drops it (``on``) and lists it again."""

    def _add(self, op: str, args: tuple) -> None:
        """List an item of the walk's own; a clear refusal when the script's lists leave no place for it."""
        try:
            self.send(op, args)
        except ArgumentError as exc:
            what = "breakpoints" if op == "break" else "watchpoints"
            raise ArgumentError(f"going back needs a free place in the list of {what}: remove one ({exc})") from exc

    def _marked(self, entry: Entry) -> Entry:
        """A run of a part of one frame that ends at a place the past went to. ``mark`` is ("hit", class, addr, length,
        m): the m-th counted hit, or ("slice", n, ticks, pc): ``ticks`` into the n-th slice from here, or with a pc,
        before the first instruction of that slice, which is at ``pc``."""
        self.running = (entry, 1)
        mark = entry.mark
        assert mark is not None
        batch, rows, events = self._batch(entry), self._rows(entry, 1), self._events(entry, 1)
        closed = 0                  # the frames that ended on the way to the place
        self._restart()     # hits and slices are numbered from this frame's start, however the walk got here
        if mark[0] == "hit":
            self.send("past_aim", (True, mark[4], 0, 0, _abi.AZH_PAST_FAULTS if mark[1] == "f" else 0))
            raw, closed = self._to_stop(batch, rows, events)
        else:
            _, nth, ticks, pc = mark
            if pc is None:
                self.send("past_aim", (True, 0, nth, ticks, 0))
                raw, closed = self._to_stop(batch, rows, events)
            else:
                if nth:                                 # to the end of the slice before it
                    self.send("past_aim", (True, 0, nth - 1, 0xFFFFFFFF, 0))
                    _, closed = self._to_stop(batch, rows, events)
                    rows, events = array("i"), ()
                self._alone(True)        # nothing but that instruction may stop the run
                if pc not in self.breaks:
                    self._add("break", (_abi.AZH_DBG_ADD, pc))
                self.send("past_aim", (True, 1, 0, 0, 0))
                raw, more = self._to_stop(batch, rows, events)
                closed += more
                if pc not in self.breaks:
                    self.send("break", (_abi.AZH_DBG_DEL, pc))
                self._alone(False)
        if raw.stop_reason not in _DEBUG_STOPS or (entry.data is not None and _stop_data(raw) != entry.data):
            raise Diverged(self.agreed, self.emu.frame_total, "a run stopped at another place")
        entry.data = _stop_data(raw)
        entry.frames, entry.open = closed, raw.frame_open
        self.running = None
        return entry

    def _restart(self) -> None:
        """Counting off. Turning it on again drops the translated code, so what follows runs the same way whether the
        walk counted before this place or not."""
        self.send("past_aim", (False, 0, 0, 0, 0))

    def listed(self) -> List[tuple]:
        """The turns counted since the counting last began, as (number, thread, core, ticks), numbered as a slice mark
        counts them."""
        out: List[tuple] = []
        while True:
            rows = self.send("past_read", (_abi.AZH_PAST_SLICES, len(out), _SLICE_PAGE))
            if not rows:
                return out
            out.extend(rows)

    def _to_stop(self, batch: bytes, records: "array[int]", events: tuple) -> Tuple["_abi.Result", int]:
        """Run parts until the debugger stops one; return it and how many frames ended. A stop or a slice in a frame's
        last turns moves what follows into the next run, so one frame may not be enough."""
        closed = 0
        for _ in range(_TO_STOP_FRAMES):
            raw = self._one(batch, records, events)
            records, events = array("i"), ()
            if not raw.frame_open:
                closed += 1
                self.on_frame(self.emu.frame_total)
            if raw.stop_reason in _DEBUG_STOPS:
                break
        return raw, closed

    def _run(self, entry: Entry, target: Optional[int]) -> Entry:
        if entry.mark is not None:
            return self._marked(entry)
        emu = self.emu
        batch = self._batch(entry)
        total = entry.frames + entry.open
        ended = entry.stopped in ("app_crashed", "app_ended")
        cut = None                  # the whole frames of this run that are wanted, when not all of it is
        end = entry.at + entry.frames
        if target is not None and (target < end or (entry.open and target == end)):
            cut = max(target - entry.at, 1)
        for k in range(1, total + 1 + (2 if ended else 0)):
            self.running = (entry, k)
            rows, now = self._rows(entry, k), self._events(entry, k)
            watch = self.watch
            if watch is not None and not watch.set and emu.frame_total + 1 >= watch.frame:
                self.send("watch", watch.args)
                watch.set = True
            if self.fresh is not None and self.fresh == (entry, k):     # count this frame's turns from its start
                self._restart()
                self.send("past_aim", (True, int(bool(self.breaks or self.watches)), 0, 0, 0))
                raw = self._one(batch, rows, now)
            else:
                raw = self._piece(batch, rows, now)
            while watch is not None and watch.set and watch.touched(raw):
                self._hit(raw)
                if not raw.frame_open or (k == total and entry.open and _stop_data(raw) == entry.data):
                    break
                raw = self._piece(batch, array("i"), ())
            done = _abi.STOP_NAMES.get(raw.stop_reason, "")
            if not raw.frame_open:
                self.on_frame(emu.frame_total)
            if ended and done == entry.stopped:
                break
            expected_open = bool(entry.open) and k == total
            if not ended and bool(raw.frame_open) != expected_open and entry.stopped != "fault":
                raise Diverged(self.agreed, entry.at + k, f"a run stopped where it did not before ({done})")
            if cut is not None and k >= cut:
                return self.trimmed(entry, cut)
        else:
            if ended:
                raise Diverged(self.agreed, emu.frame_total, "the app did not end as it did before")
        if entry.open and not ended and _stop_data(raw) != entry.data:
            raise Diverged(self.agreed, entry.at + total, "a run stopped at another place")
        if entry.note is not None:
            self._compare_note(entry)
        self.running = None
        return entry

    def _hit(self, raw: "_abi.Result") -> None:
        stop = self.emu._stop_info(raw)
        self._found(raw, stop.pc, stop.pc_exact, stop.tid)

    def _found(self, raw: "_abi.Result", pc: Optional[int], exact: bool, tid: Optional[int], step: int = 0) -> None:
        emu, watch = self.emu, self.watch
        assert watch is not None and self.running is not None
        watch.count += 1
        run = (id(self.running[0]), self.running[1])
        if run != watch.run:
            watch.run, watch.here = run, []
        watch.here.append(_stop_data(raw))
        stack = tuple(emu.backtrace(tid)) if tid is not None and watch.count <= MAX_HITS else ()
        watch.last = {"frame": emu.frame_total + (1 if raw.frame_open else 0), "pc": pc, "exact": exact, "tid": tid,
                      "stack": stack, "data": _stop_data(raw), "bytes": self._bytes(), "step": step}
        if watch.stop_at == watch.count:
            raise _Found

    def _compare_note(self, entry: Entry) -> None:
        cycles, busy = self.r.recorder.note(bool(entry.open))
        expected_cycles, expected_busy = entry.note                 # type: ignore[misc]
        end = entry.at + entry.frames
        if cycles != expected_cycles:
            raise Diverged(self.agreed, end, "the guest clock differs")
        if busy is not None and expected_busy is not None and busy != expected_busy:
            raise Diverged(self.agreed, end, "the time the cores were busy differs")
        self.agreed = end

    # ---- the check ----
    def fingerprint(self) -> dict:
        emu = self.emu
        emu._drop_domains()
        windows = tuple((d.base, d.size) for d in emu.memory.domains() if not d.name.startswith("dsp"))
        return self.send("fingerprint", (windows,))

    def compare(self, expected: dict, settle: bool = False) -> None:
        if settle:
            self.settle()
        found = self.fingerprint()
        what = differs(expected, found)
        if what is not None:
            raise Diverged(self.agreed, self.emu.frame_total, what)


def _below(emu: Any) -> dict:
    """At an exact watch stop: the bytes under the word it stopped at, as far down as one instruction's store can reach
    in its page, with the stop's pc."""
    stop = emu._stop
    if stop is None or stop.reason != "watchpoint" or not stop.pc_exact:
        return {}
    low = max(stop.addr - _STORE, stop.addr & ~0xFFF)
    return {"below": (stop.pc, low, emu.memory.read(low, stop.addr - low))} if stop.addr > low else {}


def differs(expected: dict, found: dict) -> Optional[str]:
    """The first difference of two fingerprints in words, or None."""
    if sorted(expected["memory"]) != sorted(found["memory"]):
        return "the mapped memory differs"
    for base, digests in sorted(expected["memory"].items()):
        other = found["memory"][base]
        for index, digest in enumerate(digests):
            if digest != other[index]:
                return f"memory differs in the MiB at {base + index * MB:#x}"
    if sorted(expected["threads"]) != sorted(found["threads"]):
        return "the threads differ"
    for tid, words in sorted(expected["threads"].items()):
        if words != found["threads"][tid]:
            return f"the registers of thread {tid} differ"
    if expected["cycles"] != found["cycles"]:
        return "the guest clock differs"
    return None


class Past:
    """``emu.past``: what already happened, for an ``Emulator(rewind=Rewind(debug=True))``. Every call replays from
    the saved points and leaves the guest where it was, unless ``go=True`` or :meth:`stop` says otherwise."""

    def __init__(self, rewinder: "Rewinder") -> None:
        self._r = rewinder

    # ---- shared ----
    def _ready(self, what: str) -> Any:
        emu = self._r._emu
        emu._live()
        emu._refuse_in_group()
        _split.refuse_in_callback(emu, what)
        emu._refuse_read_only(what)         # a load would fail half way and leave the emulator closed
        emu._send_kept()
        return emu

    def _other_title(self, point: "Point") -> bool:
        now = self._r._emu._title_now
        return point.title is not None and now is not None and point.title != now

    def _check_room(self, needed: int) -> None:
        emu = self._r._emu
        free = shutil.disk_usage(emu.workdir).free
        if free < needed:       # the host empties the live SD folder before it copies a point's
            raise emu._client.annotate(StateError(
                f"not enough free space to put the SD folder back: {-(-needed // MB)} MB needed, "
                f"{free // MB} MB free; nothing was changed"))

    def _search(self, look: Callable[[Walk, List[Entry], Callable[[], None]], Any],
                make: Callable[["Rewinder", "Point"], Walk] = Walk) -> Any:
        """Call ``look(walk, ops, check)`` for one stretch after another, newest first, until it returns something
        else than None; ``check()`` compares the end of the stretch. The guest is put back afterwards."""
        r, emu = self._r, self._r._emu
        client = emu._client
        here = r._here()
        newest = r.ring.points[-1]
        if here is None and (newest.journal.broken_at is not None or self._other_title(newest)):
            # no way back to where the guest stands: refused before anything is loaded
            raise client.annotate(StateError(f"{self._cannot()}; no point can be saved where the guest stands"))
        self._check_room(max(point.sd_bytes for point in r.ring.points))
        self.other_title = False
        saved = (emu._stop, emu._open_frame, emu._held, emu._crashed, client._crash)
        emu._drop_domains()
        self._quiet(r, True)
        failed: Optional[StateError] = None
        now_print: Optional[dict] = None
        try:
            if here is None:                                    # no point can be saved here
                below = _below(emu)                             # read before anything is loaded
                now_print = {**Walk(r, r.ring.points[-1]).fingerprint(), **below}
            index = len(r.ring.points) - (1 if here is None else 2)
            answer = None
            while answer is None and index >= 0:
                point = r.ring.points[index]
                if point.journal.broken_at is not None:
                    break
                if self._other_title(point):        # the core refuses its state
                    self.other_title = True
                    break
                if now_print is not None and index == len(r.ring.points) - 1:
                    end = now_print
                else:
                    loaded = Walk(r, r.ring.points[index + 1])
                    loaded.enter()
                    end = loaded.fingerprint()
                settles = index + 1 < len(r.ring.points)        # the run saved and loaded a point at its end
                walk = make(r, point)
                try:
                    walk.enter()
                    answer = look(walk, point.journal.ops, lambda: walk.compare(end, settles))
                except Diverged as exc:
                    failed = StateError(f"{exc}; {CHECK_CAUSES}")
                    raise
                index -= 1
            return answer, r.ring.points[max(index, 0)].frame
        except Diverged as exc:
            failed = failed or StateError(f"{exc}; {CHECK_CAUSES}")
            raise client.annotate(failed)
        finally:
            try:
                if not client.closed and not client.reply_pending:
                    self._put_back(here, saved, now_print)
            finally:
                self._quiet(r, False)

    def _put_back(self, here: Optional["Point"], saved: tuple, now_print: Optional[dict]) -> None:
        r, emu = self._r, self._r._emu
        if here is not None:
            walk = Walk(r, here)
            walk.enter()
        else:
            point = r.ring.points[-1]
            walk = Walk(r, point)
            walk.enter()
            try:
                walk.play(point.journal.ops)
                if now_print is not None:
                    walk.compare(now_print)
            except Diverged as exc:
                # the guest is left at the last frame at which the replay was still equal
                at = max(point.frame + 1, exc.first)
                walk = Walk(r, point)
                walk.enter()
                ops = walk.play(point.journal.ops, at)
                r._busy = r.recorder.quiet = False
                self._stand(len(r.ring.points) - 1, ops, "a replay that went another way")
                raise emu._client.annotate(StateError(f"{exc}; {CHECK_CAUSES}; the guest now stands at frame "
                                                      f"{emu.frame_total}")) from exc
        emu._stop, emu._open_frame, emu._held, emu._crashed, emu._client._crash = saved
        walk.send("set_input", (emu._core_held().as_record(_FRAME_IGNORED),))     # a walk leaves ``_sent`` alone
        if here is not None:
            r._user_lists(walk.send, walk.point.lists)
        r._after_walk()

    def _stand(self, index: int, ops: List[Entry], why: Optional[str] = None) -> None:
        """The guest was walked from point ``index`` through ``ops``: that is now all the history there is."""
        r, emu = self._r, self._r._emu
        point = r.ring.points[index]
        now = emu.frame_total + (1 if emu._frame_is_open() else 0)
        wanted = point.journal.wanted_at(now) if now > point.frame else point.wanted
        old = point.journal.ops
        if ops and len(ops) < len(old) and old[len(ops) - 1] is ops[-1]:
            # what was asked at this place, and not what a later run asked in the same open frame
            after = next((entry for entry in old[len(ops):] if entry.kind in (*_MOVES, "set_input")), None)
            if after is not None and after.held is not None:
                wanted = after.held
        r._truncate(index, emu.frame_total, ops)
        # the walk left the core's state in ``_held``; the asked one comes from the history
        emu._take_input(wanted)
        r._settle_at(emu.frame_total)
        if why:
            r._break(why)
        r._user_lists(r.recorder.request_send, point.lists, ops)

    @staticmethod
    def _quiet(r: "Rewinder", on: bool) -> None:
        r._busy = r.recorder.quiet = on
        _hot.hold(r._emu, on)               # frames that are run again are not counted twice
        if on:
            r._keep_files = True
        elif not r._emu._client.closed and not r._emu._client.reply_pending:
            r._keep_files = False

    def _cannot(self) -> str:
        oldest = self._r.ring.points[0].frame if self._r.ring.points else self._r._emu.frame_total
        why = self._r._why
        return f"cannot go back past frame {oldest}" + (f": {why}" if why else ": no older point is kept")

    # ---- the questions ----
    def changed(self, addr: Any, length: int = 4, *, go: bool = False) -> Change:
        """The write that last changed the ``length`` (1..4096) bytes at ``addr`` (an address or ``NAME+OFFSET``),
        judged by their value at the end of each frame: see :class:`~libazahar.Change`. ``go=True`` leaves the guest at
        that write (registers and memory as before it) and forgets what came after. StateError without a kept
        past, or when the replay goes another way."""
        emu = self._ready("past.changed")
        address = emu._address(addr)
        if isinstance(length, bool) or not isinstance(length, int) or not 1 <= length <= 4096:
            raise ArgumentError(f"length must be an integer 1..4096, got {length!r}")

        def value() -> Optional[bytes]:
            try:
                emu._drop_domains()
                return bytes(emu.memory.read(address, length))
            except ArgumentError:
                return None

        now = value()
        if now is None:
            raise ArgumentError(f"{address:#x}+{length} is not mapped now")

        ends: List[Optional[bytes]] = []                # the value at the newest frame end

        def look(walk: Walk, ops: List[Entry], check: Callable[[], None]) -> Any:
            last = [value()]
            before: List[Optional[bytes]] = [None]
            found: List[tuple] = []                     # (frame, old, new, by the script)

            def seen(frame: int, script: bool) -> None:
                new = value()
                if new != last[0]:
                    found.append((frame, last[0], new, script))
                    last[0] = new

            walk.on_frame = lambda frame: seen(frame, False)
            def wrote(entry: Entry) -> None:            # only a write that changed it is the script's
                if entry.kind == "write":
                    new = value()
                    if new != before[0]:
                        found.append((emu.frame_total + (1 if emu._frame_is_open() else 0), last[0], new, True))
                        last[0] = new

            walk.before_write = lambda: before.__setitem__(0, value())
            walk.on_entry = wrote
            walk.play(ops)
            check()
            if not ends:
                ends.append(last[0])
            return (walk.point, found[-1]) if found else None

        answer, oldest = self._search(look)
        if answer is None and emu._frame_is_open() and ends and ends[0] != now:
            frame = emu.frame_total + 1
            return Change(frame, address, ends[0], now, "none", False, 0,
                          note=f"changed in the open frame {frame}: run() to end the frame, then ask again")
        if answer is None:
            past = "another title ran before" if self.other_title else self._r._why
            why = f" (cannot go back past it: {past})" if past else ""
            return Change(oldest, address, now, now, "none", False, 0,
                          note=f"not changed since frame {oldest}{why}")
        point, (frame, old, new, script) = answer
        if script:
            return Change(frame, address, old, new, "script", False, 0, note="your own write at the end of this frame")
        return self._writer(point, address, length, frame, old, new, now, go, value)

    def _writer(self, point: "Point", address: int, length: int, frame: int, old: Any, new: Any, now: bytes, go: bool,
                value: Callable[[], Optional[bytes]]) -> Change:
        r, emu = self._r, self._r._emu
        client = emu._client
        theirs = [(at, size, kind) for at, (size, kind) in point.lists[1].items()]
        theirs += [entry.args[1:] for entry in point.journal.ops
                   if entry.kind == "watch" and entry.args[0] == _abi.AZH_DBG_ADD]
        for at, size, kind in theirs:     # another watch over these bytes: its hits cannot be told from the writes
            if at < address + length and address < at + size \
                    and (at, size, kind) != (address, length, _abi.AZH_WATCH_WRITE):
                raise client.annotate(StateError(f"changed(): your watchpoint at {at:#x} is in the way; remove it "
                                                 "before the run, or ask with the same address, length and kind w"))
        def walk_frame(stop_at: Optional[int]) -> Tuple[Walk, Watch]:
            walk = Walk(r, r.ring.points[index])
            watch = walk.watch = Watch(frame, address, length)
            watch.stop_at = stop_at
            watch.stays = stop_at is not None
            walk.enter()

            def whole(at: int) -> None:
                if at >= frame:
                    raise _Found

            walk.on_frame = whole
            try:
                walk.play(ops)
            except _Found:
                pass
            return walk, watch

        saved = (emu._stop, emu._open_frame, emu._held, emu._crashed, client._crash)
        here = r._here()
        index = r.ring.points.index(point)
        ops = point.journal.ops
        emu._drop_domains()
        self._quiet(r, True)
        went = False
        now_print = None
        try:
            if here is None:
                now_print = Walk(r, r.ring.points[-1]).fingerprint()
            walk, watch = walk_frame(None)
            count, hit = watch.count, watch.last
            if count and hit["exact"] and not hit["step"] and hit["bytes"] != new:
                # a counted hit stops before the write: go there again and step over it to read what it wrote
                walk, watch = walk_frame(count)
                walk.send("step", (1,))
                hit = dict(hit, bytes=walk._bytes())
            if go and count:
                went = True
                walk, watch = walk_frame(count)
                hit = dict(watch.last, bytes=hit["bytes"])    # there the old value is back in memory
        except Diverged as exc:
            raise client.annotate(StateError(f"{exc}; {CHECK_CAUSES}")) from exc
        finally:
            if not client.closed and not client.reply_pending and not went:
                self._put_back(here, saved, now_print)
            self._quiet(r, False)
        if went:
            r._busy = True
            try:
                self._stay(index, walk, watch, hit)
                _split.changed(emu, "load", ())
            finally:
                r._busy = False
        if not count:
            return Change(frame, address, old, new, "unseen", False, 0,
                          note="no write by the app's code was seen at this address: a system call of another process, "
                               "a file or socket read done later, a second address of the same memory, the GPU and the "
                               "DSP are not seen")
        sure = count == 1 and hit["exact"] and hit["bytes"] == new and new == now
        notes = []
        if count > 1:
            notes.append(f"one of {count} writes in frame {frame}")
        if hit["step"]:
            notes.append("changed during your own step(): by this instruction, or by another thread or a device meanwhile")
        elif not hit["exact"]:
            notes.append("an exclusive store or a system call of this thread")
        if hit["bytes"] != new:
            notes.append("another write came after it that is not seen")
        elif new != now:
            notes.append("the value has changed since, though not at the end of a frame")
        return Change(frame, address, old, new, "store", sure, count, hit["pc"], emu._place(hit["pc"]),
                      hit["tid"], hit["stack"], "; ".join(notes))

    def _stay(self, index: int, walk: Walk, watch: Watch, hit: dict) -> None:
        """``walk`` stopped at ``hit``: make the history say so, and take the walk's watch off."""
        r, emu = self._r, self._r._emu
        assert walk.running is not None
        entry, k = walk.running
        if hit["step"]:             # written by a step of the script's: the guest stands after that instruction
            keep = list(walk.done[:-1])
            keep.append(Entry("step", entry.at, (hit["step"],), data=hit["data"]))
            self._stand(index, keep)
            return
        keep = list(walk.done)
        if k > 1:
            keep.append(walk.trimmed(entry, k - 1))
        at = hit["frame"] - 1
        rows = array("i")
        records = array("i", entry.args[0])
        step = _abi.AZH_INPUT_INTS
        for start in range(0, len(records), step):
            if records[start] == k:
                rows.extend((1, *records[start + 1:start + step]))
        args: Tuple[Any, ...] = (rows.tobytes(), entry.args[1])
        if len(entry.args) > 3:
            args += (None, tuple((1, *event[1:]) for event in entry.args[3] if event[0] == k))
        off = (_abi.AZH_DBG_DEL, *watch.args[1:])
        keep.append(Entry("watch", at, watch.args))
        for data in watch.here:     # a replay stops at every write: a run and a stop for each; the input once
            keep.append(Entry("run", at, args, None, 0, 1, "watchpoint", data=data))
            keep.append(Entry("stop", at, data=data))
            args = (b"", entry.args[1])
        walk.send("watch", off)
        keep.append(Entry("watch", at, off))
        self._stand(index, keep)

    def fault(self, *, go: bool = False) -> Optional[PastFault]:
        """The first access to memory that is not there, in the newest stretch that has one; None when no kept
        stretch has one. With core lazpy.13 and ``exact_watch`` ``pc`` is the instruction itself, and ``go=True``
        leaves the guest just before it and forgets what came after; else the guest is left as it was."""
        from ._reverse import Matcher, Reverse

        self._ready("past.fault")
        work = Reverse(self, "past.fault") if go else None
        counting = self._r.recorder.counts()
        answer = self._first_fault((Matcher("f", None),) if counting else ())
        if answer is None:
            return None
        fault, walk, ops = answer
        found = walk.first_fault if counting else None
        if found is None or not found.number:       # not counted, or made by a single step of the script's
            if work is None:
                return fault
            return replace(fault, note="go=True did not move the guest: the access was not counted, or a single step "
                                       "of yours made it")
        fault = replace(fault, pc=found.pc, function=self._r._emu._place(found.pc), pc_exact=found.exact)
        if work is not None:
            # to stand before the instruction: its own hit as a breakpoint's, met just before the access's
            matchers = (Matcher("b", found.pc), Matcher("f", fault.addr))
            _, walk, ops = self._first_fault(matchers)
            if walk.before_fault is None:
                raise self._r._emu._client.annotate(StateError("fault(go=True): the instruction was not met again"))
            work.visit((walk.point, ops, walk.before_fault), matchers, walk.known, True, lambda: None)
        return fault

    def _first_fault(self, matchers: tuple) -> Any:
        """(the fault, the walk that met it, its history) of the newest stretch that has one, or None. ``matchers``:
        what the walk counts, empty for a plain walk."""
        from ._reverse import Counted

        make: Callable[..., Walk] = Walk
        if matchers:
            make = lambda r, point: Counted(r, point, matchers)

        def look(walk: Walk, ops: List[Entry], check: Callable[[], None]) -> Any:
            walk.faults = True
            try:
                walk.replay(ops)
            except _Found:
                assert walk.running is not None
                after = next(i for i, entry in enumerate(ops) if entry is walk.running[0]) + 1
                for entry in ops[after:]:
                    if entry.kind in _MOVES:
                        break
                    if entry.kind == "fault" and entry.data != walk.fault_data:
                        raise Diverged(walk.agreed, walk.fault.frame, "another access was not there")
                return walk.fault, walk, ops
            check()
            return None

        return self._search(look, make)[0]

    def last(self, addr: Any, kind: str = "w", length: int = 4, *, go: bool = False) -> Place:
        """The last time before where the guest stands that the instruction at ``addr`` ran (``kind="x"``), or that
        the ``length`` bytes there were written ("w"), read ("r") or either ("rw"): see :class:`~libazahar.Place`,
        whose reason is "history_start" when no kept stretch has it. ``go=True`` leaves the guest just before that
        instruction and forgets what came after; else the guest is left as it was."""
        from ._reverse import Matcher, Reverse

        work = Reverse(self, "past.last")
        if kind not in ("x", "w", "r", "rw"):
            raise ArgumentError(f'kind must be "x", "w", "r" or "rw", got {kind!r}')
        if isinstance(length, bool) or not isinstance(length, int) or not 1 <= length <= 4096:
            raise ArgumentError(f"length must be 1..4096, got {length!r}")
        address = work.emu._address(addr)
        return work.last(Matcher("b", address) if kind == "x" else Matcher(kind, address, length), go)

    def cont(self) -> Place:
        """Run backwards to the last time before where the guest stands that one of ``emu.breakpoints`` or
        ``emu.watchpoints`` was hit, and leave the guest just before that instruction; with none, or none hit, at the
        oldest kept point (reason "history_start"). What came after is forgotten."""
        from ._reverse import Reverse

        return Reverse(self, "past.cont").cont()

    def step(self, n: int = 1) -> Place:
        """Back ``n`` instructions of the thread the guest stands in; what came after is forgotten."""
        from ._reverse import Reverse

        work = Reverse(self, "past.step")
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ArgumentError(f"n must be an integer 1 or more, got {n!r}")
        work.step_back(n)
        note = "placed by the thread's registers: other threads stood elsewhere" if work.loose else None
        return work._place("step", note=note)

    def stop(self, n: int = 1) -> int:
        """Back to the ``n``-th stop or step of your own before where the guest stands; return the frame. What came
        after is forgotten. StateError when there are not that many."""
        emu = self._ready("past.stop")
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ArgumentError(f"n must be an integer 1 or more, got {n!r}")
        r, client = self._r, emu._client
        places: List[Tuple[int, int]] = []
        current: set = set()                            # the places the guest has not moved away from
        first = len(r.ring.points) - 1
        while first > 0 and r.ring.points[first - 1].journal.broken_at is None:
            first -= 1
        for i in range(max(first, 0), len(r.ring.points)):
            for j, entry in enumerate(r.ring.points[i].journal.ops):
                if entry.kind in _MOVES:
                    for place in places:                # anything before a move is not where we stand
                        current.discard(place)
                if entry.kind in _PLACES and entry.mark is None:
                    places.append((i, j))
                    current.add((i, j))
        places = [place for place in places if place not in current]
        if len(places) < n:
            raise client.annotate(StateError(f"stop({n}): you have {len(places)} stops or steps before this place; "
                                             f"{self._cannot()}"))
        index, j = places[-n]
        self._walk_to(index, r.ring.points[index].journal.ops[:j + 1], None)
        return emu.frame_total

    def _walk_to(self, index: int, ops: List[Entry], target: Optional[int]) -> None:
        r, emu = self._r, self._r._emu
        client = emu._client
        point = r.ring.points[index]
        emu._check_title(point.title)
        self._check_room(point.sd_bytes)
        emu._drop_domains()
        self._quiet(r, True)
        walk = Walk(r, point)
        failure: Optional[Diverged] = None
        done: Optional[List[Entry]] = None
        before = (emu.frame_total, emu._held, emu._sent, emu._sent_frame)
        try:
            walk.enter()
            before = (-1, None, None, None)
            try:
                done = walk.play(ops, target)
            except Diverged as exc:
                failure, done = exc, walk.done
        finally:
            if not client.closed and not client.reply_pending:
                self._quiet(r, False)
                r._busy = True                      # our own changes below are not news to the cutter
                try:
                    self._stand(index, done if done is not None else [],
                                "a replay that went another way" if failure or done is None else None)
                    if before[0] == emu.frame_total:    # the load was refused: the guest and its input are as they were
                        emu._held, emu._sent, emu._sent_frame = before[1:]
                        walk.send("set_input", (emu._core_held().as_record(_FRAME_IGNORED),))
                    _split.changed(emu, "load", ())
                finally:
                    r._busy = False
        if failure is not None:
            raise client.annotate(StateError(f"{failure}; {CHECK_CAUSES}; now at frame {emu.frame_total}"))

    def back(self, target: int) -> None:
        """What ``emu.back()`` does with a kept past: the guest at the end of frame ``target``."""
        r = self._r
        point = r.ring.find(target)
        assert point is not None
        self._walk_to(r.ring.points.index(point), point.journal.ops, target)


def check_boot(options: Any, sd_links: Any) -> None:
    """What does not go with ``Rewind(debug=True)``: ArgumentError."""
    pairs = dict(options.items() if hasattr(options, "items") else options or ())
    if pairs.get("citra_use_cpu_jit") == "disabled":
        raise ArgumentError("backwards debugging does not go with the interpreter (citra_use_cpu_jit=disabled): "
                            "it has no breakpoints")
    if sys.platform == "win32" and sd_links:
        raise ArgumentError("backwards debugging does not go with sd_links= on Windows: a load cannot put links back")
