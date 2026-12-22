"""Windows-only helpers of the live session (docs/plans/phase-10.md D3, D5, D16). Imported lazily, on win32 only.

``pythonw_path`` is the console-less interpreter of route b, ``protect`` takes a session folder away from every other
account, ``check_ram`` refuses a start when the machine is short of memory.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from pathlib import Path

from .errors import HostError

__all__ = ["powershell_path", "pythonw_path", "protect", "free_gb", "free_commit_gb", "check_ram", "RAM_BASE_GB",
           "RAM_PER_COPY_GB", "COMMIT_PER_SESSION_GB"]

CREATE_NO_WINDOW = 0x08000000
RAM_BASE_GB = 2.0
RAM_PER_COPY_GB = 0.6
# Measured 2026-12-22 on the PC with the test app: holder + worker commit 1.32 GB while running. A save state adds about
# 1.1 GB for a moment; RAM_BASE_GB covers that.
COMMIT_PER_SESSION_GB = 1.4


def powershell_path() -> str:
    """Windows PowerShell by its full path: a clean ``PATH`` (the tests' ``env -i``) has no System32 on it."""
    return str(_system32() / "WindowsPowerShell" / "v1.0" / "powershell.exe")


def pythonw_path(python: str) -> str:
    """The ``pythonw.exe`` that sits beside ``python``; HostError when it is not there."""
    wide = Path(python).with_name("pythonw.exe")
    if not wide.is_file():
        raise HostError(f"route b needs pythonw.exe beside {python}: not found")
    return str(wide)


def _system32() -> Path:
    return Path(os.environ.get("SYSTEMROOT") or "C:\\Windows") / "System32"


def _user_sid() -> str:
    """The SID of the current user from ``whoami /user`` (System32's, never an MSYS ``whoami`` that comes first on a
    PATH). A SID needs no account-name lookup: ``USERDOMAIN\\USERNAME`` does not resolve on a machine whose domain
    variable names a workgroup."""
    exe = _system32() / "whoami.exe"
    try:
        done = subprocess.run([str(exe), "/user", "/fo", "csv", "/nh"], capture_output=True, text=True,
                              creationflags=CREATE_NO_WINDOW, check=False, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HostError(f"cannot protect the session folder: whoami: {exc}") from exc
    found = [part.strip('"') for part in done.stdout.strip().split(",")]
    if done.returncode != 0 or len(found) != 2 or not found[1].startswith("S-1-"):
        raise HostError(f"cannot protect the session folder: whoami gave {done.stdout.strip()[:80]!r}")
    return found[1]


def protect(folder: Path) -> None:
    """Give ``folder`` to the current user alone (D16): no inheritance, one full-control grant for the user's SID.

    HostError (exit 13) when ``USERNAME`` is missing, the SID cannot be read or ``icacls`` fails; the caller then
    retires the folder.
    """
    if not os.environ.get("USERNAME"):
        raise HostError("cannot protect the session folder: USERNAME is not set")
    sid = _user_sid()
    try:
        done = subprocess.run([str(_system32() / "icacls.exe"), str(folder), "/inheritance:r", "/grant:r", f"*{sid}:(OI)(CI)F"],
                              capture_output=True, text=True, creationflags=CREATE_NO_WINDOW, check=False, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HostError(f"cannot protect the session folder: icacls: {exc}") from exc
    if done.returncode != 0:
        raise HostError(f"cannot protect the session folder: icacls exit {done.returncode}: "
                        f"{(done.stdout + done.stderr).strip()[-300:]}")


class _MemoryStatus(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def _memory_status() -> _MemoryStatus:
    status = _MemoryStatus()
    status.dwLength = ctypes.sizeof(_MemoryStatus)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise HostError("cannot read the free memory (GlobalMemoryStatusEx failed)")
    return status


def free_gb() -> float:
    """Free physical memory in GB (``GlobalMemoryStatusEx``). ``LAZ_LIVE_FREE_GB`` replaces the reading only while
    ``LAZ_LIVE_TESTING=1``."""
    fake = os.environ.get("LAZ_LIVE_FREE_GB")
    if fake and os.environ.get("LAZ_LIVE_TESTING") == "1":
        return float(fake)
    return _memory_status().ullAvailPhys / float(1 << 30)


def free_commit_gb() -> float:
    """Free commit headroom in GB (``ullAvailPageFile`` of ``GlobalMemoryStatusEx``). ``LAZ_LIVE_FREE_COMMIT_GB``
    replaces the reading only while ``LAZ_LIVE_TESTING=1``."""
    fake = os.environ.get("LAZ_LIVE_FREE_COMMIT_GB")
    if fake and os.environ.get("LAZ_LIVE_TESTING") == "1":
        return float(fake)
    return _memory_status().ullAvailPageFile / float(1 << 30)


def check_ram(held_live: int) -> None:
    """HostError unless free RAM is at least 2 GB + 0.6 GB x (``held_live`` + 1), the live slots now held plus this one,
    and the free commit headroom is at least 2 GB + one session's commit (checked after RAM)."""
    need = RAM_BASE_GB + RAM_PER_COPY_GB * (held_live + 1)
    have = free_gb()
    if have < need:
        raise HostError(f"free RAM {have:.1f} GB, need {need:.1f} GB")
    need_commit = RAM_BASE_GB + COMMIT_PER_SESSION_GB
    commit = free_commit_gb()
    if commit < need_commit:
        raise HostError(f"commit headroom {commit:.1f} GB, need {need_commit:.1f} GB (free RAM {have:.1f} GB): "
                        "close programs that use much virtual memory")
