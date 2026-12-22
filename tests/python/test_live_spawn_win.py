"""The Windows ways to start a holder and the Windows guards of ``live.start`` (docs/plans/phase-10.md D2, D3, D5, D16).

The first half runs everywhere (``subprocess`` is replaced); the second half runs on Windows only, with the fake holder.
"""
from __future__ import annotations

import base64
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

import pytest

import liveproc
from libazahar import _live_spawn, live
from libazahar.errors import ArgumentError, HostError
from test_live_session import env  # noqa: F401  (fixture: private live root, fake holder, an app file)

_ON_WINDOWS = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


class _FakePopen:
    calls: List[Dict[str, Any]] = []

    def __init__(self, argv: List[str], **kwargs: Any) -> None:
        self.pid = 4242
        _FakePopen.calls.append({"argv": argv, **kwargs})


def _as_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_live_spawn, "_WIN", True)
    monkeypatch.delenv("LAZ_LIVE_ROUTE", raising=False)


def test_the_route_a_flags_are_the_tested_set() -> None:
    assert _live_spawn.ROUTE_A_FLAGS == 0x01004208
    assert _live_spawn.ROUTE_A_FLAGS & _live_spawn.CREATE_BREAKAWAY_FROM_JOB
    assert _live_spawn.ROUTE_A_FLAGS & _live_spawn.DETACHED_PROCESS


def test_route_a_popen_gets_the_flags_and_devnull(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _as_windows(monkeypatch)
    _FakePopen.calls = []
    monkeypatch.setattr(subprocess, "Popen", _FakePopen)
    assert _live_spawn.spawn_holder(tmp_path) == 4242
    call = _FakePopen.calls[0]
    assert call["creationflags"] == 0x01004208
    assert call["stdin"] == call["stdout"] == call["stderr"] == subprocess.DEVNULL
    assert call["close_fds"] is True and call["cwd"] == str(tmp_path)
    assert call["argv"][-2:] == [str(tmp_path), str(Path(_live_spawn.__file__).resolve().parents[1])]


def test_route_a_refused_names_route_b(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _as_windows(monkeypatch)

    def refuse(*_a: Any, **_k: Any) -> None:
        raise PermissionError("no breakaway")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    with pytest.raises(HostError, match="route a refused.*LAZ_LIVE_ROUTE=b"):
        _live_spawn.spawn_holder(tmp_path)


def test_wmi_script_doubles_quotes_in_the_command_line_and_the_folder() -> None:
    argv = ["C:\\It's here\\pythonw.exe", "-X", "utf8", "-I", "-c", "pass", "D:\\sess'ion"]
    text = _live_spawn.wmi_script(argv, "D:\\sess'ion")
    assert "$cmd = '\"C:\\It''s here\\pythonw.exe\" -X utf8 -I -c pass D:\\sess''ion';" in text
    assert "$dir = 'D:\\sess''ion';" in text
    assert "ShowWindow=[uint16]0" in text and "Win32_Process" in text and "exit 3" in text


def test_route_b_runs_powershell_hidden_with_the_encoded_script(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _as_windows(monkeypatch)
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "b")
    fake_dir = tmp_path / "py"
    fake_dir.mkdir()
    (fake_dir / "pythonw.exe").write_bytes(b"")
    monkeypatch.setattr(_live_spawn, "holder_argv", lambda d: [str(fake_dir / "python.exe"), "-X", "utf8", str(d)])
    seen: Dict[str, Any] = {}

    def fake_run(argv: List[str], **kwargs: Any) -> Any:
        seen.update(argv=argv, **kwargs)
        return subprocess.CompletedProcess(argv, 0, b"777", b"")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert _live_spawn.spawn_holder(tmp_path) == 777
    assert seen["argv"][0].lower().endswith("powershell.exe")
    assert seen["argv"][1:4] == ["-NoProfile", "-NonInteractive", "-EncodedCommand"]
    assert seen["creationflags"] == 0x08000000 and seen["timeout"] == _live_spawn.SPAWN_LIMIT_S
    script = base64.b64decode(seen["argv"][4]).decode("utf-16-le")
    assert str(fake_dir / "pythonw.exe") in script and "python.exe" not in script.replace("pythonw.exe", "")


def test_route_b_without_pythonw_is_a_host_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _as_windows(monkeypatch)
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "b")
    monkeypatch.setattr(_live_spawn, "holder_argv", lambda d: [str(tmp_path / "python.exe"), str(d)])
    with pytest.raises(HostError, match="pythonw.exe"):
        _live_spawn.spawn_holder(tmp_path)


def test_route_b_failure_text_comes_from_stderr(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _as_windows(monkeypatch)
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "b")
    (tmp_path / "pythonw.exe").write_bytes(b"")
    monkeypatch.setattr(_live_spawn, "holder_argv", lambda d: [str(tmp_path / "python.exe"), str(d)])
    monkeypatch.setattr(subprocess, "run", lambda argv, **k: subprocess.CompletedProcess(argv, 3, b"", b"ReturnValue=9"))
    with pytest.raises(HostError, match="ReturnValue=9"):
        _live_spawn.spawn_holder(tmp_path)


def test_the_route_name_follows_the_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_live_spawn, "_WIN", True)
    monkeypatch.delenv("LAZ_LIVE_ROUTE", raising=False)
    assert _live_spawn.route_name() == "win-a-breakaway"
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "b")
    assert _live_spawn.route_name() == "win-b-wmi"
    monkeypatch.setattr(_live_spawn, "_WIN", False)
    assert _live_spawn.route_name() == "posix-double-spawn"


def test_another_route_is_exit_2(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "c")
    with pytest.raises(ArgumentError) as info:
        live.start("rc", env)
    assert live.exit_code_of(info.value) == 2
    assert not (live.live_root() / "rc").exists()


def test_exchange_picks_the_family_from_the_address(env: Path, monkeypatch: pytest.MonkeyPatch,  # noqa: F811
                                                    tmp_path: Path) -> None:
    folder = tmp_path / "ses"
    folder.mkdir()
    (folder / "authkey").write_bytes(b"k")
    families: List[str] = []

    def fake_client(address: str, family: str, authkey: bytes) -> Any:
        families.append(family)
        raise OSError("stop here")

    monkeypatch.setattr(live, "Client", fake_client)
    session = live.LiveSession("ses", folder)
    for address in ("\\\\.\\pipe\\libazahar-live-ses-0123456789abcdef", str(folder / "ctl.sock")):
        with pytest.raises(Exception):
            session._exchange({"address": address}, "list", {}, None)
    assert families == ["AF_PIPE", "AF_UNIX"]


def test_free_ram_need_is_two_gb_plus_point_nine_per_copy(monkeypatch: pytest.MonkeyPatch) -> None:
    from libazahar import _live_win
    monkeypatch.setenv("LAZ_LIVE_TESTING", "1")
    monkeypatch.setenv("LAZ_LIVE_FREE_GB", "3.7")
    with pytest.raises(HostError, match="free RAM 3.7 GB, need 3.8 GB"):
        _live_win.check_ram(1)
    monkeypatch.setenv("LAZ_LIVE_FREE_GB", "3.9")
    monkeypatch.setenv("LAZ_LIVE_FREE_COMMIT_GB", "3.5")
    _live_win.check_ram(1)


def test_two_held_sessions_need_four_point_seven_gb(monkeypatch: pytest.MonkeyPatch) -> None:
    from libazahar import _live_win
    monkeypatch.setenv("LAZ_LIVE_TESTING", "1")
    monkeypatch.setenv("LAZ_LIVE_FREE_GB", "4.6")
    with pytest.raises(HostError, match="need 4.7 GB"):
        _live_win.check_ram(2)
    monkeypatch.setenv("LAZ_LIVE_FREE_GB", "4.8")
    monkeypatch.setenv("LAZ_LIVE_FREE_COMMIT_GB", "3.5")
    _live_win.check_ram(2)


def test_low_commit_headroom_is_refused_after_the_ram_check(monkeypatch: pytest.MonkeyPatch) -> None:
    """D8: RAM passes, commit 3.3 GB < 2 GB + 1.4 GB refuses with the commit text; 3.5 GB passes."""
    from libazahar import _live_win
    monkeypatch.setenv("LAZ_LIVE_TESTING", "1")
    monkeypatch.setenv("LAZ_LIVE_FREE_GB", "6.7")
    monkeypatch.setenv("LAZ_LIVE_FREE_COMMIT_GB", "3.3")
    with pytest.raises(HostError, match=r"commit headroom 3\.3 GB, need 3\.4 GB \(free RAM 6\.7 GB\): "
                                        "close programs that use much virtual memory"):
        _live_win.check_ram(0)
    monkeypatch.setenv("LAZ_LIVE_FREE_COMMIT_GB", "3.5")
    _live_win.check_ram(0)


@_ON_WINDOWS
def test_the_real_commit_reading_is_sane() -> None:
    from libazahar import _live_win
    import subprocess
    mine = _live_win.free_commit_gb()
    assert 0 < mine < 1024
    # an independent reading: Win32_OperatingSystem.FreeVirtualMemory (KB); a wrong struct field (total page file,
    # available RAM) is far off it
    done = subprocess.run([str(_live_win.powershell_path()), "-NoProfile", "-Command",
                           "(Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory"],
                          capture_output=True, text=True, timeout=60, check=True)
    other = int(done.stdout.strip()) / float(1 << 20)
    assert abs(mine - other) <= 0.2 * other, f"free_commit_gb {mine:.2f} GB, Windows says {other:.2f} GB"


@_ON_WINDOWS
def test_the_free_ram_seam_needs_the_testing_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    from libazahar import _live_win
    monkeypatch.delenv("LAZ_LIVE_TESTING", raising=False)
    monkeypatch.setenv("LAZ_LIVE_FREE_GB", "0.1")
    assert _live_win.free_gb() != 0.1


# ---- Windows only ----
def _start_through(route: str, name: str, app: Path, monkeypatch: pytest.MonkeyPatch) -> live.LiveSession:
    monkeypatch.setenv("LAZ_LIVE_ROUTE", route)
    return live.start(name, app)


@_ON_WINDOWS
@pytest.mark.parametrize("route,expected", [("a", "win-a-breakaway"), ("b", "win-b-wmi")])
def test_a_fake_holder_starts_through_each_route(env: Path, monkeypatch: pytest.MonkeyPatch, route: str,  # noqa: F811
                                                 expected: str, request: pytest.FixtureRequest) -> None:
    if route == "a":
        request.getfixturevalue("route_a")
    session = _start_through(route, f"r{route}", env, monkeypatch)
    try:
        assert session.ready["route"] == expected
        assert session.do("wait 2").frames == 2
        assert liveproc.alive(session.ready["pid"])
    finally:
        session.stop()


@_ON_WINDOWS
@pytest.mark.usefixtures("route_a")
def test_the_session_folder_is_the_users_alone(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "a")
    session = live.start("acl", env)
    try:
        listing = subprocess.run(["icacls", str(session.folder)], capture_output=True, text=True).stdout
        user = os.environ["USERNAME"].lower()
        names = [line.strip().lower() for line in listing.splitlines() if ":" in line]
        assert any(user in line for line in names), listing
        assert not any("users" in line.split(":")[0].split("\\")[-1] for line in names), listing
        assert "authenticated users" not in listing.lower() and "everyone" not in listing.lower(), listing
    finally:
        session.stop()


@_ON_WINDOWS
def test_one_gb_free_is_exit_13_and_spawns_nothing(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("LAZ_LIVE_FREE_GB", "1")
    with pytest.raises(HostError, match="free RAM 1.0 GB, need 2.9 GB") as info:
        live.start("ram", env)
    assert live.exit_code_of(info.value) == 13
    assert not (live.live_root() / "ram").exists()
    assert live.sessions() == [] or all(row.state not in ("alive", "booting") for row in live.sessions())


def test_the_holder_closes_its_slot_with_closehandle_on_windows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """``_end`` releases the live slot the way ``_slots`` does: CloseHandle on win32, never ``os.close`` on a HANDLE."""
    from libazahar import _live_holder, _slots

    closed: List[Any] = []

    class _Api:
        @staticmethod
        def CloseHandle(handle: int) -> None:  # noqa: N802  (the Windows API name)
            closed.append(("handle", handle))

    def _no_os_close(fd: int) -> None:
        closed.append(("os.close", fd))

    monkeypatch.setattr(_slots, "_WIN", True)
    monkeypatch.setattr(_slots, "_winapi", _Api, raising=False)
    monkeypatch.setattr(os, "close", _no_os_close)
    holder = _live_holder.Holder.__new__(_live_holder.Holder)
    holder.slot = (1, 777, tmp_path / "slot-1.lock")
    holder._release_live_slot()
    assert closed == [("handle", 777)]


def test_m2_the_root_and_the_folder_are_protected_before_files_are_made(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    """m2 (any host, the Windows calls stubbed): the live root is protected once, before ``slots/`` or a claim file
    exists, and the session folder is protected while it is still empty (before ``start.lock``)."""
    import types
    from libazahar import _live_win
    seen: List[Any] = []

    def fake_protect(folder: Path) -> None:
        seen.append((Path(folder), sorted(p.name for p in Path(folder).iterdir()) if Path(folder).is_dir() else None))

    monkeypatch.setattr(_live_win, "protect", fake_protect)
    monkeypatch.setattr(_live_win, "check_ram", lambda held: None)
    monkeypatch.setattr(live, "sys", types.SimpleNamespace(platform="win32", executable=sys.executable))
    for round_ in (1, 2):
        session = live.start(f"m2{round_}", env)
        session.stop()
    root = live.live_root()
    assert seen[0] == (root, []), seen[0]                              # the root first, with nothing in it
    folders = [entry for entry in seen if entry[0] != root]
    assert [f[0].name for f in folders] == ["m21", "m22"] and all(f[1] == [] for f in folders), folders
    assert [entry[0] for entry in seen].count(root) == 1               # the root once (the marker)


def test_m2_a_failed_protect_leaves_no_folder_and_no_lock(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    import types
    from libazahar import _live_win

    def refuse(folder: Path) -> None:
        if Path(folder).name == "m2x":
            raise HostError("cannot protect the session folder: icacls exit 5")

    monkeypatch.setattr(_live_win, "protect", refuse)
    monkeypatch.setattr(_live_win, "check_ram", lambda held: None)
    monkeypatch.setattr(live, "sys", types.SimpleNamespace(platform="win32", executable=sys.executable))
    with pytest.raises(HostError, match="cannot protect"):
        live.start("m2x", env)
    assert not (live.live_root() / "m2x").exists()


@_ON_WINDOWS
@pytest.mark.usefixtures("route_a")
def test_m2_the_root_and_slot_files_are_the_users_alone(env: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "a")
    session = live.start("acl2", env)
    try:
        for target in (live.live_root(), live.live_root() / "slots", live.live_root() / "slots" / "slot-0.lock"):
            listing = subprocess.run(["icacls", str(target)], capture_output=True, text=True).stdout.lower()
            assert os.environ["USERNAME"].lower() in listing, listing
            assert "authenticated users" not in listing and "everyone" not in listing and "builtin\\users" not in listing, listing
    finally:
        session.stop()
