"""Phase 15 review, finding 1, on the real core: a breakpoint in the first frame of a ``do`` (0 frames reported) leaves that
frame open with its input already in the guest. The session must know it: a waiting release stays released, and the
way out in USING.md lets go of a combo that began there. The probe app's log ring is the witness, as in ``test_p15_combo_live.py``.
Slow: run under the Mac lock or on the PC."""
from __future__ import annotations

from typing import Any, List

import pytest

import probe_ring as pr
from test_live_session_live import cli  # noqa: F401  (the real-core fixture)
from test_p15_combo_live import COMBO, active, neutral, read_ring

pytestmark = pytest.mark.slow

A_BIT = 1


@pytest.fixture
def session(cli, probe_app, tmp_path) -> Any:  # noqa: F811
    app, elf = probe_app
    seed = tmp_path / "seed"
    (seed / "probe").mkdir(parents=True)
    (seed / "probe" / "control.txt").write_text("", encoding="utf-8")
    code, ready, _ = cli("live", "start", "of15", app, "--elf", elf, "--sd-seed", seed)
    assert code == 0, ready
    yield cli
    assert cli("live", "stop", "of15")[0] == 0


def do(cli: Any, steps: str, frames: int) -> None:  # noqa: F811
    code, reply, _ = cli("live", "do", "of15", steps, "--no-shot")
    assert code == 0 and reply["frames"] == frames, reply


def stop_in_first_frame(cli: Any, steps: str) -> None:  # noqa: F811
    """Run ``steps`` into a breakpoint on the frame's first pad read, take the breakpoint away, finish 5 frames."""
    code, reply, _ = cli("live", "break", "of15", "add", "hidScanInput")
    assert code == 0, reply
    code, reply, _ = cli("live", "do", "of15", steps, "--no-shot")
    assert code == 0 and reply["stopped_by"] == "breakpoint" and reply["frames"] == 0, reply
    code, reply, _ = cli("live", "break", "of15", "clear")
    assert code == 0, reply
    code, reply, _ = cli("live", "continue", "of15", 5)
    assert code == 0 and reply["frames"] == 5, reply


def last_frames(cli: Any, count: int) -> List[pr.Frame]:  # noqa: F811
    return read_ring(cli, "of15").frames[-count:]


def test_a_waiting_release_stays_released_after_a_stop_in_the_first_frame(session) -> None:
    do(session, "wait 60; hold A 10", 70)
    assert all(s.hid_keys & A_BIT for f in last_frames(session, 3) for s in f.samples), "A is down before the stop"
    stop_in_first_frame(session, "wait 30")
    do(session, "touch 100 100 4; wait 2", 7)                        # touch adds one frame for its release
    seen = [s for f in last_frames(session, 10) for s in f.samples]
    assert any((s.touch_x, s.touch_y) == (100, 100) for s in seen), "the touch reached the guest"
    assert not any(s.hid_keys & A_BIT for s in seen), "A went down again with the touch"


def test_the_documented_way_out_lets_go_of_a_combo_that_began_in_the_stopped_frame(session) -> None:
    do(session, "wait 60", 60)
    stop_in_first_frame(session, f"{COMBO} 30")
    assert all(active(s) for f in last_frames(session, 3) for s in f.samples), "the combo is down"
    do(session, "up all; combo touch 160 120 circle 0 0 cstick 0 0 1; wait 5", 6)       # USING.md: keys, then touch and sticks
    assert all(neutral(s) for f in last_frames(session, 3) for s in f.samples), "everything is up"


def test_a_stop_before_the_first_frame_with_the_automatic_shot_keeps_the_session(session) -> None:
    code, reply, _ = session("live", "break", "of15", "add", "main")
    assert code == 0, reply
    code, reply, _ = session("live", "do", "of15", "wait 30")                   # the default shot: the host has no frame to shoot yet
    assert code == 0 and reply["stopped_by"] == "breakpoint", reply
    first = reply["frames"]
    assert bool(reply["shots"]) == (first > 0), reply
    assert session("live", "break", "of15", "clear")[0] == 0
    code, reply, _ = session("live", "do", "of15", "wait 30") if not reply.get("stop") else session("live", "continue", "of15", 30)
    assert code == 0 and reply["frames"] == 30, reply
