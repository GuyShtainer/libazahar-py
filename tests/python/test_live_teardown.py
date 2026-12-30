"""The live-test teardown helpers (laz-1100 F9), no emulator: a holder is reaped whatever state its session file says,
with its descendants, and a listing that keeps failing is reported instead of hiding the holders."""
from __future__ import annotations

import os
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
        # a Windows venv launcher ends by itself once its child is killed, so not every pid needs a signal: all must be gone
        assert set(signalled) & set(kids), f"no child of {holder.pid} was signalled: {kids}, {signalled}"
        left = [pid for pid in [holder.pid, *kids] if not _wait_dead(pid)]
        assert not left, f"still running after the reap: {left}; listed {kids} under {holder.pid}, signalled {signalled}"
    finally:
        for pid in [holder.pid] + liveproc.descendants(holder.pid):
            try:
                liveproc.kill(pid)
            except OSError:
                pass
        holder.wait(timeout=5)


def test_a_parent_pid_left_over_from_a_dead_parent_is_not_a_descendant():
    """Windows keeps a dead parent's pid in its children's rows and reuses pids: 40 names 10 as parent, but 40 was made
    before the 10 that runs now, so it is not 10's child."""
    parents = {11: 10, 12: 11, 40: 10, 41: 40}
    made = {10: 500, 11: 510, 12: 520, 40: 100, 41: 110}
    assert liveproc.walk(parents, 10, made) == [11, 12]
    assert liveproc.walk(parents, 10) == [11, 40, 12, 41]          # no creation times (macOS): every row counts
    assert liveproc.walk({11: 10, 12: 11}, 10, {10: 5, 11: 6}) == [11]   # a process we could not open is left out


@pytest.mark.skipif(sys.platform != "win32", reason="creation times are read on Windows only")
def test_the_creation_times_hold_for_a_real_chain():
    holder = subprocess.Popen([sys.executable, "-c", CHILD])
    try:
        deadline = time.monotonic() + 5
        while not liveproc.descendants(holder.pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        made = liveproc.creation_times()
        kids = liveproc.descendants(holder.pid)
        assert kids and holder.pid in made and all(made[kid] >= made[holder.pid] for kid in kids)
    finally:
        liveproc.reap([holder.pid])
        holder.wait(timeout=5)


def test_a_booting_holder_with_no_holder_json_or_lock_yet_is_found_by_its_command_line(tmp_path):
    """laz-1100 winreap: a test that ends while its holder still boots (no holder.json, maybe no holder.lock) left it running."""
    import conftest
    folder = tmp_path / "live" / "boot1"
    folder.mkdir(parents=True)
    (folder / "session.json").write_text("{}")
    holder = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(60)", str(folder)])
    try:
        deadline = time.monotonic() + 5
        while not conftest._pids_naming(folder) and time.monotonic() < deadline:
            time.sleep(0.1)
        assert holder.pid in conftest._pids_naming(folder), "the process list does not show the booting holder"
        conftest._stop_leaked_holders(tmp_path)
        holder.wait(timeout=5)                           # reap our own zombie
        assert _wait_dead(holder.pid), "the booting holder was left running"
    finally:
        liveproc.reap([holder.pid])
        holder.wait(timeout=5)


def test_a_folder_deleted_under_the_search_does_not_hide_the_other_sessions(tmp_path, monkeypatch):
    """laz-5500: a stopped session deleted its ``sys`` folder between the listing of its parent and its own."""
    import conftest
    for name in ("a", "b"):
        (tmp_path / "live" / name / "sys").mkdir(parents=True)
        (tmp_path / "live" / name / "session.json").write_text("{}")
    gone, scandir, hits = tmp_path / "live" / "a" / "sys", os.scandir, []

    def deleting(path):
        if os.fspath(path) == str(gone):
            gone.rmdir()
            hits.append(path)
        return scandir(path)

    monkeypatch.setattr(os, "scandir", deleting)
    assert conftest._session_folders(tmp_path) == [tmp_path / "live" / "a", tmp_path / "live" / "b"]
    assert hits, "the folder was never searched: the test proves nothing"


def test_the_linux_process_list_is_read_from_proc(tmp_path):
    """A made-up /proc: the folder is found among the arguments; a process that ended, one with no arguments (a kernel
    thread) and entries that are no process are passed over."""
    import conftest
    for name, line in (("41", b"python3\0-c\0pass\0/tmp/a b/live/boot1\0"), ("42", b"python3\0/tmp/other\0"), ("2", b""),
                       ("self", b"/tmp/a b/live/boot1\0"), (str(os.getpid()), b"/tmp/a b/live/boot1\0")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "cmdline").write_bytes(line)
    (tmp_path / "43").mkdir()                            # ended between the listing and the read
    assert conftest._linux_pids_naming("/tmp/a b/live/boot1", tmp_path) == [41]


def test_the_linux_cpu_time_is_user_plus_system():
    stat = "77 (a (b) c) S 1 77 77 0 -1 4194304 500 0 0 0 250 50 9 9 20 0 1 0 12345 1 1"
    assert liveproc.linux_stat_seconds(stat, 100) == 3.0


def test_a_listing_that_keeps_failing_is_reported(monkeypatch):
    def failing():
        raise FileNotFoundError("folder removed under the listing")
    monkeypatch.setattr(session_tests.live, "sessions", failing)
    monkeypatch.setattr(session_tests.time, "sleep", lambda seconds: None)
    with pytest.raises(RuntimeError, match="holders may be left running"):
        session_tests._sessions_settled()
