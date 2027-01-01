"""Rewind (docs/plans/phase-21.md): while a script runs, a file state (a "point") is saved every so many frames and
every input, poke and system control (phase 25) is noted; :func:`back` loads the newest point before the wanted frame
and repeats what was noted. The journal and the ring of points are in _journal.py; here are the options, the cutter that
fills them and ``back``.

Nothing here imports emulator.py or _hooks.py at the top: emulator.py imports this module.
"""
from __future__ import annotations

import operator
import os
import re
import shutil
import stat
import time
import warnings
import weakref
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from . import _abi, _hot, _inject, _past, _split
from ._client import Wait
from ._journal import Journal, Point, Poke, Ring, Run, pieces
from .errors import (ArgumentError, HostCrashed, HostError, HostTimeout, KeyboardError, LibAzaharError, NeedsLazpyCore,
                     StateError)
from .inputs import Item

if TYPE_CHECKING:
    from .emulator import Emulator
    from .results import RunResult

# A part that leaves a frame open (a debug stop) is journalled and replayed like any other. True would make it a break:
# only if a stop turns out to shift the guest against a replay without it (the plan's step 0).
STOP_IS_BREAK = False

MB = 1 << 20
SLOW_SAVE_S = 2.0
DELETE_RETRY_S = 0.2
FOLDER = "rewind"
# a point and what a save cut short leaves beside it (host/state.c)
SUFFIXES = ("", ".sd", ".meta", ".tmp", ".sd.tmp", ".sd.old", ".meta.tmp", ".title")
_NAME = re.compile(r"point-(\d+)(?:%s)?" % "|".join(re.escape(suffix) for suffix in SUFFIXES[1:]))
_DEAD_HOST = "needs a successful azh_boot"      # the host's refusal once a load has left it dead
_BLACK = (None, 0, 0)                           # (rgb, width, height) of a lens that was never set
_BOOT_TEXT = "boot with rewind=Rewind() to go back"
# the system controls, by the worker op that changes each one
_CONTROLS = frozenset(("lid_set", "battery_set", "power_press", "slider", "steps", "voice_mask", "tex_watch",
                       "cheat_set", "calls_watch", "draw_watch", "net_mode", "home_resume", "home_close",
                       "keyboard_answer", "keyboard_clear", "sd_fault", "hot"))
# controls that a point keeps as a value of their own, read from the core when it is saved
_OWN_VALUE = frozenset(("keyboard_answer", "keyboard_clear", "sd_fault"))
# what a control without a getter is until it is set. The lid is in the states; battery and cheats are read
_UNSET = {("slider",): (-1,), ("steps",): (-1, -1), ("voice_mask",): (0,), ("tex_watch",): (0,),
          ("calls_watch",): ("", 0), ("draw_watch",): (0,), ("hot",): (0,)}


@dataclass(frozen=True)
class Rewind:
    """What ``Emulator(rewind=...)`` keeps: a point every ``every`` frames (10..100,000), at most ``keep`` points
    (1..1000) and ``max_mb`` MiB of them (1..1,000,000; the newest point stays even when it is larger alone). With
    ``keep=1`` nothing can be reached right after a point is saved. ``debug=True`` also keeps the history of what
    was sent to the guest, for ``emu.past`` (docs/USING.md 12x).
    ArgumentError for a value outside its range or one that is not an integer."""

    every: int = 600
    keep: int = 20
    max_mb: int = 1024
    debug: bool = False

    def __post_init__(self) -> None:
        from .emulator import MAX_EVERY

        for name, low, high in (("every", 10, MAX_EVERY), ("keep", 1, 1000), ("max_mb", 1, 1_000_000)):
            value = getattr(self, name)
            try:
                number = None if isinstance(value, bool) else operator.index(value)
            except TypeError:
                number = None
            if number is None or not low <= number <= high:
                raise ArgumentError(f"Rewind {name}= must be an integer {low}..{high}, got {value!r}")
            object.__setattr__(self, name, number)
        if not isinstance(self.debug, bool):
            raise ArgumentError(f"Rewind debug= must be True or False, got {self.debug!r}")


def _file_bytes(path: Path) -> int:
    """The bytes of the file or of every regular file under the folder ``path``, by size; 0 when it is not there."""
    try:
        found = os.lstat(path)
    except OSError:
        return 0
    if not stat.S_ISDIR(found.st_mode):
        return found.st_size if stat.S_ISREG(found.st_mode) else 0
    return sum(_file_bytes(Path(folder) / name) for folder, _, names in os.walk(path) for name in names)


def _delete_one(path: Path) -> None:
    """Delete a file or a folder. One that cannot be deleted (held open) is tried once more, then left for the next
    emulator with ``rewind=`` in this workdir."""
    for attempt in (0, 1):
        try:
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
            return
        except OSError:
            if not attempt:
                time.sleep(DELETE_RETRY_S)


def _delete(point: Path) -> None:
    """Delete the point file ``point`` and everything a save puts beside it."""
    for suffix in SUFFIXES:
        _delete_one(point.parent / (point.name + suffix))


def _clear_left_overs(folder: Path) -> int:
    """Delete the points an earlier emulator left in ``folder``; anything with another name stays. Returns the first
    point number that no name left behind uses."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        entries = list(folder.iterdir())
    except OSError as exc:
        raise HostError(f"cannot use the rewind folder {folder}: {exc.strerror or exc}") from exc
    number = 0
    for path in entries:
        match = _NAME.fullmatch(path.name)
        if match:
            _delete_one(path)
            if os.path.lexists(path):
                number = max(number, int(match.group(1)) + 1)
    return number


class Rewinder(_split.Cutter):
    """The cutter of ``rewind=``: saves points, journals the parts and pokes, and goes back."""

    order = 20

    def __init__(self, emu: "Emulator", options: Rewind) -> None:
        self._ref = weakref.ref(emu)
        self.options = options
        self.ring = Ring()
        self._folder = emu.workdir / FOLDER
        self._number = _clear_left_overs(self._folder)
        self._pictures = {cam: (rgb, width, height) for cam, (width, height, rgb) in emu._camera_boot.items()}
        self._wanted = True                     # a point is due as soon as one may be saved
        self._ran = False                       # a frame has run since the boot, reset or load
        self._last: Optional[int] = None        # the frame of the newest point or of the last try
        self._end: Optional[int] = None         # frame_total as the last part left it
        self._pending = False                   # a part was announced and has not come to part_done
        self._open = False                      # that part started inside an open frame
        self._busy = False                      # inside back(): its own changes are not news
        self._keep_files = False                # a close must not delete the points
        self._slow_told = False
        self._seen = self._look()
        self._values: Dict[tuple, tuple] = dict(_UNSET)     # the controls as the host has them: {key: args}
        if emu._apps:                                       # a core without it has no net_mode to set back
            from .emulator import NET_MODES
            self._values[("net_mode",)] = (NET_MODES[emu._net],)
        self._unread = True                     # battery and cheats: to be read at the next point
        self._why = ""                          # why the last break was made
        self.recorder = _past.Recorder(self) if options.debug else None

    @property
    def _emu(self) -> "Emulator":
        emu = self._ref()
        assert emu is not None, "a cutter is only called by its emulator"
        return emu

    @property
    def _gap(self) -> int:
        return max(1, self.options.every // 10)

    def _far(self, frame: int) -> bool:
        return self._last is None or frame - self._last >= self._gap

    def _look(self) -> Optional[dict]:
        """The SD folder's files with their sizes and times, or None when it cannot be read."""
        from ._hooks import _scan

        try:
            return _scan(self._emu.sd)
        except HostError:
            return None

    def _break(self, why: str = "") -> None:
        """No frame after the last whole one can be replayed from the newest point; a new point is wanted."""
        if self.ring.points:
            self._why = why
        self.ring.break_at(self._emu.frame_total if self._end is None else self._end)
        self._wanted = True

    def _drop(self, paths: List[Path]) -> None:
        for path in paths:
            _delete(path)

    def _journal(self) -> Optional[Journal]:
        """The newest point's journal while it can still be replayed to its end."""
        if not self.ring.points or self.ring.points[-1].journal.broken_at is not None:
            return None
        return self.ring.points[-1].journal

    def _weigh(self, journal: Journal) -> None:
        if journal.bytes > self.options.max_mb * MB / self.options.keep:
            self._wanted = True

    # ---- the cutter ----
    def next_cut(self, frame: int) -> int:
        due = (frame // self.options.every + 1) * self.options.every
        if self.recorder is not None:           # a note of the guest clock at the end of each part
            due = min(due, (frame // _past.NOTE_EVERY + 1) * _past.NOTE_EVERY)
        if not self._wanted:
            return due
        soon = frame + 1 if self._last is None else max(frame + 1, self._last + self._gap)
        return min(due, soon)

    def run_started(self, first: int, frames: int) -> None:
        now = self._look()
        if now is None or now != self._seen:
            self._break("the SD files were changed between runs")

    def before_part(self, frame: int, is_open: bool) -> None:
        if self._pending or (self._end is not None and frame != self._end):
            self._break("frames ran that are not in the history")
        self._pending = False
        self._end, self._open = frame, is_open
        if self._wanted and self._ran and not is_open and self._emu._stop is None and self._far(frame):
            self._save(frame)
        self._pending = True

    def part_done(self, part: _split.Part) -> None:
        self._pending = False
        for frame, kind, cam, width, height, data in part.events:
            if kind == 1 and frame <= part.frames + part.frame_open:        # AZH_EV_CAMERA
                self._pictures[cam] = (data, width, height)
        records = array("i", part.records)
        on_first = (any(records[start] == 1 for start in range(0, len(records), _abi.AZH_INPUT_INTS))
                    or any(event[0] == 1 for event in part.events))
        # input or a device changed inside a frame cannot be repeated at a frame border
        if self.recorder is None and ((self._open and on_first) or (STOP_IS_BREAK and part.frame_open)):
            self._break()
        journal = self._journal()
        if journal is not None:
            journal.add_part(part)
            self._weigh(journal)
        self._end = part.first + part.frames - 1
        self._ran = self._ran or part.frames > 0

    def at_cut(self, frame: int, stopped: bool) -> None:
        if frame % self.options.every and not self._wanted:
            return
        if stopped:                     # the host refuses a save while stopped
            self._wanted = True
        elif self._far(frame):
            self._save(frame)

    def changed(self, kind: str, args: tuple) -> None:
        if self._busy:
            return
        if kind in ("load", "raw_load"):                        # another past
            self._drop(self.ring.clear())
            self._why = "a state was loaded"
            self._wanted, self._ran, self._pending = True, False, False
            self._last = self._end = None
            self._unread = True
            return
        if kind == "camera":
            cam, rgb, width, height = args
            self._pictures[cam] = (rgb, width, height)
            if self._pending:           # from a refused run: the next before_part makes the break
                return
        if kind in _CONTROLS:
            self._note(kind, args)      # also while a cut is pending: a later cutter's change must be journalled
        if self.recorder is not None and kind not in ("reset", "inject", "undo", "sd_read_only"):
            if kind == "step":
                self._end = self._emu.frame_total
            elif kind in _CONTROLS:
                self._note(kind, args)
            return
        if kind in ("reg", "step", "reset", "inject", "undo", "sd_read_only"):
            self._break({"reset": "reset", "inject": "code was injected", "undo": "an injection was undone",
                         "sd_read_only": "sd_read_only changed"}.get(kind, ""))
            if kind == "reset":
                self._ran, self._unread = False, True
        elif kind in _CONTROLS or kind in ("write", "camera", "nfc_place", "nfc_remove", "input"):
            if self._emu._frame_is_open():
                self._break()
            elif kind != "input":               # input is in the next part's held state
                journal = self._journal()
                if journal is not None:
                    journal.add_poke(self._emu.frame_total, kind, args)
                    self._weigh(journal)

    # ---- the system controls ----
    def _note(self, op: str, args: tuple) -> None:
        """Keep what the host has after ``op``. The lid comes with a state and POWER and the two HOME calls are events: none is kept."""
        if op in ("lid_set", "power_press", "home_resume", "home_close") or op in _OWN_VALUE:
            return
        key = (op, args[0]) if op == "cheat_set" else (op,)
        if op == "battery_set":
            if key not in self._values:         # not read yet: the next point reads all three
                return
            args = tuple(old if new < 0 else new for old, new in zip(self._values[key], args))
        self._values[key] = args

    def _read_controls(self) -> None:
        """Take in the battery and the cheat switches, which have getters; a core without them keeps none."""
        request = self._emu._control
        try:
            battery = request("battery_get")
            if battery:
                self._values[("battery_set",)] = tuple(battery)
        except NeedsLazpyCore:
            pass
        try:
            for index in range(request("cheat_count") or 0):
                self._values[("cheat_set", index)] = (index, request("cheat_get", index)[1])
        except NeedsLazpyCore:
            pass
        self._unread = False

    def _copy_controls(self) -> None:
        """Make the emulator's own copies equal what was last sent."""
        emu = self._emu
        percent = self._values[("slider",)][0]
        emu._slider = None if percent < 0 else percent / 100
        if ("net_mode",) in self._values:
            from .emulator import NET_MODES
            emu._net = next(name for name, code in NET_MODES.items() if code == self._values[("net_mode",)][0])
        if emu._voices is not None:
            emu._voices._muted = self._values[("voice_mask",)][0]

    def run_ended(self, result: Any, samples: Any, rate: int) -> None:
        if result is not None and result.stopped_by == "guest_error":
            self._break("the app crashed")
        self._seen = self._look()

    def emulator_closing(self) -> None:
        if not self._keep_files:
            self._drop(self.ring.clear())

    # ---- saving a point ----
    def _save(self, frame: int, asked: bool = False) -> None:
        """Save a point. ``asked``: for a question about the past, which may not cost an older point."""
        emu = self._emu
        if emu._injections:                 # the state would hold the injected code
            return
        if self.recorder is not None and _inject.card_is_read_only(emu._workdir):
            self._last = frame              # try again a whole gap later: a point that stays due cuts every run
            return                          # a point is loaded as soon as it is saved, and that load would fail
        if emu._used_keyboard and emu._control("keyboard_rows")[2]:
            self._last = frame              # a refused keyboard waits: no state can be saved, so no point here
            return
        path = self._folder / f"point-{self._number}"
        self._number += 1
        began = time.monotonic()
        if self.recorder is not None:
            self.recorder.quiet = True
        try:
            info = emu.save_state(path)
        except (StateError, HostError) as exc:
            if emu._client.closed:
                raise
            reason = exc.args[0] if exc.args else exc
            _delete(path)
            self._break()
            self._last = frame
            # last: under -W error the warning raises, and the clean-up must have run
            warnings.warn(f"rewind: a point at frame {frame} could not be saved ({reason}); trying again in "
                          f"{self._gap} frames", RuntimeWarning, stacklevel=2)
            return
        finally:
            if self.recorder is not None:
                self.recorder.quiet = False
        took = time.monotonic() - began
        if info.frame_total != frame:       # the save ran frames that no journal holds
            self._break()
        size = sum(_file_bytes(path.parent / (path.name + suffix)) for suffix in SUFFIXES)
        if self._unread:
            self._read_controls()
        point = Point(path, info.frame_total, size, _file_bytes(Path(f"{path}.sd")), dict(self._pictures),
                      Journal(info.frame_total), dict(self._values), emu._title_now)
        if emu._used_keyboard:
            point.keyboard = emu._control("keyboard_marks", None)
        if emu._used_sd:
            point.sd_fault = emu._control("sd_fault_state")
        self.ring.add_point(point)
        keep, room = self.options.keep, self.options.max_mb * MB
        if asked:                           # one more than the caps; the next point of a run drops down again
            keep, room = keep + 1, room + point.bytes
        self._drop(self.ring.evict(keep, room))
        if self.recorder is not None:
            self._start_from(point)
        self._wanted = False
        self._last = self._end = info.frame_total
        if took > SLOW_SAVE_S and not self._slow_told:
            self._slow_told = True
            warnings.warn(f"rewind: saving a point took {took:.1f} s: put the workdir on an SSD, or raise every=",
                          RuntimeWarning, stacklevel=2)

    # ---- Rewind(debug=True) ----
    def _start_from(self, point: Point) -> None:
        """Load the point just saved: the run after it then starts as every replay of it does. Without this the first
        run after a save can end with other sound memory, and a byte the app made from it, than its replay."""
        emu = self._emu
        point.held, point.lists = emu._core_held(), self._lists()
        point.wanted = None if emu._sent is None else emu._held
        self.recorder.quiet = True
        try:
            self._load(point)
            emu._reapply_debug()
        finally:
            self.recorder.quiet = False

    def _lists(self) -> Tuple[tuple, dict]:
        emu = self._emu
        from .debug import _KINDS

        watches = {addr: (length, _KINDS[kind]) for addr, (length, kind) in emu.watchpoints._entries.items()}
        return (tuple(emu.breakpoints), watches)

    def _enter(self, point: Point) -> None:
        """Load the point and set the pictures and controls it had."""
        self._set_card(point)
        self._load(point)
        self._restore(point)

    def _set_card(self, point: Point) -> None:
        """The SD card as it was at the point, set **before** the load: the files open in the loaded state count as
        opened then, so putting a card back here does not kill them, and pulling it or putting it in later does."""
        if self._emu._used_sd:
            self._poke("sd_fault", point.sd_fault or (0, 0, 0, 0))

    def _restore(self, point: Point) -> None:
        for cam in sorted({*self._pictures, *point.pictures}):
            picture = point.pictures.get(cam, _BLACK)
            if self._pictures.get(cam, _BLACK) != picture:      # a load keeps the pictures of now
                self._poke("camera", (cam, *picture))
        for key, args in point.controls.items():    # the load sent the host's newest values again
            if self._values.get(key) != args:
                self._poke(key[0], args)
        emu = self._emu                             # before its first use the line was empty and the card healthy
        if emu._used_keyboard:
            self._poke("keyboard_marks", (point.keyboard or (0, 0, 0, 0),))

    def _note_control(self, op: str, args: tuple) -> None:
        if op in _CONTROLS:
            self._note(op, args)

    def _here(self) -> Optional[Point]:
        """A point that holds the guest as it is now, saved when there is none; None when none can be saved (inside an
        open frame, at a stop, after a crash, with a read-only card) or with ``keep=1``."""
        emu = self._emu
        newest = self.ring.points[-1] if self.ring.points else None
        frame = emu.frame_total
        if newest is not None and newest.frame == frame and not newest.journal.ops \
                and newest.journal.broken_at is None:
            return newest
        if emu._stop is None and not emu._crashed and self.options.keep > 1 and self._ran:
            self._save(frame, asked=True)
            if self.ring.points and self.ring.points[-1] is not newest and self.ring.points[-1].frame == frame:
                return self.ring.points[-1]
        if not self.ring.points:
            raise emu._client.annotate(StateError(f"no point is kept yet: run at least one frame ({_BOOT_TEXT})"))
        return None

    def _user_lists(self, send: Any, core: Tuple[tuple, dict], ops: Optional[list] = None) -> None:
        """Make the core's breakpoints and watchpoints the script's. ``core`` with ``ops`` on top is what it has."""
        breaks = set(core[0])
        watches = {(addr, length, kind) for addr, (length, kind) in core[1].items()}
        for entry in ops or ():
            if entry.kind not in ("break", "watch"):
                continue
            where: set = breaks if entry.kind == "break" else watches
            item: Any = entry.args[1] if entry.kind == "break" else tuple(entry.args[1:])
            if entry.args[0] == _abi.AZH_DBG_ADD:
                where.add(item)
            elif entry.args[0] == _abi.AZH_DBG_DEL:
                where.discard(item)
            else:
                where.clear()
        want_breaks, listed = self._lists()
        want = {(addr, length, kind) for addr, (length, kind) in listed.items()}
        for addr in sorted(breaks - set(want_breaks)):
            send("break", (_abi.AZH_DBG_DEL, addr))
        for item in sorted(watches - want):
            send("watch", (_abi.AZH_DBG_DEL, *item))
        for addr in sorted(set(want_breaks) - breaks):
            send("break", (_abi.AZH_DBG_ADD, addr))
        for item in sorted(want - watches):
            send("watch", (_abi.AZH_DBG_ADD, *item))

    def _truncate(self, index: int, frame: int, ops: list) -> None:
        """Point ``index`` is the newest again, and ``ops`` its history, which ends in ``frame``."""
        self._drop([point.path for point in self.ring.points[index + 1:]])
        del self.ring.points[index + 1:]
        journal = self.ring.points[index].journal
        journal.cut_after(frame)
        journal.ops = list(ops)

    def _settle_at(self, frame: int) -> None:
        self._wanted, self._ran, self._pending = False, True, False
        self._end, self._last = frame, self.ring.points[-1].frame
        self._after_walk()

    def _after_walk(self) -> None:
        self._copy_controls()
        self._seen = self._look()           # a load wrote the SD folder: not a change of the script's
        stops = getattr(self._emu, "call_stops", None)      # test doubles built without __init__ have none
        if stops is not None:               # the load emptied the core's list, and no point or history holds it
            stops.reapply()

    # ---- going back ----
    def back(self, frames: int) -> int:
        """See :func:`back`."""
        emu = self._emu
        emu._live()
        emu._refuse_in_group()
        _split.refuse_in_callback(emu, "back")
        client = emu._client
        try:
            count = None if isinstance(frames, bool) else operator.index(frames)
        except TypeError:
            count = None
        if count is None or count < 0:
            raise client.annotate(ArgumentError(f"frames must be an integer 0 or more, got {frames!r}"))
        now = emu.frame_total
        target = now - count
        point = self.ring.find(target)
        if point is None:
            oldest, _ = self.ring.range(now)
            below, above = ("none" if frame is None else frame for frame in self.ring.nearest(target))
            why = f"; cannot go back further: {self._why}" if self.recorder is not None and self._why else ""
            raise client.annotate(StateError(f"frame {target} cannot be reached: back() reaches from {oldest}; "
                                             f"nearest: {below} before it, {above} after it{why}"))
        if self.recorder is not None:
            _past.Past(self).back(target)
            return emu.frame_total
        emu._check_title(point.title)       # a point of the title before a jump is not loaded
        free = shutil.disk_usage(emu.workdir).free
        if free < point.sd_bytes:       # the host empties the live SD folder before it copies the point's
            raise client.annotate(StateError(
                f"not enough free space to put the SD folder back: {-(-point.sd_bytes // MB)} MB needed, "
                f"{free // MB} MB free; nothing was changed"))
        emu._drop_domains()
        self._busy = self._keep_files = True
        # the replay sends what was sent then and never bends it: the thumb is off and ``_held`` is the core's state
        thumb, asked, sent, loaded = emu._thumb, emu._held, emu._sent, False
        emu._held, emu._sent, emu._thumb = emu._core_held(), None, None
        try:
            with _hot.held(emu):
                self._set_card(point)
                self._load(point)
                loaded = True
                self._replay_to(point, target)
        finally:
            self._busy = False
            emu._thumb = thumb
            if not loaded:
                emu._held, emu._sent = asked, sent
            elif not client.closed and not client.reply_pending:
                emu._take_input(point.journal.wanted_at(emu.frame_total) if emu.frame_total > point.frame else asked)
            if not client.closed and not client.reply_pending:
                self._keep_files = False
        return emu.frame_total

    def at_point(self) -> bool:
        """The guest stands on a kept point: after a ``back`` that means its replay ended before the first frame (one
        that works always runs a frame), so there is no picture yet."""
        return bool(self.ring.points) and self.ring.points[-1].frame >= self._emu.frame_total

    def _load(self, point: Point) -> None:
        """Load the point, past ``emu.load_state``, which would tell the cutters and arm the breakpoints too early."""
        emu = self._emu
        client = emu._client
        try:
            client.request("load_state", (str(point.path),), emu._state_wait(Path(f"{point.path}.sd"), None))
        except (HostTimeout, HostCrashed):
            raise
        except LibAzaharError as exc:
            if self._host_is_dead():
                emu._close(emu.timeout)         # _keep_files is on: the points stay; reboot() still works
                raise client.annotate(StateError(
                    f"the emulator is closed, the SD folder is incomplete; point {point.path} is kept, older ones "
                    "beside it; copy it out before the next boot with rewind=; Emulator(state=...) can boot "
                    "it")) from exc
            self._break()
            reason = exc.args[0] if exc.args else exc
            raise client.annotate(StateError(f"the point at frame {point.frame} was refused ({reason}); the point was "
                                             "not loaded")) from exc
        emu._forget_guest()                     # as emu.load_state does

    def _host_is_dead(self) -> bool:
        """After a failed load: a harmless call that only a dead host refuses with its no-boot text."""
        emu = self._emu
        try:
            emu._client.request("audio_count", (), Wait(total=emu.timeout))
        except (HostTimeout, HostCrashed):
            raise
        except LibAzaharError as exc:
            return _DEAD_HOST in str(exc)
        return False

    def _replay_to(self, point: Point, target: int) -> None:
        emu = self._emu
        client = emu._client
        emu._stop = None
        failure: Optional[str] = "it was interrupted"
        try:
            failure = self._replay(point, target)
        finally:
            if not client.closed and not client.reply_pending:
                # before anything that may raise: a ring left as it was would replay a forgotten future
                self._settle(point, target, failure)
                try:
                    _split.changed(emu, "load", ())
                finally:
                    emu._reapply_debug()
        if failure is not None:
            raise client.annotate(StateError(f"the replay of frame {point.frame + 1} to {target} ended early "
                                             f"({failure}); now at frame {emu.frame_total}"))

    def _settle(self, point: Point, target: int, failure: Optional[str]) -> None:
        """Make the ring and the cutter's marks fit where the guest is after a replay from ``point``."""
        emu = self._emu
        if failure is None:
            self._drop(self.ring.cut_after(target))
            self._wanted, self._ran = False, True
            self._end, self._last = target, self.ring.points[-1].frame
        else:
            now = emu.frame_total
            self._drop(self.ring.cut_after(now + 1))    # points ahead of where the guest stands now are of no use
            self._end = now
            self._break()
            self._ran = now > point.frame
            self._last = self.ring.points[-1].frame if self.ring.points else None
        self._pending = False
        self._copy_controls()
        self._seen = self._look()           # the load wrote the SD folder: not a change of the script's

    def _replay(self, point: Point, target: int) -> Optional[str]:
        """Send the point's pictures and controls, then its runs and pokes up to ``target``. Returns why it ended early,
        or None."""
        emu = self._emu
        try:
            self._restore(point)
            for piece in pieces(point.journal, target, emu._held):
                if isinstance(piece, Poke):
                    self._poke(piece.op, piece.args)
                    continue
                ran, result = self._replay_run(piece)
                if ran != piece.frames or result.stopped_by not in ("frames", "app_ended", "app_crashed", "keyboard"):
                    return f"{ran} of {piece.frames} frames ran, stopped by {result.stopped_by}"
        except (HostTimeout, HostCrashed):
            raise
        except LibAzaharError as exc:
            return str(exc.args[0] if exc.args else exc)
        return None

    def _replay_run(self, piece: Run) -> Tuple[int, "RunResult"]:
        """One run of the journal, with the frames it ran. A refused keyboard answer ended a batch then, and ends one
        again: the run goes on from there."""
        done = 0
        while True:
            left = piece.frames - done
            try:
                result = _split.run_quietly(self._emu, left, inputs=_split.slice_inputs(piece.inputs, done, left),
                                            exact_inputs=piece.exact)
            except KeyboardError as exc:
                result = exc.result
            done += result.frames
            if result.stopped_by != "keyboard" or done >= piece.frames or not result.frames:
                return done, result

    def _poke(self, op: str, args: tuple) -> None:
        emu = self._emu
        emu._client.request(op, args, Wait(total=emu.timeout))
        if op == "camera":
            cam, rgb, width, height = args
            self._pictures[cam] = (rgb, width, height)
        elif op in _CONTROLS:
            self._note(op, args)


def attach(emu: "Emulator", options: Rewind) -> None:
    """Turn rewind on for ``emu``: clear the points left in its workdir, look at the SD folder and join its run loop.
    ArgumentError unless ``options`` is a :class:`Rewind`; HostError when the rewind folder cannot be made."""
    if not isinstance(options, Rewind):
        raise ArgumentError(f"rewind= must be a Rewind(), got {options!r}")
    if not options.debug and any(server._listener is not None for server in emu._gdb_servers or ()):
        raise emu._client.annotate(StateError("rewind= does not go with gdb_server(): close the server first"))
    rewinder = Rewinder(emu, options)
    _split.attach(emu, rewinder)
    emu._rewind = rewinder


def _rewinder(emu: "Emulator") -> Rewinder:
    if emu._rewind is None:
        raise emu._client.annotate(StateError(_BOOT_TEXT))
    return emu._rewind


def back(emu: "Emulator", frames: int) -> int:
    """Go back ``frames`` frames and return the frame the emulator is on. StateError without ``rewind=``, when the frame
    cannot be reached, when the SD folder would not fit, when the point is refused (it was not loaded), when a failed
    load left the host dead (the emulator is then closed) or when the replay ended early. ArgumentError for a bad
    ``frames``; HostTimeout and HostCrashed as in any call. After an error look at ``emu.closed`` and
    ``emu.frame_total``: when the frame count moved, that is where the guest is."""
    return _rewinder(emu).back(frames)


def rewind_range(emu: "Emulator") -> Tuple[int, int]:
    """(oldest frame :func:`back` reaches now, ``frame_total``); both ``frame_total`` when there is none."""
    now = emu.frame_total
    return (now, now) if emu._rewind is None else emu._rewind.ring.range(now)


def recorded_inputs(emu: "Emulator") -> List[Tuple[int, Item]]:
    """The inputs after the oldest reachable frame of the newest unbroken stretch, for ``run(inputs=...)``. StateError
    without ``rewind=`` and on a closed emulator."""
    rewinder = _rewinder(emu)
    emu._live()
    return rewinder.ring.recorded()


def recorded_from(emu: "Emulator") -> Optional[int]:
    """The frame the first entry of :func:`recorded_inputs` belongs to; None when the list is empty. Raises as that
    does."""
    rewinder = _rewinder(emu)
    emu._live()
    return rewinder.ring.recorded_from()
