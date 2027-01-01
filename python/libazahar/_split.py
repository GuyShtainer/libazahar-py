"""The batch splitter: a run cut into parts so that code can act between two frames (docs/plans/phase-20.md section 2).

A :class:`Cutter` is attached to an Emulator; while one is, ``Emulator.run`` goes through :func:`run`. The state lives on
the Emulator: ``_cutters`` (a tuple in calling order, replaced on every change, so a loop over it keeps its copy),
``_in_callback`` (True while a cutter method runs), ``_capture`` (True while a sound capture is on) and ``_stop_request``:
None while no part loop runs; the part loop sets it to ``""`` when it starts and back to None before ``run_ended``, and
:func:`request_stop` puts the first reason there.
"""
from __future__ import annotations

import operator
import os
import stat
import sys
import time
from bisect import bisect_right
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable, List, NamedTuple, Optional, Sequence, Tuple

from ._client import Wait
from .errors import (ArgumentError, GuestError, HostError, KeyboardError, LibAzaharError, NeedsLazpyCore, StateError,
                     refused_frame)
from .inputs import Held, fold
from .results import RunResult, WatchRow

if TYPE_CHECKING:
    from .emulator import Emulator

NEVER = 1 << 62
OFF_MULTIPLE = 100_000        # watch_every of a part that starts off a multiple (the largest run() takes)


class Part(NamedTuple):
    """One part of a split run, as it was really sent. Frames in ``records`` and ``events`` count from the part's start."""

    first: int                  # the absolute first frame
    frames: int                 # whole frames run
    frame_open: int             # 1 if one more is left open
    held: Held                  # the held state at the part's start, before its records
    records: bytes
    events: tuple
    exact_inputs: bool
    wanted: Optional[Tuple[Held, bytes]] = None     # with a thumb: the asked state before the part and its asked records;
    #                                                 ``held`` and ``records`` are then what was sent


class Cutter:
    """What a part loop calls. Every method does nothing; a subclass overrides what it needs."""

    order: int = 50             # low runs first: recorder 10, rewind 20, freeze 30, log 40, saves 50, on_frame 60,
    #                             GDB 70, on_stop 90
    audio: bool = False         # True: capture the sound of every run and hand it to run_ended

    def next_cut(self, frame: int) -> int:
        """The next absolute frame after ``frame`` where :meth:`at_cut` is due."""
        return NEVER

    def run_started(self, first: int, frames: int) -> None:
        """A run of ``frames`` frames starts at the absolute frame ``first``."""

    def before_part(self, frame: int, is_open: bool) -> None:
        """A part is about to be sent; ``frame`` is ``frame_total`` now, ``is_open`` says a frame is open."""

    def part_done(self, part: Part) -> None:
        """A part ran. Not called for a part that raised."""

    def at_cut(self, frame: int, stopped: bool) -> None:
        """``frame`` is due and complete; ``stopped`` says a debug stop is on."""

    def changed(self, kind: str, args: tuple) -> None:
        """The guest or its input was changed from outside a part."""

    def run_ended(self, result: Optional[RunResult], samples: Any, rate: int) -> None:
        """The run is over; ``result`` is None when it raised without one, ``samples`` None without sound."""

    def emulator_closing(self) -> None:
        """Once, before the worker is told to close."""


def attach(emu: "Emulator", cutter: Cutter) -> None:
    """Add ``cutter`` (by ``order``, then by time of adding). Inside a cutter method it counts from the next cut.
    StateError in a Wireless link."""
    if emu._in_group:
        raise emu._client.annotate(StateError("this copy is in a Wireless group: a hook, freeze or recording "
                                              "cannot be added, call link.close() first"))
    emu._cutters = tuple(sorted((*emu._cutters, cutter), key=operator.attrgetter("order")))


def detach(emu: "Emulator", cutter: Cutter) -> None:
    """Remove ``cutter``. Safe to call twice."""
    emu._cutters = tuple(other for other in emu._cutters if other is not cutter)


def request_stop(emu: "Emulator", reason: str) -> None:
    """End the run at this cut with ``stopped_by == reason`` (``"callback"``, ``"closed"`` or ``"interrupt"``). The first
    reason wins. StateError when no part loop runs."""
    if emu._stop_request is None:
        raise emu._client.annotate(StateError("no run to stop: this works only inside a callback of a run"))
    emu._stop_request = emu._stop_request or reason


def refuse_in_callback(emu: "Emulator", what: str) -> None:
    """StateError while a cutter method runs; ``what`` names the refused call."""
    if emu._in_callback:
        raise emu._client.annotate(StateError(f"{what} inside a callback: call it after run() has returned"))


def changed(emu: "Emulator", kind: str, args: tuple) -> None:
    """Tell every cutter about a change that succeeded."""
    if not emu._cutters:
        return
    outer = emu._in_callback
    emu._in_callback = True
    try:
        for cutter in emu._cutters:
            cutter.changed(kind, args)
    finally:
        emu._in_callback = outer


def run_quietly(emu: "Emulator", frames: int, **run_args: Any) -> RunResult:
    """Run without calling any cutter; allowed inside a cutter method. ArgumentError with ``audio=True``, StateError
    while a sound capture is on."""
    if run_args.get("audio"):
        raise ArgumentError("run_quietly() takes no audio=True")
    if emu._capture:
        raise emu._client.annotate(StateError("run_quietly() while a sound capture is on"))
    return emu._run_plain(frames, **run_args)


def audio_count(emu: "Emulator") -> Tuple[int, int]:
    """(stereo frames, rate) of this run's capture so far; (0, 0) when none is on."""
    if not emu._capture:
        return 0, 0
    _, (frames, rate) = emu._client.request("audio_count", (), Wait(total=emu.timeout))
    return frames, rate


# ---- the arithmetic of a split run (pure) ----
def next_length(done: int, total: int, frame: int, due: int, stop_every: int, watch_every: int) -> int:
    """Frames of the next part: ``done`` of ``total`` have run, ``frame`` is ``frame_total`` now, ``due`` the nearest
    cutter's absolute frame (> ``frame``; NEVER without one), ``stop_every`` and ``watch_every`` 0 when there is no stop
    text or watch list. A part ends at each run-relative multiple of ``stop_every``; one that does not start on a multiple
    of ``watch_every`` ends at the next one."""
    length = total - done
    if due != NEVER:
        length = min(length, due - frame)
    if stop_every:
        length = min(length, stop_every - done % stop_every)
    if watch_every and done % watch_every:
        length = min(length, watch_every - done % watch_every)
    if length < 1:
        raise ValueError(f"no frame in the next part: {done} of {total} run, frame {frame}, a cut due at {due}")
    return length


# The run's lists come in frame order, so that a part is found by bisection: a run cut at every frame stays linear.
_FRAME = operator.itemgetter(0)


def slice_shots(shots: Sequence[int], done: int, length: int) -> List[int]:
    """The run's shot frames (ascending) that fall into the part, counted from the part's start."""
    return [frame - done for frame in shots[bisect_right(shots, done):bisect_right(shots, done + length)]]


def _part_of(items: Sequence[tuple], done: int, length: int) -> Sequence[tuple]:
    return items[bisect_right(items, done, key=_FRAME):bisect_right(items, done + length, key=_FRAME)]


def slice_inputs(inputs: Sequence[tuple], done: int, length: int) -> List[tuple]:
    """The run's ``(frame, item)`` pairs (sorted by frame) of the part, counted from the part's start."""
    return [(frame - done, item) for frame, item in _part_of(inputs, done, length)]


def slice_events(events: Sequence[tuple], done: int, length: int) -> tuple:
    """The run's device events ``(frame, ...)`` (sorted by frame) of the part, counted from the part's start."""
    return tuple((event[0] - done, *event[1:]) for event in _part_of(events, done, length))


def merge(parts: Sequence[RunResult], *, watch_every: int = 1, died: bool = False) -> RunResult:
    """One RunResult of a run's parts, in their order (the table of section 2). A part's shots are keyed by its own
    frames; its watch rows are absolute. ``died``: the worker died in the last part. ``audio`` is not merged."""
    head, tail = parts[0], parts[-1]
    shots = {}
    rows: List[Tuple[int, WatchRow]] = []          # (run-relative frame, row)
    done = 0
    for part in parts:
        for frame, shot in part.shots.items():
            shots[done + frame] = replace(shot, frame=done + frame)
        rows.extend((done + row.frame - part.first_frame + 1, row) for row in part.watch)
        done += part.frames
    # the host adds a row for a part's last frame: it stays only on a multiple or as the run's last whole frame
    watch = tuple(row for index, row in rows if index % watch_every == 0 or index == done)
    # after a death the last part's vblanks is already the total since boot
    vblanks = tail.vblanks if died else sum(part.vblanks for part in parts)
    return replace(tail, frames=done, first_frame=head.first_frame, vblanks=vblanks,
                   wall_s=sum(part.wall_s for part in parts), shots=shots, watch=watch,
                   events=tuple(event for part in parts for event in part.events))


# ---- the stop text of a split run (the rules of host/match.c) ----
class _StopText:
    """Looks for ``text`` in the SD file ``path`` between parts: only unseen bytes are read and the last
    ``len(text) - 1`` are kept, so a text written across two checks is found. ``new``: only what is written from now on."""

    def __init__(self, path: Path, text: bytes, new: bool) -> None:
        self.path, self.text = path, text
        self.offset = 0
        self.carry = b""
        if new:
            try:
                self.offset = self._size()
            except OSError:
                pass

    def _size(self) -> int:
        found = os.stat(self.path)
        if sys.platform == "win32" and stat.S_ISREG(found.st_mode):     # stale while the guest holds the file
            with open(self.path, "rb") as file:
                return os.fstat(file.fileno()).st_size
        return found.st_size

    def hit(self) -> bool:
        """HostError when the path is there but cannot be read as a file; no file is no hit."""
        try:
            if not stat.S_ISREG(os.stat(self.path).st_mode):
                raise HostError(f"cannot read the SD file {self.path}")
            size = self._size()
            if size < self.offset:
                self.offset, self.carry = 0, b""
            if size == self.offset:
                return False
            with open(self.path, "rb") as file:
                file.seek(self.offset)
                while self.offset < size:
                    chunk = file.read(min(65536, size - self.offset))
                    if not chunk:
                        break
                    self.offset += len(chunk)
                    data = self.carry + chunk
                    if self.text in data:
                        return True
                    self.carry = data[max(0, len(data) - len(self.text) + 1):]
        except FileNotFoundError:
            return False
        except OSError as exc:
            raise HostError(f"cannot read the SD file {self.path}") from exc
        return False


# ---- the part loop ----
def _call(emu: "Emulator", cutters: Sequence[Cutter], name: str, *args: Any) -> None:
    """Call one method of each cutter in order; the first that raises ends the calls."""
    outer = emu._in_callback
    emu._in_callback = True
    try:
        for cutter in cutters:
            getattr(cutter, name)(*args)
    finally:
        emu._in_callback = outer


def _call_each(emu: "Emulator", cutters: Sequence[Cutter], name: str, *args: Any) -> Optional[BaseException]:
    """Call every cutter, also after one raised; the first exception is returned, not raised."""
    first: Optional[BaseException] = None
    for cutter in cutters:
        try:
            _call(emu, (cutter,), name, *args)
        except BaseException as exc:
            first = first or exc
    return first


def _chain(error: BaseException, later: BaseException) -> None:
    """Put ``later`` at the end of ``error``'s chain, so that a traceback of ``error`` shows both."""
    seen = set()
    link = error
    while link is not later and id(link) not in seen:
        seen.add(id(link))
        following = link.__cause__ or link.__context__
        if following is None:
            link.__context__, link.__suppress_context__ = later, False
            return
        link = following


def closing(emu: "Emulator", cutters: Sequence[Cutter]) -> None:
    """``emulator_closing`` of every cutter; then the first exception is raised."""
    error = _call_each(emu, cutters, "emulator_closing")
    if error is not None:
        raise error


class _Loop:
    """One split run: the arguments, checked for the whole run, and the parts sent so far."""

    def __init__(self, emu: "Emulator", frames: int, *, inputs: Iterable = (), shots: Iterable[int] = (),
                 stop_file: Optional[str] = None, stop_text: Optional[str] = None, stop_every: int = 30,
                 stop_new: bool = False, debug_text: Optional[str] = None, wall_limit: Optional[float] = None,
                 timeout: Optional[float] = None, watch: Optional[Sequence] = None, watch_every: int = 1,
                 audio: bool = False, exact_inputs: bool = False, stop_on_fault: bool = False,
                 camera: Iterable[tuple] = (), nfc: Iterable[tuple] = ()) -> None:
        from .emulator import _device_events, _flag, _seconds          # emulator imports this module
        self.emu = emu
        self.inputs = [(frame, item) for frame, item in inputs]
        batch, self.shots = emu._build_batch(frames, shots, stop_file, stop_text, stop_every, stop_new,
                                             debug_text, wall_limit)
        self.total = batch.frames
        self.exact_inputs = _flag(exact_inputs, "exact_inputs")
        self.stop_on_fault = _flag(stop_on_fault, "stop_on_fault")
        self.watch = list(watch) if watch is not None else []
        emu._fill_watch(batch, self.watch, watch_every, emu._address)
        self.watch_every = operator.index(watch_every)
        self.events = _device_events(camera, nfc, self.total)
        fold(self.inputs, self.total, emu._held, emu._home)          # a trial: a bad item fails before a frame runs
        self.inputs.sort(key=_FRAME)                                  # stable: one frame's items keep their order
        self.heartbeat = emu.timeout if timeout is None else _seconds(timeout, "timeout")
        self.debug_text = debug_text
        self.wall_limit = None if wall_limit is None else _seconds(wall_limit, "wall_limit")
        self.stop_every = 0 if stop_file is None else operator.index(stop_every)
        self.search_args = None if stop_file is None else (emu.sd / stop_file, stop_text.encode(), bool(stop_new))
        self.search: Optional[_StopText] = None
        self.parts: List[RunResult] = []
        self.done = 0
        self.died = False
        self.begin = 0.0
        self.started = False        # run_started was called: only then is run_ended due

    def check_events(self) -> None:
        """An old core or a list over the limit is refused here, before a frame runs."""
        if self.events:
            self.emu._client.request("events_check", (self.events,), Wait(total=self.emu.timeout))

    def merged(self) -> RunResult:
        return merge(self.parts, watch_every=self.watch_every if self.watch else 1, died=self.died)

    def run(self) -> None:
        emu = self.emu
        self.begin = time.monotonic()
        if self.search_args is not None:
            self.search = _StopText(*self.search_args)
        self.started = True
        _call(emu, emu._cutters, "run_started", emu.frame_total + 1, self.total)
        while self.step():
            pass

    def wall_left(self) -> Optional[float]:
        return None if self.wall_limit is None else self.wall_limit - (time.monotonic() - self.begin)

    def stop_here(self, reason: str) -> None:
        self.parts[-1] = replace(self.parts[-1], stopped_by=reason)

    def step(self) -> bool:
        """One part and the calls of its cut; False ends the run."""
        emu = self.emu
        cutters = emu._cutters                      # a copy: what is added or removed now counts from the next cut
        _call(emu, cutters, "before_part", emu.frame_total, emu._frame_is_open())
        emu._drop_domains()
        frame = emu.frame_total
        dues = [(cutter, cutter.next_cut(frame)) for cutter in cutters]
        length = next_length(self.done, self.total, frame, min((due for _, due in dues), default=NEVER),
                             self.stop_every, self.watch_every if self.watch else 0)
        result, part = self.send(length)
        self.done += result.frames
        stopped_by = result.stopped_by
        if (self.search is not None and stopped_by in ("frames", "wall_limit")
                and (self.done % self.stop_every == 0 or self.done == self.total)):
            try:
                if self.search.hit():
                    stopped_by = "sd_text"
            except HostError as exc:
                raise emu._client.annotate(exc)
        left = self.wall_left()
        if stopped_by == "frames" and left is not None and left <= 0:
            stopped_by = "wall_limit"
        self.parts.append(replace(result, stopped_by=stopped_by))
        _call(emu, cutters, "part_done", part)
        if stopped_by in ("guest_exited", "guest_error") or emu._client.closed:
            return False
        now = emu.frame_total
        _call(emu, [cutter for cutter, due in dues if due == now], "at_cut", now, emu._stop is not None)
        if stopped_by != "frames":
            return False
        if emu._stop_request:
            self.stop_here(emu._stop_request)
            return False
        if self.done >= self.total:
            return False
        left = self.wall_left()
        if left is not None and left <= 0:          # used up in the callbacks of this cut: nothing more is sent
            self.stop_here("wall_limit")
            return False
        return True

    def send(self, length: int) -> Tuple[RunResult, Part]:
        """The batch of the next ``length`` frames, folded from the held state of this moment."""
        emu, done = self.emu, self.done
        left = self.wall_left()
        batch, shot_frames = emu._build_batch(length, slice_shots(self.shots, done, length), None, None, 30, False,
                                              self.debug_text, None if left is None else max(0.001, left))
        batch.exact_inputs = 1 if self.exact_inputs else 0
        batch.stop_on_fault = 1 if self.stop_on_fault else 0
        # a part that starts off a multiple gives only its end row
        every = OFF_MULTIPLE if self.watch and done % self.watch_every else self.watch_every
        sizes = emu._fill_watch(batch, self.watch, every, emu._address)
        events = slice_events(self.events, done, length)
        prev = emu._held
        records, _ = fold(slice_inputs(self.inputs, done, length), length, prev, emu._home)
        bent = emu._bend(records, prev, length, self.exact_inputs)
        before = emu.frame_total
        data = (records if bent is None else bent[0]).tobytes()
        request: Tuple[Any, ...] = (data, bytes(batch))
        if events:
            request += (None, events)
        stopped, emu._stop = emu._stop, None
        try:
            result = emu._send_run(request, Wait(heartbeat=self.heartbeat, first_heartbeat=emu.boot_timeout), before,
                                   None, records, prev, shot_frames, sizes, bent)
        except (StateError, ArgumentError, NeedsLazpyCore) as exc:
            emu._after_refusal(str(exc), records, prev, stopped, bent)
            refused = refused_frame(str(exc))
            if refused is not None:                 # "frame N:" counts in the part: say the run's frame
                # the camera events up to the refused frame have acted (on a shared frame they come first and cannot
                # be refused), and no part_done will tell of them
                for frame, kind, cam, width, height, picture in events:
                    if kind == 1 and frame <= refused:                      # AZH_EV_CAMERA
                        changed(emu, "camera", (cam, picture, width, height))
                text = str(exc.args[0])
                exc.args = (f"frame {done + refused}: " + text.split(": ", 1)[1], *exc.args[1:])
            raise
        self.died = emu._client.closed
        part = Part(before + 1, result.frames, result.frame_open, prev if bent is None else bent[1], data, events,
                    self.exact_inputs, None if bent is None else (prev, records.tobytes()))
        return result, part


def run(emu: "Emulator", frames: int, **run_args: Any) -> RunResult:
    """The split run; ``run_args`` are those of ``Emulator.run``."""
    from .emulator import _drop, _samples, _take
    loop = _Loop(emu, frames, **run_args)
    loop.check_events()
    wants_audio = bool(run_args.get("audio"))
    audio_file = emu._workdir / "audio.raw"
    emu._close_wanted = False
    error: Optional[BaseException] = None
    result: Optional[RunResult] = None
    samples, rate = None, 0
    try:
        if wants_audio or any(cutter.audio for cutter in emu._cutters):
            emu._client.request("audio_start", (str(audio_file),), Wait(total=emu.timeout))
            emu._capture = True
        emu._stop_request = ""
        loop.run()
        result = loop.merged()
    except BaseException as exc:
        error = exc
    emu._stop_request = None
    if emu._capture:
        emu._capture = False
        try:
            # after an interrupted request its reply is still on the way, and it would answer audio_stop
            if not emu._client.closed and not emu._client.reply_pending:
                _, (count, rate) = emu._client.request("audio_stop", (), Wait(total=emu.timeout))
                samples = _take(audio_file, count)
        except BaseException as exc:
            error = error or exc
        finally:
            _drop(audio_file)
    if result is not None and wants_audio:
        result = replace(result, audio=_samples(b"") if samples is None else samples, audio_rate=rate)
    ended = result if result is not None else error.result if isinstance(error, (GuestError, KeyboardError)) else None
    hook_error = _call_each(emu, emu._cutters, "run_ended", ended, samples, rate) if loop.started else None
    close_wanted, emu._close_wanted = emu._close_wanted, None
    try:
        if error is not None:
            if hook_error is not None:
                _chain(error, hook_error)
            raise error
        assert result is not None
        guest: Optional[LibAzaharError] = None
        if result.stopped_by == "guest_error":
            guest = emu._guest_error(result)
        elif result.stopped_by == "keyboard":
            guest = emu._keyboard_error(result)
        if hook_error is not None:
            if guest is not None:
                hook_error.__context__ = guest
            raise hook_error
        if guest is not None:
            raise guest
        return result
    finally:
        if result is not None and result.stopped_by == "guest_exited":
            emu._close(emu.timeout if emu._client.closed else min(emu.timeout, 5.0))
        elif close_wanted:
            emu.close()
