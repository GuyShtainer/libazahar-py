"""Starting the live-session holder detached (docs/plans/phase-10.md D3).

POSIX: a double spawn. A short intermediate ``python -I -c`` starts the holder with ``start_new_session=True`` and
all three standard streams on DEVNULL, prints the holder's pid and exits; the caller reaps it. The holder is then a
child of launchd, in its own session, so a process-group kill or a tree kill from the caller never reaches it, and it
is never a zombie child of the caller.

Windows has two routes (D3, tested in the preflight). Route a (``win-a-breakaway``): ``Popen`` of the base ``python.exe``
with ``CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | BELOW_NORMAL_PRIORITY_CLASS``, so the
holder leaves the job an ssh login puts its children in and has no console. Route b (``win-b-wmi``): ``pythonw.exe`` made
by WMI ``Win32_Process.Create`` from a short PowerShell script, so the holder is a child of the WMI service. Route b is
chosen with ``LAZ_LIVE_ROUTE=b``; there is no fallback on an error (the person picks the route).
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import List

from ._client import worker_python
from .errors import ArgumentError, HostError

__all__ = ["HOLDER_SNIPPET", "ROUTE_A_FLAGS", "holder_argv", "holder_env", "route_name", "spawn_holder", "wmi_script"]

_WIN = sys.platform == "win32"
SPAWN_LIMIT_S = 30.0
CREATE_BREAKAWAY_FROM_JOB = 0x01000000
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
CREATE_NO_WINDOW = 0x08000000
ROUTE_A_FLAGS = (CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | BELOW_NORMAL_PRIORITY_CLASS)
ROUTES = {"posix": "posix-double-spawn", "a": "win-a-breakaway", "b": "win-b-wmi"}
HOLDER_SNIPPET = ("import sys;sys.path.insert(0,sys.argv[2]);from libazahar._live_holder import main;"
                  "sys.exit(main(sys.argv[1]))")           # no quote characters: it survives a WMI command line
_INTERMEDIATE = ("import json,subprocess,sys;"
                 "p=subprocess.Popen(json.loads(sys.argv[1]),start_new_session=True,stdin=subprocess.DEVNULL,"
                 "stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True,cwd=sys.argv[2]);"
                 "print(p.pid)")


def holder_snippet() -> str:
    """The holder's ``-c`` code. ``LAZ_LIVE_HOLDER_SNIPPET`` replaces it only while ``LAZ_LIVE_TESTING=1`` (the tests
    run a holder with a fake emulator that way)."""
    if os.environ.get("LAZ_LIVE_TESTING") == "1" and os.environ.get("LAZ_LIVE_HOLDER_SNIPPET"):
        return os.environ["LAZ_LIVE_HOLDER_SNIPPET"]
    return HOLDER_SNIPPET


def holder_argv(session_dir: Path) -> List[str]:
    """The holder's argv, mirroring ``_client.worker_argv``: ``python -I -c SNIPPET SESSION_DIR PKG_PARENT``."""
    head = [worker_python(), "-X", "utf8"] if _WIN else [sys.executable]
    pkg_parent = Path(__file__).resolve().parents[1]
    return [*head, "-I", "-c", holder_snippet(), str(session_dir), str(pkg_parent)]


def route_name() -> str:
    """The route this start uses: ``posix-double-spawn`` off Windows; on Windows ``win-a-breakaway``, or ``win-b-wmi``
    when ``LAZ_LIVE_ROUTE=b``. Any value of ``LAZ_LIVE_ROUTE`` but unset, empty, ``a`` or ``b`` is an ArgumentError."""
    want = os.environ.get("LAZ_LIVE_ROUTE", "")
    if want not in ("", "a", "b"):
        raise ArgumentError(f"LAZ_LIVE_ROUTE={want!r} must be a or b")
    if not _WIN:
        return ROUTES["posix"]
    return ROUTES["b" if want == "b" else "a"]


def _ps_quote(text: str) -> str:
    """``text`` as one PowerShell single-quoted literal: every quote character (the curly ones too) doubled."""
    return "'" + "".join(ch * 2 if ch in "'\u2018\u2019\u201a\u201b" else ch for ch in text) + "'"


def wmi_script(argv: List[str], cwd: str) -> str:
    """The PowerShell text of route b: ``Win32_Process.Create`` with a hidden window, ``argv`` as one command line and
    ``cwd`` as the current directory. It writes the new pid alone to stdout and exits 3 when ``ReturnValue`` is not 0."""
    command = subprocess.list2cmdline(argv)
    return (f"$cmd = {_ps_quote(command)}; $dir = {_ps_quote(cwd)}; "
            "$si = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ShowWindow=[uint16]0}; "
            "$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments "
            "@{CommandLine=$cmd; CurrentDirectory=$dir; ProcessStartupInformation=$si}; "
            "if ($r.ReturnValue -ne 0) { [Console]::Error.WriteLine('ReturnValue=' + $r.ReturnValue); exit 3 }; "
            "[Console]::Out.Write([string]$r.ProcessId)")


def _spawn_route_a(session_dir: Path) -> int:
    try:
        proc = subprocess.Popen(holder_argv(session_dir), creationflags=ROUTE_A_FLAGS, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                                cwd=str(session_dir), env=holder_env())
    except OSError as exc:
        raise HostError(f"route a refused ({exc}): set LAZ_LIVE_ROUTE=b") from exc
    return proc.pid


def _spawn_route_b(session_dir: Path) -> int:
    from ._live_win import powershell_path, pythonw_path
    argv = holder_argv(session_dir)
    argv[0] = pythonw_path(argv[0])
    script = wmi_script(argv, str(session_dir))
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    try:
        done = subprocess.run([powershell_path(), "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                              creationflags=CREATE_NO_WINDOW, capture_output=True, check=False, timeout=SPAWN_LIMIT_S,
                              stdin=subprocess.DEVNULL)
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise HostError(f"cannot start the live holder (route b): {exc}") from exc
    text = done.stdout.decode("utf-8", "replace").strip()
    if done.returncode != 0 or not text.isdigit():
        raise HostError(f"cannot start the live holder (route b, exit {done.returncode}): "
                        f"{done.stderr.decode('utf-8', 'replace').strip() or text}")
    return int(text)


def holder_env() -> dict:
    """The holder's environment (m8): the caller's allowlisted part only, not its whole environment."""
    from .live import allowed_env
    return allowed_env(dict(os.environ))


def spawn_holder(session_dir: Path) -> int:
    """Start the holder for ``session_dir`` outside this process's tree; returns its pid.

    Raises HostError when the spawn fails or prints no pid.
    """
    if _WIN:
        return _spawn_route_b(session_dir) if route_name() == ROUTES["b"] else _spawn_route_a(session_dir)
    argv = holder_argv(session_dir)
    try:
        done = subprocess.run([sys.executable, "-I", "-c", _INTERMEDIATE, json.dumps(argv), str(session_dir)],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              check=False, timeout=SPAWN_LIMIT_S, env=holder_env())
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise HostError(f"cannot start the live holder: {exc}") from exc
    text = done.stdout.decode("utf-8", "replace").strip()
    if done.returncode != 0 or not text.isdigit():
        raise HostError(f"cannot start the live holder (exit {done.returncode}): "
                        f"{done.stderr.decode('utf-8', 'replace').strip() or text}")
    return int(text)
