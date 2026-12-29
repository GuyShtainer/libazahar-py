"""Phase 42 step A: the scene player on the real core. One boot of testapp's 3D scene with the cube.

Needs our core lazpy.7 (LAZ_CORE) and the test app in build/."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import pytest

import testapp_log
from conftest import _exports, _missing
from libazahar import Emulator, _scene

pytestmark = pytest.mark.slow

FRAMES, LOOK = 60, 30
STEPS = "wait 10; press A 12; wait 37"


def _pressed(emu: Emulator) -> int:
    """The frame counter of the first log line with a button held."""
    lines = (emu.sd / "testapp" / "log.txt").read_text().splitlines()
    rows = (testapp_log.parse_line(line) for line in lines)
    return next(row["f"] for row in rows if row and row["kind"] == "frame" and row["k"])


def _frames(emu: Emulator) -> list:
    lines = (emu.sd / "testapp" / "log.txt").read_text().splitlines()
    rows = (testapp_log.parse_line(line) for line in lines)
    return [row["f"] for row in rows if row and row["kind"] == "frame"]


@pytest.fixture(scope="module")
def played(host_paths: Any, tmp_path_factory: pytest.TempPathFactory) -> Dict[str, Any]:
    if not _exports(host_paths.core, "lazpy_draw_watch"):
        _missing(host_paths.core, "set LAZ_CORE to a lazpy.7 core", "lazpy_core")
    work: Path = tmp_path_factory.mktemp("scene")
    testapp_log.write_control(work / "seed", draw="3d")
    seen: Dict[str, Any] = {}
    with Emulator(host_paths.app, work / "w", sd_seed=work / "seed") as emu:
        emu.run(90)
        state = work / "scene.state"
        emu.save_state(state)
        seen["saved_at"] = _frames(emu)[-1]
        emu.set_input(buttons=1)                    # held input: the player lets go before it loads
        seen["first"] = _scene.play(emu, state, STEPS, FRAMES, LOOK)
        seen["pressed"] = _pressed(emu)
        seen["again"] = _scene.play(emu, state, STEPS, FRAMES, LOOK)
        seen["late"] = _scene.play(emu, state, STEPS, FRAMES, LOOK, wait=5, moved=3,
                                   until=("testapp/log.txt", f"f={seen['saved_at'] + 20} "))
        seen["pressed_late"] = _pressed(emu)
    return seen


def test_the_same_piece_twice_is_the_same_scene(played: Dict[str, Any]) -> None:
    first = played["first"]
    assert played["again"] == first
    assert [look.frame for look in first.looks] == [30, 60]
    assert all(len(look.digests) == len(look.cells) == _scene.WINDOW for look in first.looks)
    assert first.drawn_frames == FRAMES == len(first.counts)
    assert first.total("draws") >= FRAMES and first.total("vertices") > 0 and first.total("copies") > 0
    assert _scene.Scene.from_json(first.to_json()) == first
    assert (first.ended, first.model) == ("", "new")


def test_wait_moved_and_until(played: Dict[str, Any]) -> None:
    late = played["late"]
    assert played["pressed_late"] - played["pressed"] == 5 + 3
    assert [look.frame for look in late.looks] == [30, 60]
    assert len(late.counts) == FRAMES
    assert late.text_frame is not None and 10 <= late.text_frame <= 20      # 20 frames after the save, 5 waited
    assert played["first"].text_frame is None
