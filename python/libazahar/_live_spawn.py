"""Starting the live-session holder detached (docs/plans/phase-10.md D3).

POSIX: a double spawn. A short intermediate ``python -I -c`` starts the holder with ``start_new_session=True`` and
all three standard streams on DEVNULL, prints the holder's pid and exits; the caller reaps it. The holder is then a
child of launchd, in its own session, so a process-group kill or a tree kill from the caller never reaches it, and it
is never a zombie child of the caller. Windows is L2's.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import List

from ._client import worker_python
from .errors import HostError

__all__ = ["HOLDER_SNIPPET", "holder_argv", "spawn_holder"]

_WIN = sys.platform == "win32"
SPAWN_LIMIT_S = 30.0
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


def spawn_holder(session_dir: Path) -> int:
    """Start the holder for ``session_dir`` outside this process's tree; returns its pid.

    Raises HostError when the intermediate fails or prints no pid.
    """
    if _WIN:
        raise NotImplementedError("L2")
    argv = holder_argv(session_dir)
    try:
        done = subprocess.run([sys.executable, "-I", "-c", _INTERMEDIATE, json.dumps(argv), str(session_dir)],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              check=False, timeout=SPAWN_LIMIT_S)
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise HostError(f"cannot start the live holder: {exc}") from exc
    text = done.stdout.decode("utf-8", "replace").strip()
    if done.returncode != 0 or not text.isdigit():
        raise HostError(f"cannot start the live holder (exit {done.returncode}): "
                        f"{done.stderr.decode('utf-8', 'replace').strip() or text}")
    return int(text)
