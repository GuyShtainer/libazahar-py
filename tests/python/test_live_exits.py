"""Every exit path of a live session, through the CLI and a fake-emulator holder (fast, no core): review M1 and M3."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any, List

import pytest

from libazahar import _slots
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_recipe import records


def _folder(name: str) -> Path:
    return Path(os.environ["LAZ_LIVE_DIR"]) / name


def _end(name: str) -> dict:
    return json.loads((_folder(name) / "end.json").read_text())


@pytest.mark.parametrize("stop, code, reason", [("guest_error", 11, "guest-error"), ("host_timeout", 12, "timeout")])
def test_a_fatal_do_keeps_its_frames_in_the_recipe(cli, monkeypatch: pytest.MonkeyPatch, stop: str, code: int,
                                                   reason: str) -> None:
    """M1: the recipe replays up to the crash (frames 1..2 ran of 10; A is held on frames 1..3)."""
    monkeypatch.setenv("LAZ_FAKE_STOP", stop)
    monkeypatch.setenv("LAZ_FAKE_AT", "2")
    assert cli("live", "start", "e1", cli.app)[0] == 0
    got, reply = cli("live", "do", "e1", "press A 3; wait 7", "--embed", "none")
    assert got == code and reply["error"]["class"] in ("GuestError", "HostTimeout")
    assert _end("e1")["reason"] == reason
    text = (_folder("e1") / "recipe-1.txt").read_text()
    assert "# do 1 frames 1..2:" in text and "frames 1..0" not in text
    assert [r[0] for r in records(_folder("e1") / "recipe-1.txt")][:1] == ["1"]
    got, rec = cli("live", "recipe", "e1")
    assert got == 0 and rec["frames"] == 2
    assert max(int(r[0]) for r in records(Path(rec["path"]))) <= 2


def test_b_boot_failed_is_exit_3(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_BOOT_FAIL", "1")
    got, reply = cli("live", "start", "e2", cli.app)
    assert got == 3 and "boot-failed" in reply["error"]["message"]
    assert _end("e2")["reason"] == "boot-failed" and _end("e2")["exit_code"] == 3


def test_c_boot_timeout_is_exit_12(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_BOOT_S", "30")
    got, reply = cli("live", "start", "e3", cli.app, "--boot-timeout", "1", "--slot-wait", "1")
    assert got == 12 and reply["error"]["class"] == "HostTimeout"
    assert _end("e3")["reason"] == "boot-timeout"


def test_d_wait_timeout_is_exit_12(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_BOOT_S", "30")
    assert cli("live", "start", "e4", cli.app, "--no-wait")[0] == 0
    got, reply = cli("live", "wait", "e4", "--timeout", "0.5")
    assert got == 12 and reply["error"]["class"] == "HostTimeout"


def test_e_do_timeout_is_exit_12_and_the_session_goes_on(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_RUN_S", "3")           # each run takes 3 s in the holder; the client waits 0.3 s
    assert cli("live", "start", "e5", cli.app)[0] == 0
    got, reply = cli("live", "do", "e5", "wait 1", "--timeout", "0.3")
    assert got == 12 and reply["error"]["class"] == "HostTimeout"


def test_f_a_do_while_another_holds_the_call_lock_is_exit_13_busy(cli) -> None:
    assert cli("live", "start", "e6", cli.app)[0] == 0
    lock = _slots.try_lock(_folder("e6") / "call.lock")
    assert lock is not None
    try:
        got, reply = cli("live", "do", "e6", "wait 1", "--wait", "0.3")
    finally:
        lock.release()
    assert got == 13 and "busy" in reply["error"]["message"]
    assert cli("live", "do", "e6", "wait 1", "--embed", "none")[0] == 0     # nothing was harmed


def test_g_a_generic_holder_exception_is_exit_13_crashed(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_STOP", "raise:kaboom")
    assert cli("live", "start", "e7", cli.app)[0] == 0
    got, reply = cli("live", "do", "e7", "wait 3")
    assert got == 13 and "kaboom" in reply["error"]["message"]
    assert _end("e7")["reason"] == "crashed" and _end("e7")["exit_code"] == 13


def _address(name: str) -> str:
    return json.loads((_folder(name) / "holder.json").read_text())["address"]


@pytest.mark.parametrize("answer_challenge_first", [False, True])
def test_h_a_silent_client_cannot_block_the_holder(cli, monkeypatch: pytest.MonkeyPatch,
                                                   answer_challenge_first: bool) -> None:
    """m1: one client that connects and sends nothing (before or after the key challenge) delays a normal do by at most the wait."""
    import socket
    import sys
    from multiprocessing.connection import Client
    win = sys.platform == "win32"                      # the PC: a named pipe, the same challenge with the same deadline
    monkeypatch.setenv("LAZ_LIVE_CLIENT_WAIT_S", "1")
    assert cli("live", "start", "m1", cli.app)[0] == 0
    silent: Any
    if answer_challenge_first:
        silent = Client(_address("m1"), family="AF_PIPE" if win else "AF_UNIX", authkey=(_folder("m1") / "authkey").read_bytes())
    elif win:
        silent = open(_address("m1"), "r+b", buffering=0)      # connects to the pipe, answers nothing
    else:
        silent = socket.socket(socket.AF_UNIX)
        silent.connect(_address("m1"))
    try:
        began = time.monotonic()
        got, reply = cli("live", "do", "m1", "wait 2", "--embed", "none")
        assert got == 0 and reply["frames"] == 2
        assert time.monotonic() - began < 6
    finally:
        silent.close()


def test_i_an_end_that_raises_in_the_watchdog_still_frees_the_lock_and_exits(tmp_path: Path,
                                                                           monkeypatch: pytest.MonkeyPatch) -> None:
    """m3: the watchdog's ``_end`` raises: the serve lock is released and the process exit is still asked for."""
    import threading
    from libazahar import _live_holder
    holder = object.__new__(_live_holder.Holder)
    holder.ended, holder.serve_lock, holder.lock = False, threading.Lock(), None
    holder.idle_since, holder.session = time.monotonic() - 100, {"idle_min": 1}
    monkeypatch.setenv("LAZ_LIVE_IDLE_S", "0.2")
    monkeypatch.delenv("LAZ_LIVE_ALONE_FILE", raising=False)
    exits: List[int] = []
    monkeypatch.setattr(_live_holder.os, "_exit", exits.append)

    def boom(reason: str, **_: Any) -> None:
        raise RuntimeError("end blew up")

    monkeypatch.setattr(holder, "_end", boom)
    watch = threading.Thread(target=holder._watch, daemon=True)
    watch.start()
    watch.join(5)
    assert exits == [0] and not watch.is_alive()
    assert holder.serve_lock.acquire(blocking=False), "the serve lock stayed held"
    assert holder.ended


def _linked(cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, name: str, *extra: Any) -> Path:
    """Start ``name`` with one hard-linked SD file (link mode forced on every host); returns the source file."""
    monkeypatch.setenv("LAZ_LIVE_SD_MODE", "link")
    big = tmp_path / "big.bin"
    big.write_bytes(b"b" * 100)
    code, ready = cli("live", "start", name, cli.app, "--sd-link", f"{big}=g/big.bin", *extra)
    assert code == 0, ready
    return big


def _touch(big: Path) -> None:
    big.write_bytes(b"c" * 200)


def test_j_the_sd_link_guard_ends_a_session_at_do_save_state_and_stop(cli, monkeypatch: pytest.MonkeyPatch,
                                                                   tmp_path: Path) -> None:
    """m4: the guard runs after a do (once), a save-state drain and a stop, in link mode."""
    big = _linked(cli, monkeypatch, tmp_path, "g1")
    assert cli("live", "do", "g1", "wait 1", "--embed", "none")[0] == 0
    _touch(big)
    got, reply = cli("live", "do", "g1", "wait 1", "--embed", "none")
    assert got == 13 and reply["sd_link_modified"] == ["g/big.bin"] and _end("g1")["reason"] == "sd-link-modified"
    big = _linked(cli, monkeypatch, tmp_path, "g2")
    assert cli("live", "do", "g2", "wait 1", "--embed", "none")[0] == 0
    _touch(big)
    got, reply = cli("live", "save-state", "g2", tmp_path / "s.state", "--embed", "none")
    assert got == 13 and reply["sd_link_modified"] == ["g/big.bin"] and _end("g2")["reason"] == "sd-link-modified"
    big = _linked(cli, monkeypatch, tmp_path, "g3")
    assert cli("live", "do", "g3", "wait 1", "--embed", "none")[0] == 0
    _touch(big)
    got, reply = cli("live", "stop", "g3")
    assert got == 13 and reply["sd_link_modified"] == ["g/big.bin"] and _end("g3")["reason"] == "sd-link-modified"
    assert _end("g3")["sd_kept"] is True


def test_save_state_reports_the_linked_bytes(cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """laz-1009: the save-state reply says how many SD bytes were hard-linked (the --sd-link file) rather than copied."""
    _linked(cli, monkeypatch, tmp_path, "g5")
    got, reply = cli("live", "save-state", "g5", tmp_path / "s.state", "--embed", "none", "--timeout", "30")
    assert got == 0 and reply["sd_linked_bytes"] == 100 and "sd_bytes" in reply


def test_a_save_to_a_path_that_cannot_be_written_fails_only_that_step(cli, tmp_path: Path) -> None:
    """A parent that is a file, then a folder as the path: exit 13 each, no guest frame, and the session goes on."""
    blocker = tmp_path / "file"
    blocker.write_text("x")
    assert cli("live", "start", "g6", cli.app)[0] == 0
    code, before = cli("live", "do", "g6", "wait 3", "--embed", "none")
    assert code == 0
    for bad in (blocker / "s.state", tmp_path):
        got, reply = cli("live", "save-state", "g6", bad, "--embed", "none")
        assert got == 13 and reply["error"]["class"] == "StateError" and "cannot write" in reply["error"]["message"]
    got, saved = cli("live", "save-state", "g6", tmp_path / "s.state", "--embed", "none")
    assert got == 0 and saved["frame_total"] == before["frame_total"]
    assert blocker.read_text() == "x" and not (tmp_path / "s.state.tmp").exists()


def test_k_a_source_changed_while_the_sd_was_built_fails_the_start(cli, monkeypatch: pytest.MonkeyPatch,
                                                                  tmp_path: Path) -> None:
    """m4 at start: the SD is built, the emulator boots slowly, the source changes: the boot ends 13."""
    monkeypatch.setenv("LAZ_FAKE_BOOT_S", "15")     # a loaded machine takes seconds to return from start: the boot must outlast it
    big = _linked(cli, monkeypatch, tmp_path, "g4", "--no-wait")
    built = Path(os.environ["LAZ_LIVE_DIR"]) / "g4" / "sys" / "Azahar" / "sdmc" / "g" / "big.bin"
    deadline = time.monotonic() + 60                # the source must change AFTER the holder built the SD (a slow
    while not built.exists() and time.monotonic() < deadline:       # Windows spawn builds it seconds after --no-wait)
        time.sleep(0.05)
    assert built.exists(), "the holder never built the SD"
    _touch(big)
    got, reply = cli("live", "wait", "g4", "--timeout", "30")
    assert got == 14 and reply["end"]["reason"] == "sd-link-modified" and reply["end"]["exit_code"] == 13


@pytest.mark.parametrize("args", [("live", "start", "x", "app.3dsx", "--max", "5"), ("live", "do", "x", "--bogus"),
                                  ("live", "frobnicate"), ("live",)])
def test_l_a_usage_error_prints_one_json_object_with_exit_2(cli, args: Any) -> None:
    """m5: argparse's usage text never reaches stdout; one parseable JSON line with exit_code 2 does."""
    code, reply = cli(*args)
    assert code == 2 and isinstance(reply, dict) and reply["ok"] is False and reply["exit_code"] == 2
    assert reply["error"]["class"] == "ArgumentError" and reply["error"]["message"]
    code, text = cli(*args, "--plain") if args[-1] != "--bogus" else cli(*args)
    assert code == 2


def test_m_plain_keeps_lines_on_a_usage_error(cli) -> None:
    code, text = cli("live", "do", "x", "--bogus", "--plain")
    assert code == 2 and isinstance(text, str) and "exit_code=2" in text and "error ArgumentError" in text


def test_n_a_bad_live_max_is_a_json_error(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_LIVE_MAX", "abc")
    code, reply = cli("live", "start", "n1", cli.app)
    assert code == 2 and reply["error"]["class"] == "ArgumentError" and "LAZ_LIVE_MAX" in reply["error"]["message"]


def test_o_an_unexpected_exception_is_one_json_object_exit_13(monkeypatch: pytest.MonkeyPatch,
                                                              capsys: pytest.CaptureFixture) -> None:
    import argparse
    from libazahar import live

    def boom(args: Any) -> Any:
        raise KeyError("a bug")

    monkeypatch.setattr(live, "_run_verb", boom)
    code = live.command_live(argparse.Namespace(verb="list", plain=False))
    out = capsys.readouterr().out.strip().splitlines()
    assert code == 13 and len(out) == 1
    reply = json.loads(out[0])
    assert reply["ok"] is False and reply["exit_code"] == 13 and reply["error"]["class"] == "KeyError"


def test_p_a_running_name_is_2_even_when_the_cap_is_full(cli) -> None:
    """m6: the name is checked before the cap."""
    assert cli("live", "start", "p1", cli.app)[0] == 0
    assert cli("live", "start", "p2", cli.app)[0] == 0
    code, reply = cli("live", "start", "p1", cli.app)
    assert code == 2 and "already running" in reply["error"]["message"]
    code, reply = cli("live", "start", "p3", cli.app)
    assert code == 13 and "cap 2 of 2" in reply["error"]["message"]
    assert not _folder("p3").exists()


def test_q_the_holder_environment_is_the_allowlist_not_the_callers(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    """m8: a caller's secrets and unrelated names never reach the holder (the fake emulator lists its environment)."""
    monkeypatch.setenv("SECRET_TOKEN_Q", "x")
    monkeypatch.setenv("SSH_AUTH_SOCK", "/nowhere")
    monkeypatch.setenv("LAZ_KEEP_ME", "1")
    assert cli("live", "start", "q1", cli.app)[0] == 0
    names = json.loads((_folder("q1") / "env.json").read_text())
    assert "SECRET_TOKEN_Q" not in names and "SSH_AUTH_SOCK" not in names
    assert "LAZ_KEEP_ME" in names and "PATH" in names


def test_r_the_test_seams_pass_only_while_the_caller_is_testing() -> None:
    from libazahar.live import allowed_env
    seams = {"LAZ_LIVE_TESTING": "1", "LAZ_LIVE_HOLDER_SNIPPET": "x", "LAZ_LIVE_IDLE_S": "1", "LAZ_FAKE_STOP": "fault",
             "LAZ_LIVE_ALONE_FILE": "/a", "LAZ_CORE": "c", "SSH_AUTH_SOCK": "s", "PATH": "/bin"}
    kept = allowed_env(dict(seams))
    assert set(kept) == set(seams) - {"SSH_AUTH_SOCK"}
    seams.pop("LAZ_LIVE_TESTING")
    kept = allowed_env(dict(seams))
    assert set(kept) == {"LAZ_LIVE_ALONE_FILE", "LAZ_CORE", "PATH"}


def test_s_list_idle_comes_from_the_holders_own_clock(cli) -> None:
    """m9: a status call (which resets the holder's clock, not last.json's mtime) shows in ``list``."""
    from libazahar import live
    assert cli("live", "start", "s1", cli.app)[0] == 0
    assert cli("live", "do", "s1", "wait 1", "--embed", "none")[0] == 0
    time.sleep(8)
    assert cli("live", "list")[1]["sessions"][0]["idle_s"] >= 7.0
    live.attach("s1").call("status")
    idle = cli("live", "list")[1]["sessions"][0]["idle_s"]
    assert idle < 6.0, idle                       # a python start on the PC takes seconds; the status reset the clock


def test_t_size_counts_a_hard_linked_file_once(cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """m10: the 3 MB linked game is not counted in the session's size."""
    monkeypatch.setenv("LAZ_LIVE_SD_MODE", "link")
    big = tmp_path / "big.bin"
    big.write_bytes(b"b" * 3_000_000)
    assert cli("live", "start", "t1", cli.app, "--sd-link", f"{big}=g/big.bin")[0] == 0
    linked = _folder("t1") / "sys" / "Azahar" / "sdmc" / "g" / "big.bin"
    assert linked.stat().st_nlink == 2 or not linked.exists()
    assert cli("live", "list")[1]["sessions"][0]["size_mb"] < 1.0


def test_u_a_symlink_loop_in_the_seed_ends(tmp_path: Path) -> None:
    """m12: a link back to the seed, and a two-folder cycle, are each walked once and populate returns."""
    from libazahar._live_sd import populate
    seed = tmp_path / "seed"
    (seed / "a").mkdir(parents=True)
    (seed / "z").mkdir()
    (seed / "a" / "f.txt").write_text("f")
    (seed / "a" / "up").symlink_to(seed, target_is_directory=True)
    (seed / "a" / "to_z").symlink_to(seed / "z", target_is_directory=True)
    (seed / "z" / "to_a").symlink_to(seed / "a", target_is_directory=True)
    done: List[Any] = []
    import threading
    worker = threading.Thread(target=lambda: done.append(populate(tmp_path / "sd", seed)), daemon=True)
    worker.start()
    worker.join(20)
    assert done, "populate did not return: the loop was followed"
    assert (tmp_path / "sd" / "a" / "f.txt").read_text() == "f"
    assert not (tmp_path / "sd" / "a" / "up" / "a").exists()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only: route a, the holder's own environment")
@pytest.mark.usefixtures("route_a")
def test_m8_route_a_holder_boots_under_a_stripped_caller_environment(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    """m8 on the PC: the caller has only what a bare service has; the holder still boots (it finds python, its DLLs
    and a temp folder from the allowlisted names) and the unrelated names never reach it."""
    keep = {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "LOCALAPPDATA", "APPDATA",
            "USERPROFILE", "USERNAME", "HOME"}
    for key in list(os.environ):
        if key.upper() not in keep and not key.startswith(("LAZ_", "PYTEST")):
            monkeypatch.delenv(key)
    monkeypatch.setenv("SECRET_TOKEN_W", "x")
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "a")
    got, ready = cli("live", "start", "m8w", cli.app)
    assert got == 0 and ready["route"] == "win-a-breakaway", ready
    names = json.loads((_folder("m8w") / "env.json").read_text())
    assert "SECRET_TOKEN_W" not in names and {"PATH", "TEMP", "SYSTEMROOT"} <= {n.upper() for n in names}, names
    got, done = cli("live", "do", "m8w", "wait 2", "--embed", "none")
    assert got == 0 and done["frames"] == 2, done
