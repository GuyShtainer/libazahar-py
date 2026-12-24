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
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable, List, NamedTuple, Optional, Sequence, Tuple

from ._client import Wait
from .errors import ArgumentError, HostError, StateError
from .inputs import Held
from .results import RunResult, WatchRow

if TYPE_CHECKING:
    from .emulator import Emulator

NEVER = 1 << 62


class Part(NamedTuple):
    """One part of a split run, as it was really sent. Frames in ``records`` and ``events`` count from the part's start."""

    first: int                  # the absolute first frame
    frames: int                 # whole frames run
    frame_open: int             # 1 if one more is left open
    held: Held                  # the held state at the part's start, before its records
    records: bytes
    events: tuple
    exact_inputs: bool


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


def slice_shots(shots: Iterable[int], done: int, length: int) -> List[int]:
    """The run's shot frames that fall into the part, counted from the part's start."""
    return [frame - done for frame in shots if done < frame <= done + length]


def slice_inputs(inputs: Iterable[tuple], done: int, length: int) -> List[tuple]:
    """The run's ``(frame, item)`` pairs of the part, in their order, counted from the part's start."""
    return [(frame - done, item) for frame, item in inputs if done < frame <= done + length]


def slice_events(events: Iterable[tuple], done: int, length: int) -> tuple:
    """The run's device events ``(frame, ...)`` of the part, counted from the part's start."""
    return tuple((event[0] - done, *event[1:]) for event in events if done < event[0] <= done + length)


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
                   wall_s=sum(part.wall_s for part in parts), shots=shots, watch=watch)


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


def run(emu: "Emulator", frames: int, **run_args: Any) -> RunResult:
    """The split run; ``run_args`` are those of ``Emulator.run``."""
    raise NotImplementedError("phase 20, lane L1")
