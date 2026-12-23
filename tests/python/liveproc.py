"""Process helpers the live tests share, the same on macOS and Windows.

On Windows ``os.kill(pid, 0)`` is ``TerminateProcess(pid, 0)``: it kills. So ``alive`` asks ``OpenProcess`` and
``GetExitCodeProcess`` instead, and ``kill`` is ``SIGTERM`` (which is ``TerminateProcess``) there.
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
from typing import Dict, Iterable, List, Optional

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


def creation_times() -> Dict[int, int]:
    """``{pid: creation time (100 ns ticks)}`` of every process this one may open (Windows only; empty elsewhere).
    A process it may not open is left out, so ``descendants`` never lists one it could not end either."""
    if not _WIN:
        return {}
    import ctypes
    from ctypes import wintypes
    from test_windows_windows import process_table
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    found: Dict[int, int] = {}
    for pid in process_table():
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            continue
        try:
            made, gone, kernel, user = (wintypes.FILETIME() for _ in range(4))
            if kernel32.GetProcessTimes(handle, made, gone, kernel, user):
                found[pid] = (made.dwHighDateTime << 32) | made.dwLowDateTime
        finally:
            kernel32.CloseHandle(handle)
    return found


def linux_stat_seconds(stat: str, ticks: int) -> float:
    """User plus system time of a ``/proc/<pid>/stat`` line. The name in brackets may hold spaces and brackets itself."""
    fields = stat.rpartition(")")[2].split()            # fields[0] is the state, field 3 of proc(5)
    return (int(fields[11]) + int(fields[12])) / ticks    # utime and stime, fields 14 and 15


def cpu_seconds(pid: int) -> float:
    """The CPU time process ``pid`` has used, user and kernel (``GetProcessTimes`` on Windows, ``/proc`` on Linux, whose
    ``ps`` shows whole seconds only, ``ps -o time=`` elsewhere)."""
    if sys.platform.startswith("linux"):
        with open(f"/proc/{pid}/stat", encoding="utf-8", errors="replace") as handle:
            return linux_stat_seconds(handle.read(), os.sysconf("SC_CLK_TCK"))
    if not _WIN:
        text = subprocess.run(["ps", "-o", "time=", "-p", str(pid)], capture_output=True, text=True, check=True).stdout.strip()
        total = 0.0
        for part in text.split(":"):                  # [H:]M:SS.cc
            total = total * 60 + float(part)
        return total
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        made, gone, kernel, user = (wintypes.FILETIME() for _ in range(4))
        if not kernel32.GetProcessTimes(handle, made, gone, kernel, user):
            raise ctypes.WinError(ctypes.get_last_error())
        return sum((part.dwHighDateTime << 32) | part.dwLowDateTime for part in (kernel, user)) / 1e7      # 100 ns ticks
    finally:
        kernel32.CloseHandle(handle)


def walk(parents: Dict[int, int], root: int, created: Optional[Dict[int, int]] = None) -> List[int]:
    """Every descendant of ``root`` in ``parents`` (``{pid: parent pid}``), nearest first.

    Windows keeps a process's parent pid after the parent exits, and reuses pids, so a stale entry can name an unrelated
    process as a child. With ``created`` (``{pid: creation time}``) a child counts only when both it and its parent have
    a creation time and the child was made at or after its parent. Without ``created`` (macOS: ``ps`` has no stale
    parents) every row counts."""
    kids: Dict[int, List[int]] = {}
    for child, parent in parents.items():
        if created is not None and not (child in created and parent in created and created[child] >= created[parent]):
            continue
        kids.setdefault(parent, []).append(child)
    out, todo = [], [root]
    while todo:
        for kid in kids.get(todo.pop(0), []):
            if kid not in out and kid != root:
                out.append(kid)
                todo.append(kid)
    return out


def descendants(pid: int) -> List[int]:
    """Every child, grandchild and so on of ``pid``, nearest first (a Windows venv ``python.exe`` is a launcher that
    runs the real interpreter as its child, so a holder there has a deeper tree than on macOS)."""
    parents: Dict[int, int] = {}
    if _WIN:
        from test_windows_windows import process_table
        parents = {child: parent for child, (parent, _) in process_table().items()}
        return walk(parents, pid, creation_times())
    rows = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True).stdout.split("\n")
    for row in rows:
        parts = row.split()
        if len(parts) == 2:
            parents[int(parts[0])] = int(parts[1])
    return walk(parents, pid)


def reap(pids: Iterable[int]) -> List[int]:
    """Kill every process in ``pids`` that still runs, whatever state its session file says, and its descendants.
    The descendants are listed before any kill (a dead parent hides them) and ended deepest first: on Windows a venv
    launcher's death takes its child with it, so a parent-first order would find the children already gone and not count
    them as signalled. Returns the pids it signalled. A pid that refuses the kill and still runs raises RuntimeError
    naming it and the error (nothing is skipped silently); one that ended by itself in between is not an error."""
    todo: List[int] = []
    for pid in pids:
        if pid and alive(pid):
            todo.extend(reversed(descendants(pid)))
            todo.append(pid)
    signalled: List[int] = []
    refused: List[str] = []
    for pid in dict.fromkeys(todo):
        try:
            kill(pid)
            signalled.append(pid)
        except OSError as exc:
            if alive(pid):
                refused.append(f"{pid} ({exc!r})")      # it ended between the check and the kill: not this branch
    if refused:
        raise RuntimeError("could not end process(es) that still run: " + ", ".join(refused))
    return signalled
