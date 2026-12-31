"""Phase 60, rows A2 and A3: the schedule of ``paced()`` on a made-up clock, and how its loop ends. No emulator."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, List

import pytest

from libazahar import ArgumentError, Emulator, StateError, _paths, _pace
from libazahar.errors import HostError

# n frames of 4481136 / 268111856 s: 1 to 5, by hand
T1, T2, T3, T4, T5 = 0.0167136808, 0.0334273616, 0.0501410424, 0.0668547232, 0.0835684040
EPS = 1e-9


class Clock:
    """A clock that moves only when told; ``late`` holds what each sleep wakes too late by."""

    def __init__(self) -> None:
        self.now = 100.0
        self.late: List[float] = []
        self.sleeps = 0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        assert seconds > 0
        self.now += seconds + (self.late[self.sleeps] if self.sleeps < len(self.late) else 0.0)
        self.sleeps += 1


def walk(work: List[float], late: List[float] = ()) -> tuple:
    """Frames that each take ``work`` seconds: (the time after each wait, seconds from the start; the schedule)."""
    clock = Clock()
    clock.late = list(late)
    schedule = _pace.Schedule(clock, clock.sleep)
    schedule.start()
    times = []
    for seconds in work:
        clock.now += seconds
        schedule.wait()
        times.append(clock.now - 100.0)
    return times, schedule


def near(times: List[float], want: List[float]) -> None:
    assert times == pytest.approx(want, abs=EPS)


def test_a2_frames_on_time() -> None:
    times, schedule = walk([0.005] * 3)
    near(times, [T1, T2, T3])
    assert (schedule.waits_missed, schedule.lost) == (0, 0.0)


def test_a2_one_late_sleep_is_made_up() -> None:
    times, schedule = walk([0.0] * 3, late=[0.0, 0.005])
    near(times, [T1, T2 + 0.005, T3])


def test_a2_50_ms_late_is_caught_up() -> None:
    times, schedule = walk([T1 + 0.050, 0.0, 0.0, 0.0])
    near(times, [T1 + 0.050, T1 + 0.050, T1 + 0.050, T4])   # frames 2 and 3 are late too, frame 4 is due after now
    assert (schedule.waits_missed, schedule.lost) == (3, 0.0)


def test_a2_half_a_second_late_starts_again() -> None:
    times, schedule = walk([T1 + 0.5, 0.0, 0.0])
    near(times, [T1 + 0.5, T1 + 0.5 + T1, T1 + 0.5 + T2])
    assert schedule.waits_missed == 1
    assert schedule.lost == pytest.approx(0.5, abs=EPS)


class SmallFake:
    """``run`` and ``frame_total`` only. ``stops`` names a run's reason by its number, ``totals`` its frame_total."""

    def __init__(self, stops: dict = {}, totals: List[int] = []) -> None:
        self.stops, self.totals, self.runs, self.frame_total = stops, totals, 0, 0

    def run(self, frames: int) -> Any:
        assert frames == 1
        self.frame_total = self.totals[self.runs] if self.totals else self.runs + 1
        self.runs += 1
        stop = self.stops.get(self.runs, "frames")
        if isinstance(stop, BaseException):
            raise stop
        return SimpleNamespace(stopped_by=stop, number=self.runs)


def loop_over(emu: SmallFake, frames: Any) -> tuple:
    clock = Clock()
    loop = _pace.PacedLoop(emu, frames, clock, clock.sleep)
    assert loop.result is None and emu.runs == 0
    return loop, clock


def test_a3_three_frames() -> None:
    emu = SmallFake()
    loop, _ = loop_over(emu, 3)
    assert list(loop) == [1, 2, 3] and emu.runs == 3
    assert loop.result.number == 3 and next(loop, None) is None and emu.runs == 3


def test_a3_a_break_runs_no_further_frame() -> None:
    emu = SmallFake()
    loop, _ = loop_over(emu, None)
    for frame in loop:
        if frame == 2:
            break
    assert emu.runs == 2 and loop.result.number == 2


def test_a3_another_stop_ends_the_loop() -> None:
    emu = SmallFake(stops={2: "breakpoint"})
    loop, _ = loop_over(emu, 5)
    assert list(loop) == [1]
    assert emu.runs == 2 and loop.result.stopped_by == "breakpoint"


def test_a3_an_error_of_run_passes_through() -> None:
    emu = SmallFake(stops={2: HostError("gone")})
    loop, _ = loop_over(emu, None)
    assert next(loop) == 1
    with pytest.raises(HostError, match="gone"):
        next(loop)
    assert next(loop, None) is None and emu.runs == 2


def test_a3_a_frame_total_that_jumps_back_does_not_move_the_schedule() -> None:
    emu = SmallFake(totals=[50, 51, 7, 8, 9])
    loop, clock = loop_over(emu, 5)
    seen = [(frame, clock.now - 100.0) for frame in loop]
    assert [frame for frame, _ in seen] == [50, 51, 7, 8, 9]
    near([time for _, time in seen], [T1, T2, T3, T4, T5])


def bare(**state: Any) -> Emulator:
    emu = Emulator.__new__(Emulator)
    emu._client = SimpleNamespace(closed=False, annotate=lambda exc: exc)
    for name, value in state.items():
        setattr(emu, name, value)
    return emu


def test_a3_paced_is_refused_as_run_is() -> None:
    assert isinstance(bare().paced(), _pace.PacedLoop) and isinstance(bare().paced(600), _pace.PacedLoop)
    for wrong in (0, -1, 1.5, True, "3", 100_000_001):
        with pytest.raises(ArgumentError, match="frames"):
            bare().paced(wrong)
    with pytest.raises(StateError, match="Wireless"):
        bare(_in_group=True).paced()
    with pytest.raises(StateError, match="callback"):
        bare(_in_callback=True).paced()
    with pytest.raises(HostError, match="closed"):
        bare(_client=SimpleNamespace(closed=True, annotate=lambda exc: exc)).paced()


class Booting(Exception):
    pass


@pytest.mark.parametrize("given, exported, want", [
    (None, None, None), (None, "0", "0"), (False, None, "0"), (False, "1", "0"), (True, "0", "1")])
def test_log_runs_reaches_the_worker_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, given: Any,
                                                 exported: Any, want: Any) -> None:
    seen: dict = {}

    def stop(self: Emulator) -> None:
        seen.update(self._env)
        raise Booting

    monkeypatch.setattr(Emulator, "_new_client", stop)
    monkeypatch.setattr(_paths, "host_path", lambda: tmp_path / "host")
    monkeypatch.setattr(_paths, "mvk_path", lambda: tmp_path / "mvk")
    monkeypatch.delenv("LAZ_LOG_RUNS", raising=False)
    if exported is not None:
        monkeypatch.setenv("LAZ_LOG_RUNS", exported)
    (tmp_path / "app.3dsx").write_bytes(b"x")
    with pytest.raises(Booting):
        Emulator(tmp_path / "app.3dsx", tmp_path / "w", log_runs=given)
    assert seen.get("LAZ_LOG_RUNS") == want


def test_log_runs_takes_only_a_bool(tmp_path: Path) -> None:
    (tmp_path / "app.3dsx").write_bytes(b"x")
    with pytest.raises(ArgumentError, match="log_runs"):
        Emulator(tmp_path / "app.3dsx", tmp_path / "w", log_runs=0)
