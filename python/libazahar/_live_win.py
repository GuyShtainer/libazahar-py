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

__all__ = ["pythonw_path", "protect", "free_gb", "check_ram", "RAM_BASE_GB", "RAM_PER_COPY_GB"]

CREATE_NO_WINDOW = 0x08000000
RAM_BASE_GB = 2.0
RAM_PER_COPY_GB = 0.6


def pythonw_path(python: str) -> str:
    """The ``pythonw.exe`` that sits beside ``python``; HostError when it is not there."""
    wide = Path(python).with_name("pythonw.exe")
    if not wide.is_file():
        raise HostError(f"route b needs pythonw.exe beside {python}: not found")
    return str(wide)


def protect(folder: Path) -> None:
    """Give ``folder`` to the current user alone (D16): no inheritance, one full-control grant for the user.

    HostError (exit 13) when ``USERNAME`` is missing or ``icacls`` fails; the caller then retires the folder.
    """
    user = os.environ.get("USERNAME")
    if not user:
        raise HostError("cannot protect the session folder: USERNAME is not set")
    domain = os.environ.get("USERDOMAIN")
    who = f"{domain}\\{user}" if domain else user
    try:
        done = subprocess.run(["icacls", str(folder), "/inheritance:r", "/grant:r", f"{who}:(OI)(CI)F"],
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


def free_gb() -> float:
    """Free physical memory in GB (``GlobalMemoryStatusEx``). ``LAZ_LIVE_FREE_GB`` replaces the reading only while
    ``LAZ_LIVE_TESTING=1``."""
    fake = os.environ.get("LAZ_LIVE_FREE_GB")
    if fake and os.environ.get("LAZ_LIVE_TESTING") == "1":
        return float(fake)
    status = _MemoryStatus()
    status.dwLength = ctypes.sizeof(_MemoryStatus)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise HostError("cannot read the free memory (GlobalMemoryStatusEx failed)")
    return status.ullAvailPhys / float(1 << 30)


def check_ram(held_live: int) -> None:
    """HostError unless free RAM is at least 2 GB + 0.6 GB x (``held_live`` + 1), the live slots now held plus this one."""
    need = RAM_BASE_GB + RAM_PER_COPY_GB * (held_live + 1)
    have = free_gb()
    if have < need:
        raise HostError(f"free RAM {have:.1f} GB, need {need:.1f} GB")
