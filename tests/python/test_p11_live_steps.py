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
