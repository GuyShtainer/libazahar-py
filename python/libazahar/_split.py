"""The batch splitter: a run cut into parts so that code can act between two frames (docs/plans/phase-20.md section 2).

A :class:`Cutter` is attached to an Emulator; while one is, ``Emulator.run`` goes through :func:`run`. The state lives on
the Emulator: ``_cutters`` (a tuple in calling order, replaced on every change, so a loop over it keeps its copy),
``_in_callback`` (True while a cutter method runs), ``_capture`` (True while a sound capture is on) and ``_stop_request``:
None while no part loop runs; the part loop sets it to ``""`` when it starts and back to None before ``run_ended``, and
:func:`request_stop` puts the first reason there.
"""
from __future__ import annotations

import operator
from typing import TYPE_CHECKING, Any, NamedTuple, Optional, Tuple

from ._client import Wait
from .errors import ArgumentError, StateError
from .inputs import Held
from .results import RunResult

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


def run(emu: "Emulator", frames: int, **run_args: Any) -> RunResult:
    """The split run; ``run_args`` are those of ``Emulator.run``."""
    raise NotImplementedError("phase 20, lane L1")
