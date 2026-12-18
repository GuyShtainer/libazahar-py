"""A live session on Windows is invisible and safe (laz-1003 step 9): no window, no console, same session, hard links.

Slow, Windows only, on the real core (lazpy.3), like ``test_windows_windows.py``. Needs LAZ_HOST and LAZ_CORE.

Run: LAZ_REQUIRE_EMULATOR=1 python -m pytest -q -rs tests/python/test_live_windows.py
"""
from __future__ import annotations

import base64
import os
import sys
import time
from pathlib import Path

import pytest

pytestmark = [pytest.mark.slow,
              pytest.mark.skipif(sys.platform != "win32", reason="Windows only: windows, consoles and hard links")]

from test_live_session_live import REPO, cli  # noqa: E402,F401  (fixture: cli on a private live root)
from test_windows_windows import HiddenWindow, WindowWatch, family_of, process_table  # noqa: E402

BIG_BYTES = 20 * 1024 * 1024


def _b64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


def _app() -> Path:
    app = REPO / "build" / "testapp.3dsx"
    if not app.is_file():
        pytest.skip(f"missing {app}")
    return app


def _session_id(pid: int) -> int:
    import ctypes
    out = ctypes.c_ulong(0)
    assert ctypes.WinDLL("kernel32").ProcessIdToSessionId(pid, ctypes.byref(out)), f"no session for {pid}"
    return out.value


@pytest.mark.usefixtures("route_a")
def test_a_route_a_holder_shows_no_window_and_no_console(cli, seed, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "a")
    code, ready, _ = cli("live", "start", "win1", _app(), "--sd-seed", seed(marker=1), "--log", "testapp/log.txt")
    assert code == 0 and ready["route"] == "win-a-breakaway", ready
    holder, worker = ready["pid"], ready["worker_pid"]
    with HiddenWindow() as control, WindowWatch(control.hwnd, holder) as watch:
        code, done, _ = cli("live", "do", "win1", "--b64", _b64("wait 120"))
        assert code == 0, done
    watch.check("a do on a route-a holder")                       # the positive control was in every list
    family = family_of(holder)
    assert worker in family, "the worker is not a descendant of the holder"
    table = process_table()
    ours = _session_id(os.getpid())
    assert _session_id(holder) == ours and _session_id(worker) == ours
    # The holder itself has no console, so no conhost.exe is its child. The worker is started with CREATE_NO_WINDOW,
    # which makes Windows give it a hidden conhost.exe: that one is allowed (the window watch above found no window).
    assert not [pid for pid, (parent, exe) in table.items() if parent == holder and exe.lower() == "conhost.exe"], \
        "a conhost.exe is a child of the holder"
    assert cli("live", "stop", "win1")[0] == 0


def test_a_big_seed_file_is_a_hard_link_and_a_change_ends_the_session(cli, tmp_path: Path) -> None:  # noqa: F811
    source = tmp_path / "big.bin"
    source.write_bytes(os.urandom(1024) * (BIG_BYTES // 1024))
    code, ready, _ = cli("live", "start", "win2", _app(), "--sd-link", f"{source}=roms/big.bin")
    assert code == 0, ready
    assert "roms/big.bin" in ready["sd"]["linked"], ready["sd"]
    assert source.stat().st_nlink >= 2, "the source file is not hard-linked"
    code, first, _ = cli("live", "do", "win2", "--b64", _b64("wait 5"))
    assert code == 0, first
    time.sleep(0.05)
    with open(source, "r+b") as handle:                           # the source changes mid-session
        handle.write(b"x")
    code, second, _ = cli("live", "do", "win2", "--b64", _b64("wait 5"))
    assert code == 13 and second["end"]["reason"] == "sd-link-modified", second
    cli("live", "stop", "win2")


@pytest.mark.usefixtures("route_a")
def test_a_holder_with_a_console_ends_with_reason_console(cli, seed, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    """Positive control for the console guard: route A built with CREATE_NEW_CONSOLE must end ``console``."""
    monkeypatch.setenv("LAZ_LIVE_ROUTE", "a")
    snippet = ("import sys;from libazahar import _live_spawn as s;s.ROUTE_A_FLAGS=(s.ROUTE_A_FLAGS&~0x8)|0x10;"
               "from libazahar._cli import main;sys.exit(main(sys.argv[1:]))")     # DETACHED_PROCESS out, NEW_CONSOLE in
    import subprocess
    from test_live_session import PKG
    done = subprocess.run([sys.executable, "-I", "-c", f"import sys;sys.path.insert(0,{str(PKG)!r});" + snippet,
                           "live", "start", "win3", str(_app()), "--sd-seed", str(seed(marker=1))],
                          capture_output=True, text=True, timeout=300, env=dict(os.environ))
    assert done.returncode == 13 and "console" in done.stdout, (done.returncode, done.stdout[-800:], done.stderr[-800:])
