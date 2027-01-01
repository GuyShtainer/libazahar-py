"""Rewind's journal and ring (docs/plans/phase-21.md section 2): what happened between two saved points, and which
frames can be reached from them. Pure: no emulator, no file, no clock. All frames are absolute.
"""
from __future__ import annotations

import operator
from array import array
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, NamedTuple, Optional, Set, Tuple, Union

from . import _abi
from .inputs import Buttons, Circle, CStick, Held, Item, Motion, Touch

if TYPE_CHECKING:
    from ._split import Part

MAX_RUN = 100_000           # the longest replayed run
ENTRY_BYTES = 300           # what one input entry counts
POKE_BYTES = 170             # what one poke counts, plus the length of its data

_DATA_ARG = {"write": 1, "camera": 1, "nfc_place": 0, "keyboard_answer": 0}       # where a poke's args hold its data
_EVENT_OPS = {1: "camera", 2: "nfc_place", 3: "nfc_remove"}         # AZH_EV_*
_FRAME = operator.itemgetter(0)


def items(before: Optional[Held], after: Held) -> List[Item]:
    """The input items that turn ``before`` into ``after``: only the kinds that differ, each whole. ``before=None``
    gives everything held, all five kinds."""
    def differs(*names: str) -> bool:
        return before is None or any(getattr(before, name) != getattr(after, name) for name in names)

    out: List[Item] = []
    if differs("buttons"):
        out.append(Buttons(after.buttons))
    place = differs("touch_x", "touch_y")
    if place or differs("touch_down"):
        # a touch that is up keeps its place, which only a touch can set: press there first
        if after.touch_down or place:
            out.append(Touch(after.touch_x, after.touch_y))
        if not after.touch_down:
            out.append(Touch.up)
    if differs("circle_x", "circle_y"):
        out.append(Circle(after.circle_x, after.circle_y))
    if differs("cstick_x", "cstick_y"):
        out.append(CStick(after.cstick_x, after.cstick_y))
    if differs("accel_x", "accel_y", "accel_z", "gyro_x", "gyro_y", "gyro_z"):
        out.append(Motion(after.accel_x, after.accel_y, after.accel_z, after.gyro_x, after.gyro_y, after.gyro_z))
    return out


class Run(NamedTuple):
    """Frames to replay in one batch; the frames of ``inputs`` count from 1."""

    frames: int
    inputs: List[Tuple[int, Item]]
    exact: bool


class Poke(NamedTuple):
    """One worker request to send between two runs."""

    op: str
    args: tuple


class Journal:
    """What happened from one point on. ``inputs`` holds ``(frame, Held)`` and ``exact`` holds ``(from_frame, bool)``,
    each only where the value changes; ``pokes`` holds ``(after_frame, op, args)``. ``end`` is the last whole frame,
    ``broken_at`` None or the last frame that can still be replayed, ``bytes`` the size it counts for."""

    def __init__(self, frame: int) -> None:
        self.frame = frame
        self.end = frame
        self.broken_at: Optional[int] = None
        self.bytes = 0
        self.inputs: List[Tuple[int, Held]] = []
        self.exact: List[Tuple[int, bool]] = []
        self.wanted: List[Tuple[int, Optional[Held]]] = []     # the asked input while a thumb is set (``inputs`` is sent)
        self.pokes: List[Tuple[int, str, tuple]] = []
        self.ops: List[Any] = []                    # Rewind(debug=True): the ordered history (_past.Entry)
        self._pictures: Set[int] = set()        # ids of the pictures counted; the pokes keep the objects alive

    def add_part(self, part: "Part") -> None:
        """Take in one part as it was sent. Records and events of frames that did not run are left out."""
        self._set_held(part.first, part.held)
        records = array("i", part.records)
        for start in range(0, len(records), _abi.AZH_INPUT_INTS):
            frame, *rest = records[start:start + _abi.AZH_INPUT_INTS]
            if frame <= part.frames:        # a frame left open is in the next part's held state
                self._set_held(part.first + frame - 1, Held(*rest))
        _set_change(self.exact, part.first, part.exact_inputs)
        self._add_wanted(part)
        # an event acts at the start of its frame, so also on the frame left open: it is a poke after the frame before
        for frame, kind, cam, width, height, data in part.events:
            if frame <= part.frames + part.frame_open:
                op = _EVENT_OPS[kind]
                args = {"camera": (cam, data, width, height), "nfc_place": (data,), "nfc_remove": ()}[op]
                self.add_poke(part.first + frame - 2, op, args)
        self.end = part.first + part.frames - 1

    def _add_wanted(self, part: "Part") -> None:
        if part.wanted is None:
            if self.wanted:                     # the thumb was taken off: from here the asked input is the sent one
                self.bytes += ENTRY_BYTES * _set_change(self.wanted, part.first, None)
            return
        held, data = part.wanted
        self.bytes += ENTRY_BYTES * _set_change(self.wanted, part.first, held)
        records = array("i", data)
        for start in range(0, len(records), _abi.AZH_INPUT_INTS):
            frame, *rest = records[start:start + _abi.AZH_INPUT_INTS]
            if frame <= part.frames:
                self.bytes += ENTRY_BYTES * _set_change(self.wanted, part.first + frame - 1, Held(*rest))

    def wanted_at(self, frame: int) -> Optional[Held]:
        """The asked input of ``frame`` under a thumb; None when it is the sent one."""
        index = bisect_right(self.wanted, frame, key=_FRAME)
        return self.wanted[index - 1][1] if index else None

    def add_poke(self, frame: int, op: str, args: tuple) -> None:
        """A request made after ``frame``, with its args as the worker takes them."""
        self.pokes.append((frame, op, args))
        self._count_poke(op, args)

    def held_at(self, frame: int) -> Held:
        """The input held in ``frame``. ValueError before the journal's first entry."""
        index = bisect_right(self.inputs, frame, key=_FRAME)
        if not index:
            raise ValueError(f"the journal of frame {self.frame} holds no input for frame {frame}")
        return self.inputs[index - 1][1]

    def exact_at(self, frame: int) -> bool:
        """``exact_inputs`` of ``frame``."""
        index = bisect_right(self.exact, frame, key=_FRAME)
        return bool(index) and self.exact[index - 1][1]

    def cut_after(self, frame: int) -> None:
        """Forget all after ``frame``, also the pokes made once it had ended."""
        del self.inputs[bisect_right(self.inputs, frame, key=_FRAME):]
        del self.exact[bisect_right(self.exact, frame, key=_FRAME):]
        del self.wanted[bisect_right(self.wanted, frame, key=_FRAME):]
        self.pokes = [poke for poke in self.pokes if poke[0] < frame]
        self.end = frame
        self.broken_at = None
        self.bytes = ENTRY_BYTES * (len(self.inputs) + len(self.wanted))
        self._pictures = set()
        for _, op, args in self.pokes:
            self._count_poke(op, args)

    def _set_held(self, frame: int, held: Held) -> None:
        self.bytes += ENTRY_BYTES * _set_change(self.inputs, frame, held)

    def _count_poke(self, op: str, args: tuple) -> None:
        self.bytes += POKE_BYTES
        data = args[_DATA_ARG[op]] if op in _DATA_ARG else None
        if data is None:
            return
        if op == "camera":
            if id(data) in self._pictures:
                return
            self._pictures.add(id(data))
        self.bytes += len(data)


def _set_change(entries: List[Tuple[int, Any]], frame: int, value: Any) -> int:
    """Make ``value`` hold from ``frame`` on, replacing an entry of that frame; an entry is kept only where the value
    changes. Returns by how much the list grew (-1, 0 or 1)."""
    before = len(entries)
    if entries and entries[-1][0] == frame:
        entries.pop()
    if not entries or entries[-1][1] != value:
        entries.append((frame, value))
    return len(entries) - before


def pieces(journal: Journal, target: int, held: Held) -> List[Union[Run, Poke]]:
    """The runs and pokes that lead from the state of the journal's point to the end of frame ``target``. ``held`` is
    what the emulator holds after the load. Pokes made once ``target`` had ended are left out."""
    pokes = sorted((poke for poke in journal.pokes if poke[0] < target), key=_FRAME)     # stable: arrival order stays
    after = [poke[0] for poke in pokes]
    first = journal.frame + 1
    done = bisect_left(after, first)        # pokes made on the point's own frame come before any run
    out: List[Union[Run, Poke]] = [Poke(op, args) for _, op, args in pokes[:done]]
    ends = {frame for frame in after[done:]}
    ends.update(frame - 1 for frame, _ in journal.exact if first < frame <= target)
    ends.add(target)
    for end in sorted(ends):
        while first <= end:
            last = min(end, first + MAX_RUN - 1)
            changes = journal.inputs[bisect_right(journal.inputs, first, key=_FRAME):
                                     bisect_right(journal.inputs, last, key=_FRAME)]
            inputs: List[Tuple[int, Item]] = []
            for frame in (first, *(frame for frame, _ in changes)):
                state = journal.held_at(frame)
                inputs.extend((frame - first + 1, item) for item in items(held, state))
                held = state
            out.append(Run(last - first + 1, inputs, journal.exact_at(first)))
            first = last + 1
        out.extend(Poke(op, args) for _, op, args in pokes[bisect_left(after, end):bisect_right(after, end)])
    return out


@dataclass
class Point:
    """One saved point: its state file, its frame, what it takes on disk, the pictures set then
    (``{lens: (rgb, width, height)}``), the journal from it on and the system controls set then (``{key: args}``, the
    key is ``(op,)`` or ``("cheat_set", index)``)."""

    path: Path
    frame: int
    bytes: int
    sd_bytes: int
    pictures: Dict[int, Tuple[Optional[bytes], int, int]]
    journal: Journal
    controls: Dict[tuple, tuple] = field(default_factory=dict)
    title: Optional[int] = None             # the title id that ran when it was saved; None: the core does not say
    held: Optional[Held] = None             # Rewind(debug=True): the input the core held then
    wanted: Optional[Held] = None           # and the asked one, where a thumb bent it
    lists: Tuple[tuple, dict] = ((), {})    # Rewind(debug=True): the breakpoints and watchpoints set then
    keyboard: Optional[tuple] = None        # the keyboard line's marks then, once a script was used
    sd_fault: Optional[tuple] = None        # the SD fault then, with the bytes left, once one was used


def _reach(point: Point) -> int:
    """The last frame a replay from ``point`` gets to; the point's own frame when it gets nowhere."""
    journal = point.journal
    return journal.end if journal.broken_at is None else min(journal.end, journal.broken_at)


class Ring:
    """The saved points, oldest first. A point at frame P reaches the frames after P that its journal holds. Methods
    that drop points return their paths; the caller deletes the files."""

    def __init__(self) -> None:
        self.points: List[Point] = []

    def add_point(self, point: Point) -> None:
        """Take in the newest point."""
        self.points.append(point)

    def break_at(self, frame: int) -> None:
        """No frame after ``frame`` can be replayed from the newest point, unless it is broken earlier already."""
        if self.points and self.points[-1].journal.broken_at is None:
            self.points[-1].journal.broken_at = frame

    def evict(self, keep: int, max_bytes: int) -> List[Path]:
        """Drop the oldest points while there are more than ``keep`` or they take more than ``max_bytes``; the newest
        always stays."""
        gone: List[Path] = []
        while len(self.points) > 1 and (len(self.points) > keep or self._total() > max_bytes):
            gone.append(self.points.pop(0).path)
        return gone

    def _total(self) -> int:
        pictures = {id(rgb): len(rgb) for point in self.points for rgb, _, _ in point.pictures.values()
                    if rgb is not None}
        return sum(point.bytes + point.journal.bytes for point in self.points) + sum(pictures.values())

    def find(self, target: int) -> Optional[Point]:
        """The newest point before ``target`` that reaches it, or None."""
        for point in reversed(self.points):
            if point.frame < target <= _reach(point):
                return point
        return None

    def range(self, now: int) -> Tuple[int, int]:
        """(oldest reachable frame, ``now``); ``(now, now)`` when nothing is reachable."""
        for point in self.points:
            if _reach(point) > point.frame:
                return point.frame + 1, now
        return now, now

    def nearest(self, target: int) -> Tuple[Optional[int], Optional[int]]:
        """The reachable frames next below and next above a ``target`` that is not reachable; None where none is."""
        below = [min(_reach(point), target - 1) for point in self.points]
        above = [max(point.frame + 1, target + 1) for point in self.points]
        return (max((frame for point, frame in zip(self.points, below) if frame > point.frame), default=None),
                min((frame for point, frame in zip(self.points, above) if frame <= _reach(point)), default=None))

    def cut_after(self, target: int) -> List[Path]:
        """Forget all after ``target``: points at or past it go, the newest one left has its journal cut."""
        gone = [point.path for point in self.points if point.frame >= target]
        self.points = [point for point in self.points if point.frame < target]
        if self.points:
            self.points[-1].journal.cut_after(target)
        return gone

    def clear(self) -> List[Path]:
        """Drop every point."""
        gone = [point.path for point in self.points]
        self.points = []
        return gone

    def recorded_from(self) -> Optional[int]:
        """The absolute frame of the first entry of :meth:`recorded`; None when that list is empty."""
        origin, out = self._recorded()
        return origin + out[0][0] if out else None

    def recorded(self) -> List[Tuple[int, Item]]:
        """The inputs of the newest stretch without a break, for ``run(inputs=...)``: frame 1 is the second frame after
        the stretch's oldest point and carries all that is held there; then only changes."""
        return self._recorded()[1]

    def _recorded(self) -> Tuple[int, List[Tuple[int, Item]]]:
        """(the frame the list counts from, :meth:`recorded`)."""
        if not self.points or self.points[-1].journal.broken_at is not None:
            return 0, []
        start = len(self.points) - 1
        while start and self.points[start - 1].journal.broken_at is None:
            start -= 1
        origin = self.points[start].frame + 1       # the oldest frame back() reaches in the stretch
        held: Optional[Held] = None
        out: List[Tuple[int, Item]] = []
        for point in self.points[start:]:
            journal = point.journal
            low = max(origin, point.frame) + 1
            if low > journal.end:
                continue
            for frame in (low, *(frame for frame, _ in journal.inputs if low < frame <= journal.end)):
                state = journal.held_at(frame)
                if state != held:
                    out.extend((frame - origin, item) for item in items(held, state))
                    held = state
        return origin, out
