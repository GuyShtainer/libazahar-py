"""The live-test teardown helpers (laz-1100 F9), no emulator: a holder is reaped whatever state its session file says,
with its descendants, and a listing that keeps failing is reported instead of hiding the holders."""
from __future__ import annotations

import subprocess
import sys
import time
from typing import NamedTuple

import pytest

import liveproc
import test_live_session as session_tests

CHILD = "import subprocess,sys,time;subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']);time.sleep(60)"


class Info(NamedTuple):
    state: str
    pid: int


def _wait_dead(pid: int, within: float = 5.0) -> bool:
    end = time.monotonic() + within
    while time.monotonic() < end:
        if not liveproc.alive(pid):
            return True
        time.sleep(0.05)
    return False


def test_a_stopping_holder_and_its_child_are_killed():
    holder = subprocess.Popen([sys.executable, "-c", CHILD])
    try:
        deadline = time.monotonic() + 5
        while not liveproc.descendants(holder.pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        kids = liveproc.descendants(holder.pid)
        assert kids, "the fake holder never started its child"
        signalled = session_tests._reap_sessions([Info("stopping", holder.pid), Info("dead", 0)])
        holder.wait(timeout=5)                           # reap our own zombie
        assert holder.pid in signalled and set(kids) <= set(signalled)
        assert all(_wait_dead(kid) for kid in kids)
    finally:
        for pid in [holder.pid] + liveproc.descendants(holder.pid):
            try:
                liveproc.kill(pid)
            except OSError:
                pass
        holder.wait(timeout=5)


def test_a_listing_that_keeps_failing_is_reported(monkeypatch):
    def failing():
        raise FileNotFoundError("folder removed under the listing")
    monkeypatch.setattr(session_tests.live, "sessions", failing)
    monkeypatch.setattr(session_tests.time, "sleep", lambda seconds: None)
    with pytest.raises(RuntimeError, match="holders may be left running"):
        session_tests._sessions_settled()
