"""``Emulator.paced()``: run one frame at a time, at the console's speed."""
from __future__ import annotations

import time
from typing import TYPE_CHECKING, Callable, Optional

from .results import RunResult

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["PacedLoop"]

TICKS_PER_FRAME = 4481136           # the console's GPU: one VBlank
TICKS_PER_SECOND = 268111856        # its clock
LOST_AFTER_S = 0.1                  # further behind than this, the schedule starts again
NOT_CONSOLE_SPEED = "Counted in the emulator, not speed on a real 3DS."   # said wherever a count or speed is printed


class Schedule:
    """When each frame is due: frame n at start + n x one frame's time, always counted from the start.

    ``clock`` gives seconds and ``sleep`` waits that long. ``waits_missed`` counts the frames that came after their due
    time and ``lost`` the seconds given up when one came more than 0.1 s late."""

    def __init__(self, clock: Callable[[], float], sleep: Callable[[float], None]) -> None:
        self._clock, self._sleep = clock, sleep
        self._start = 0.0
        self._frames = 0
        self.waits_missed = 0
        self.lost = 0.0

    def start(self) -> None:
        """The clock starts now."""
        self._start = self._clock()
        self._frames = 0

    def wait(self) -> None:
        """One more frame has run: sleep until it is due. It never spins."""
        self._frames += 1
        due = self._start + self._frames * TICKS_PER_FRAME / TICKS_PER_SECOND
        now = self._clock()
        if now < due:
            self._sleep(due - now)
            return
        if now == due:
            return
        self.waits_missed += 1
        if now - due > LOST_AFTER_S:
            self.lost += now - due
            self._start, self._frames = now, 0


class PacedLoop:
    """The iterator of :meth:`Emulator.paced`: each step runs one frame, waits until it is due and gives
    ``frame_total``.

    ``result`` is the last frame's RunResult (None before the first). The loop ends after ``frames`` steps, or when a
    frame ends for another reason than its count; that frame has run but is not given, so look at ``result``.
    ``waits_missed`` counts the frames that were not done when they were due: a slow scene, your own work, and also a
    system sleep that woke later than a whole frame's spare time. ``lost`` is the seconds the schedule gave up."""

    def __init__(self, emu: "Emulator", frames: Optional[int], clock: Callable[[], float] = time.perf_counter,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self._emu = emu
        self._frames = frames
        self._schedule = Schedule(clock, sleep)
        self._count = 0             # our own: a load or back() moves frame_total
        self._done = False
        self.result: Optional[RunResult] = None

    @property
    def waits_missed(self) -> int:
        """The frames that were past their due time when they were done."""
        return self._schedule.waits_missed

    @property
    def lost(self) -> float:
        """Seconds given up because the loop was more than 0.1 s behind."""
        return self._schedule.lost

    def __iter__(self) -> "PacedLoop":
        return self

    def __next__(self) -> int:
        if self._done or (self._frames is not None and self._count >= self._frames):
            raise StopIteration
        if self._count == 0:
            self._schedule.start()
        self._done = True           # stays set when run() raises
        self.result = self._emu.run(1)
        self._count += 1
        if self.result.stopped_by != "frames":
            raise StopIteration
        self._done = False
        self._schedule.wait()
        return self._emu.frame_total
