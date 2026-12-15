"""Process helpers the live tests share, the same on macOS and Windows.

On Windows ``os.kill(pid, 0)`` is ``TerminateProcess(pid, 0)``: it kills. So ``alive`` asks ``OpenProcess`` and
``GetExitCodeProcess`` instead, and ``kill`` is ``SIGTERM`` (which is ``TerminateProcess``) there.
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
from typing import Dict, List

_WIN = sys.platform == "win32"
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
STILL_ACTIVE = 259


def alive(pid: int) -> bool:
    """True while process ``pid`` runs (a zombie child on POSIX counts as running; the tests reap their own)."""
    if not _WIN:
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        return True
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False                                  # no such process (or none we may look at)
    try:
        code = wintypes.DWORD(0)
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return False
        return code.value == STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def kill(pid: int) -> None:
    """End process ``pid`` at once (``SIGTERM`` on Windows, which is ``TerminateProcess``; ``SIGKILL`` elsewhere)."""
    os.kill(pid, signal.SIGTERM if _WIN else signal.SIGKILL)


def descendants(pid: int) -> List[int]:
    """Every child, grandchild and so on of ``pid``."""
    kids: Dict[int, List[int]] = {}
    if _WIN:
        from test_windows_windows import process_table
        for child, (parent, _) in process_table().items():
            kids.setdefault(parent, []).append(child)
    else:
        rows = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True).stdout.split("\n")
        for row in rows:
            parts = row.split()
            if len(parts) == 2:
                kids.setdefault(int(parts[1]), []).append(int(parts[0]))
    out, todo = [], [pid]
    while todo:
        for kid in kids.get(todo.pop(), []):
            out.append(kid)
            todo.append(kid)
    return out
