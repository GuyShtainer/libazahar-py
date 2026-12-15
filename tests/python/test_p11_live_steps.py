"""Phase 11 L4 (laz-1110): the live steps ``until`` and ``drag``, ``do --audio``, ``live threads``, the protocol number.

Pure compile tests plus the fake holder (tests/python/fakeholder.py); no core."""
import os
import sys
from pathlib import Path

import pytest

from libazahar import ArgumentError, Touch
from libazahar._live_steps import compile_steps

# ---- until ----


def test_until_uses_n_frames_and_carries_the_stop_rule():
    c = compile_steps("wait 5; until out.txt READY 90")
    assert c.frames == 95 and (c.until.file, c.until.text, c.until.frames) == ("out.txt", "READY", 90)


def test_until_text_may_hold_spaces():
    assert compile_steps("until log/a.txt hello big world 30").until.text == "hello big world"


def test_until_in_the_middle_is_refused():
    with pytest.raises(ArgumentError, match=r"step 2: until must be the last step"):
        compile_steps("until a.txt X 10; wait 5")


def test_until_twice_is_refused():
    with pytest.raises(ArgumentError, match="step 2: until must be the last step"):
        compile_steps("until a.txt X 10; until a.txt Y 10")


@pytest.mark.parametrize("text", ["until a.txt X", "until a.txt X 0", "until ../a.txt X 5", "until /a.txt X 5",
                                  "until a.txt X abc"])
def test_until_bad_forms(text):
    with pytest.raises(ArgumentError):
        compile_steps(text)


def test_no_until_means_no_stop_rule():
    assert compile_steps("wait 3").until is None


# ---- drag ----


def _touches(c):
    return [(f, i) for f, i in c.items if isinstance(i, Touch)]


def test_drag_runs_a_straight_line_and_ends_on_the_end_point():
    c = compile_steps("drag 10 20 50 100 4")
    points = _touches(c)
    assert points[0] == (1, Touch(10, 20))
    assert points[4] == (5, Touch(50, 100))              # f + N is exactly the end point
    assert [t.x for _, t in points[:5]] == [10, 20, 30, 40, 50]
    assert [t.y for _, t in points[:5]] == [20, 40, 60, 80, 100]
    assert c.items[5] == (6, Touch.up) and c.frames == 6


def test_drag_one_pixel_steps_never_overshoot():
    xs = [t.x for _, t in _touches(compile_steps("drag 0 0 3 0 7"))[:8]]
    assert xs[0] == 0 and xs[-1] == 3 and xs == sorted(xs)


def test_drag_backwards():
    points = _touches(compile_steps("drag 100 100 0 0 2"))
    assert [t.x for _, t in points[:3]] == [100, 50, 0]


def test_drag_checks_the_touch_area():
    with pytest.raises(ArgumentError):
        compile_steps("drag 0 0 320 10 3")


def test_drag_arity():
    with pytest.raises(ArgumentError, match="drag takes X1 Y1 X2 Y2 N"):
        compile_steps("drag 1 2 3 4")


def test_drag_then_until_is_fine():
    assert compile_steps("drag 1 1 9 9 2; until a.txt X 10").frames == 4 + 10


# ---- through the fake holder ----
from libazahar import live                                   # noqa: E402
from test_live_session import env                            # noqa: E402,F401  (the private live root and the fake holder)


def _log_text(name):
    found = list((live.live_root() / name).rglob("host.log"))
    return found[0].read_text() if found else ""


def test_until_reaches_the_emulator_as_a_stop_rule(env, monkeypatch):
    monkeypatch.setenv("LAZ_FAKE_STOP", "sd_text")
    monkeypatch.setenv("LAZ_FAKE_AT", "12")
    s = live.start("u1", env)
    try:
        r = s.do("wait 3; until out/log.txt DONE 100")
        assert "stop out/log.txt:DONE" in _log_text("u1")
        assert (r.frames, r.stopped_by, r.exit_code) == (12, "sd_text", 0)
        assert r.frame_total == 12
        assert len(r.shots) == 1 and r.shots[0]["frame_total"] == 12      # the last shot is where it stopped
    finally:
        s.stop()


def test_until_that_never_hits_runs_all_n_frames(env):
    s = live.start("u2", env)
    try:
        r = s.do("until out/log.txt NEVER 40")
        assert (r.frames, r.stopped_by) == (40, "frames")
    finally:
        s.stop()


def test_until_in_the_middle_is_an_argument_error_from_the_session(env):
    s = live.start("u3", env)
    try:
        with pytest.raises(ArgumentError, match="until must be the last step"):
            s.do("until a.txt X 5; wait 2")
    finally:
        s.stop()


def test_drag_runs_in_a_live_do(env):
    s = live.start("d1", env)
    try:
        r = s.do("drag 10 10 90 90 8")
        assert r.frames == 10 and r.stopped_by == "frames"
    finally:
        s.stop()
