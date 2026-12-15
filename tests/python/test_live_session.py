"""Live sessions against the real spawn, locks and socket, with a fake emulator in the holder (fast, no core)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from multiprocessing.connection import AuthenticationError, Client
from pathlib import Path
from typing import Any, Dict, List

import pytest

import liveproc
from libazahar import SessionEnded, SessionNotFound, live
from libazahar.errors import ArgumentError, HostError

HERE = Path(__file__).resolve().parent
PKG = HERE.parents[1] / "python"
SNIPPET = (f"import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,{str(HERE)!r});"
           "from fakeholder import main;sys.exit(main(sys.argv[1]))")
DRIVER = ("import sys,json;sys.path.insert(0,%r);from libazahar import live;from libazahar.errors import LibAzaharError\n"
          "try:\n    s=live.start(sys.argv[1],sys.argv[2]);print(json.dumps(s.ready));sys.exit(0)\n"
          "except LibAzaharError as e:\n    print(e);sys.exit(live.exit_code_of(e))\n" % str(PKG))
DO_DRIVER = ("import sys;sys.path.insert(0,%r);from libazahar import live\n"
             "live.attach(sys.argv[1]).do(sys.argv[2])\n" % str(PKG))


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A private live root, the fake holder, and an app file; every session is stopped afterwards."""
    root = tmp_path / "live"
    monkeypatch.setenv("LAZ_LIVE_DIR", str(root))
    monkeypatch.setenv("LAZ_LIVE_TESTING", "1")
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", SNIPPET)
    monkeypatch.delenv("LAZ_LIVE_MAX", raising=False)
    monkeypatch.delenv("LAZ_LIVE_ALONE_FILE", raising=False)
    app = tmp_path / "app.3dsx"
    app.write_bytes(b"x")
    yield app
    _reap_sessions(_sessions_settled())


def _reap_sessions(infos: List[Any]) -> List[int]:
    """Kill every listed holder that still runs, whatever its state (a stopping holder holds files too), with its
    descendants."""
    return liveproc.reap(info.pid for info in infos if info.pid)


def _sessions_settled() -> List[Any]:
    """``live.sessions()``, tried again when a holder's slim-down removes a folder under the listing (Windows).
    A listing that keeps failing raises: a holder it hid would leak, so the teardown says so."""
    for _ in range(20):
        try:
            return list(live.sessions())
        except FileNotFoundError:
            time.sleep(0.2)
    raise RuntimeError("live.sessions() kept failing with FileNotFoundError: holders may be left running")


def _descendants(pid: int) -> List[int]:
    return liveproc.descendants(pid)


def _gone(pid: int, within: float = 5.0) -> bool:
    end = time.monotonic() + within
    while time.monotonic() < end:
        if not liveproc.alive(pid):
            return True
        time.sleep(0.05)
    return False


def _driver(name: str, app: Path, **extra: str) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-I", "-c", DRIVER, name, str(app)], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, env={**os.environ, **extra})


def test_a_start_do_shot_save_load_stop(env: Path, tmp_path: Path) -> None:
    s = live.start("a1", env)
    assert s.ready["exact"] is True and s.ready["fault"] is True
    r = s.do("press A 6; wait 4")
    assert (r.frames, r.frame_total, r.stopped_by, r.exit_code) == (11, 11, "frames", 0)
    assert r.shots and Path(r.shots[-1]["top"]).is_file()
    assert s.shot()["shots"]
    saved = s.save_state(tmp_path / "st")
    assert saved.frame_total == 11
    s.do("wait 5")
    assert s.load_state(tmp_path / "st", show=False)["frame_total"] == 11
    pid = s.ready["pid"]
    end = s.stop()
    assert end["reason"] == "stopped" and _gone(pid)
    with pytest.raises(SessionEnded):
        live.attach("a1")


def test_b_start_returns_when_the_caller_captures_output(env: Path) -> None:
    began = time.monotonic()
    done = subprocess.run([sys.executable, "-I", "-c", DRIVER, "b1", str(env)], capture_output=True, text=True,
                          timeout=20, env=dict(os.environ))
    assert done.returncode == 0, done.stdout + done.stderr
    assert time.monotonic() - began < 15
    live.attach("b1").stop()


def test_b2_spawn_returns_at_once_though_the_holder_keeps_running(env: Path, tmp_path: Path,
                                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    """The intermediate gives the holder no pipe of the caller, so a caller that reads the pipes never waits on it."""
    from libazahar import _live_spawn
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", "import time;time.sleep(6)")
    folder = tmp_path / "sp"
    folder.mkdir()
    began = time.monotonic()
    pid = _live_spawn.spawn_holder(folder)
    try:
        assert time.monotonic() - began < 3
        assert liveproc.alive(pid)                      # still running, though the spawn call returned
    finally:
        liveproc.kill(pid)


def test_c_start_killed_during_boot_leaves_the_holder_running(env: Path) -> None:
    proc = _driver("c1", env, LAZ_FAKE_BOOT_S="3")
    folder = live.live_root() / "c1"
    end = time.monotonic() + 15
    while time.monotonic() < end and not (live._held(folder / "holder.lock")):
        time.sleep(0.05)
    assert live._held(folder / "holder.lock")
    # POSIX: the holder was reparented, so a tree kill finds nothing of it. Windows keeps the parent link, so only the
    # driver is ended (the ssh job kill is checked end to end in tests/live_ssh_check.py).
    victims = [proc.pid] if sys.platform == "win32" else _descendants(proc.pid) + [proc.pid]
    for pid in victims:
        try:
            liveproc.kill(pid)
        except OSError:
            pass
    proc.wait(timeout=5)
    ready = live._attach_any("c1").wait(30)
    assert ready["name"] == "c1"
    live.attach("c1").stop()


def test_d_two_concurrent_starts_of_one_name_give_one_ready(env: Path) -> None:
    first = _driver("d1", env, LAZ_FAKE_BOOT_S="2")
    second = _driver("d1", env, LAZ_FAKE_BOOT_S="2")
    codes = sorted([first.wait(timeout=30), second.wait(timeout=30)])
    assert codes == [0, 2]
    live.attach("d1").stop()


def test_e_clean_during_boot_removes_nothing(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_BOOT_S", "2")
    s = live.start("e1", env, wait=False)
    assert live.clean(all=True) == []
    assert (live.live_root() / "e1").is_dir()
    assert s.wait(30)["name"] == "e1"
    s.stop()


def test_f_a_wrong_authkey_is_refused_and_the_session_lives(env: Path) -> None:
    s = live.start("f1", env)
    info = json.loads((s.folder / "holder.json").read_text())
    with pytest.raises(AuthenticationError):
        Client(info["address"], family="AF_PIPE" if sys.platform == "win32" else "AF_UNIX", authkey=b"wrong-key")
    assert s.do("wait 2").frames == 2
    s.stop()


def test_g_an_unknown_name_is_exit_14(env: Path) -> None:
    with pytest.raises(SessionNotFound) as err:
        live.attach("nope")
    assert live.exit_code_of(err.value) == 14


def test_h_a_fault_ends_the_session_with_exit_11(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_STOP", "fault")
    monkeypatch.setenv("LAZ_FAKE_AT", "5")
    s = live.start("h1", env)
    r = s.do("wait 20")
    assert r.exit_code == 11 and r.stopped_by == "fault" and r.fault["addr"] == 4
    assert (s.folder / "end.json").is_file()
    assert json.loads((s.folder / "end.json").read_text())["reason"] == "fault"
    with pytest.raises(SessionEnded) as err:
        s.do("wait 1")
    assert live.exit_code_of(err.value) == 14
    assert not live._alive(s.folder) or _gone(s.ready["pid"])


def test_i_a_guest_exit_is_exit_10_then_14(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_STOP", "guest_exited")
    monkeypatch.setenv("LAZ_FAKE_AT", "3")
    s = live.start("i1", env)
    r = s.do("wait 10")
    assert r.exit_code == 10 and r.stopped_by == "guest_exited"
    with pytest.raises(SessionEnded):
        s.do("wait 1")


def test_j_two_concurrent_calls_are_serialised(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_RUN_S", "1")
    s = live.start("j1", env)
    totals: List[int] = []
    began = time.monotonic()
    threads = [threading.Thread(target=lambda: totals.append(s.do("wait 3").frame_total)) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert sorted(totals) == [3, 6] and time.monotonic() - began >= 2.0
    s.stop()


def test_k_a_client_killed_mid_do_leaves_the_session_alive(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_RUN_S", "2")
    s = live.start("k1", env)
    proc = subprocess.Popen([sys.executable, "-I", "-c", DO_DRIVER, "k1", "wait 4"], env=dict(os.environ))
    connected = time.monotonic() + 30                   # the driver holds call.lock while its request is open
    while time.monotonic() < connected and not live._held(s.folder / "call.lock"):
        time.sleep(0.02)
    time.sleep(0.3)
    proc.kill()
    proc.wait(timeout=5)
    end = time.monotonic() + 15
    while time.monotonic() < end and not (s.folder / "last.json").exists():
        time.sleep(0.1)
    assert s.last()["frame_total"] == 4
    assert s.do("wait 2").frame_total == 6
    s.stop()


def test_l_shot_right_after_start_is_exit_2(env: Path) -> None:
    s = live.start("l1", env)
    with pytest.raises(ArgumentError, match="no frame yet") as err:
        s.shot()
    assert live.exit_code_of(err.value) == 2
    s.stop()


def test_m_a_third_start_hits_the_cap_and_spawns_nothing(env: Path) -> None:
    one, two = live.start("m1", env), live.start("m2", env)
    with pytest.raises(HostError, match="cap 2 of 2") as err:
        live.start("m3", env)
    assert live.exit_code_of(err.value) == 13
    assert not (live.live_root() / "m3").exists()
    one.stop()
    two.stop()
