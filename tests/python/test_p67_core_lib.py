"""Phase 67: the library side of the starved-thread watch and of the card counts, without an emulator."""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, List, Optional, Tuple

import pytest

from libazahar import _card, _scene, _speed, _starved

READY, RUNNING, WAITING, DEAD = 1, 0, 3, 9
MAY = 1                                                   # the flag "may be scheduled"
SCENE = _scene.Scene(app="a", app_sha256="s", core_sha256="c", system="x", model=None, frames=200, wait=0, looks=(),
                     counts=None, text_frame=None, ended="")
CARD_KEYS = ("card_opens", "card_reads", "card_kb", "romfs_reads", "worst_reads")


def _looks(*looks: Tuple[int, int, int], seconds: float = 2.0) -> List[Tuple[int, int]]:
    """One thread seen every 30 frames as (status, flags, tick); the (look, first_frame) of each report."""
    seen: dict = {}
    out = []
    for at, (status, flags, tick) in enumerate(looks):
        found = _starved.judge(seen, [_starved.Row(7, status, flags, tick, at * 30)], seconds)
        out += [(at, first) for _, _, first in found]
    return out


def test_a_thread_ready_with_one_tick_is_told_once_after_the_seconds() -> None:
    ready = (READY, MAY, 100)
    assert _looks(*[ready] * 12) == [(4, 0)]              # 120 frames are the first 2 s and more
    assert _looks(*[ready] * 4) == []
    assert _looks(*[ready] * 12, seconds=0.5) == [(1, 0)]


@pytest.mark.parametrize("between", [
    (READY, MAY, 101),                                    # it ran between two looks
    (RUNNING, MAY, 100),
    (DEAD, MAY, 100),
    (READY, 0, 100),                                      # it may not be scheduled
])
def test_what_forgets_a_thread(between: Tuple[int, int, int]) -> None:
    again = (READY, MAY, between[2])
    assert _looks(*[(READY, MAY, 100)] * 4, between, *[again] * 3) == []


def test_seen_waiting_with_the_same_tick_forgets_nothing() -> None:
    ready, waiting = (READY, MAY, 100), (WAITING, MAY, 100)
    assert _looks(ready, ready, waiting, waiting, ready) == [(4, 0)]
    assert _looks(waiting, waiting, waiting, waiting, waiting, waiting) == []


def test_told_again_only_after_it_has_run() -> None:
    first, second = (READY, MAY, 100), (READY, MAY, 200)
    assert _looks(*[first] * 5, (READY, 0, 100), *[first] * 6) == [(4, 0)]
    assert _looks(*[first] * 5, *[second] * 5) == [(4, 0), (9, 150)]


def test_the_holder_is_the_weakest_strong_enough_thread_that_gets_time() -> None:
    def thread(tid: int, priority: int, status: int = READY, core: int = 0, current: bool = False) -> Any:
        return SimpleNamespace(tid=tid, priority=priority, status=status, core=core, is_current=current)

    starved = thread(1, 48)
    woken, hog = thread(3, 26, RUNNING, current=True), thread(4, 47)
    others = [thread(5, 60), thread(6, 30, WAITING), thread(7, 40, core=1)]
    assert _starved._holder([starved, woken, hog, *others], starved, {4}) is hog
    assert _starved._holder([starved, woken, *others], starved, set()) is woken
    assert _starved._holder([starved, *others], starved, set()) is None


class _Threads:
    """As much of an Emulator as the watch uses. A thread is ``tid: (priority, status, its tick moves)``."""

    def __init__(self, made: dict) -> None:
        self.frame_total, self._made = 0, made

    def threads(self) -> List[Any]:
        return [SimpleNamespace(tid=tid, pid=5, core=0, priority=priority, status=status, pc=0x100000 + tid,
                                is_current=status == RUNNING)
                for tid, (priority, status, _) in self._made.items()]

    def _thread_runs(self) -> List[Tuple[int, int, int]]:
        return [(tid, MAY, self.frame_total if moves else 7) for tid, (_, _, moves) in self._made.items()]

    def _code_map(self) -> None:
        return None


def _watched(made: dict) -> dict:
    """``{starved tid: the tid named as holder}`` after four looks."""
    emu = _Threads(made)
    watcher = _starved._Watcher(emu, 1.0)
    for frame in (30, 60, 90, 120):
        emu.frame_total = frame
        watcher.at_cut(frame, False)
    for found in watcher.found:
        assert ("held by no thread seen" in _starved.warning(found)) == (found.running_tid is None)
    return {found.tid: found.running_tid for found in watcher.found}


@pytest.mark.parametrize("worker", (49, 48), ids=("weaker", "equal"))
@pytest.mark.parametrize("loop", ((24, RUNNING, False), (24, READY, True)), ids=("running", "ran since the look"))
def test_a_second_starved_thread_is_not_named_as_holder(worker: int, loop: tuple) -> None:
    assert _watched({1: (48, READY, False), 2: (worker, READY, False), 3: loop}) == {1: 3, 2: 3}


def test_with_no_thread_seen_to_run_nobody_is_named() -> None:
    assert _watched({1: (48, READY, False), 2: (48, READY, False), 3: (24, WAITING, True)}) == {1: None, 2: None}


def test_a_thread_that_is_gone_is_forgotten() -> None:
    seen: dict = {}
    _starved.judge(seen, [_starved.Row(7, READY, MAY, 1, 0)], 2.0)
    _starved.judge(seen, [], 2.0)
    assert seen == {}


def test_the_difference_of_two_readings_and_what_run_prints() -> None:
    earlier = _card.of(range(15))
    later = _card.of([value * 3 for value in range(15)])
    assert later - earlier == _card.of([value * 2 for value in range(15)])
    work = _card.of([2, 1000, 2048000, 0, 0] + [0] * 10)
    assert _card.lines(work) == ["card: 2 opens, 1,000 reads (2.0 MB, 2 KB each), 0 writes",
                                 _card.NOT_CONSOLE_SPEED]
    assert _card.lines(_card.of([0] * 5 + [1, 1, 100, 1, 5] + [0] * 5))[1] == \
        "card, RomFS: 1 open, 1 read (100 bytes, 100 bytes each), 1 write (5 bytes)"
    assert _card.lines(None) == []


def test_the_card_figures_of_a_scene_and_their_marks() -> None:
    found = _speed.numbers(dataclasses.replace(SCENE, card=(2, 400, 409600, 100, 31)))
    assert [found[key] for key in CARD_KEYS] == [0.01, 2.0, 2.0, 0.5, 31]
    assert "marks" not in found or not set(CARD_KEYS) & set(found["marks"])
    older = _speed.numbers(dataclasses.replace(SCENE, card=()))
    assert all(older[key] is None and older["marks"][key] == "needs core lazpy.17" for key in CARD_KEYS)
    unasked = _speed.numbers(SCENE)
    assert all(unasked[key] is None and key not in unasked.get("marks", {}) for key in CARD_KEYS)


def test_more_card_work_is_judged_but_more_romfs_reads_too_and_the_worst_frame_not() -> None:
    old = _speed.numbers(dataclasses.replace(SCENE, card=(2, 400, 409600, 100, 31)))
    new = _speed.numbers(dataclasses.replace(SCENE, card=(2, 800, 409600, 300, 90)))
    assert _speed.more(old, new, {}, {}) == ["card_reads", "romfs_reads"]


def test_a_saved_scene_keeps_its_card_work_and_an_older_one_has_none() -> None:
    kept = dataclasses.replace(SCENE, card=(2, 400, 409600, 100, 31))
    assert _scene.Scene.from_json(kept.to_json()) == kept
    older = json.loads(kept.to_json())
    del older["card"]
    assert _scene.Scene.from_json(json.dumps(older)).card is None


class _Rows(list):
    dropped = 0


class _Fake:
    """As much of an Emulator as ``play`` uses; each frame reads the card ``per_frame`` more times."""

    model = None
    busy = (0, 0, 0, 0)
    gpu = SimpleNamespace(watch=lambda **what: None, draws=lambda: _Rows(), load=lambda: None)

    def __init__(self, app: Path, per_frame: Optional[Tuple[int, ...]]) -> None:
        self.app, self.per_frame, self.frames = app, per_frame, 0
        self.reads = 5                                  # from before the piece

    @property
    def card_work(self) -> Any:
        if self.per_frame is None:
            raise _scene.NeedsLazpyCore("no counts here")
        return _card.of([0, self.reads, self.reads * 10, 0, 0, 0, self.reads * 2, 0, 0, 0] + [0] * 5)

    def set_input(self, **held: Any) -> None:
        pass

    def load_state(self, state: Any) -> None:
        pass

    def run(self, frames: int, **how: Any) -> Any:
        if self.per_frame:
            self.reads += self.per_frame[self.frames]
        self.frames += 1
        return SimpleNamespace(stopped_by="frames")

    def screens(self) -> Any:
        return bytes(400 * 240 * 4), bytes(320 * 240 * 4)

    def count_pictures(self) -> Any:
        return SimpleNamespace(frames=0, top=0, bottom=0, longest_top=(0, 0), longest_bottom=(0, 0), stop=lambda: None)


def test_play_takes_the_card_work_of_the_piece_and_its_worst_frame(tmp_path: Path) -> None:
    app = tmp_path / "app"
    app.write_bytes(b"app")

    def played(per_frame: Any, **how: Any) -> Any:
        emu = _Fake(app, per_frame)
        return _scene.play(emu, "state", frames=3, wait=2, look_every=3, window=1, core=app, **how).card

    assert played((100, 100, 3, 9, 4)) == (0, 16, 160, 32, 9)      # the two frames of the wait are not in the piece
    assert played(None) == ()
    assert played((1, 1, 1, 1, 1), count=False) is None
