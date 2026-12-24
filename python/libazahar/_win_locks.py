"""Windows: which processes hold a file open, asked of the Restart Manager (``rstrtmgr.dll``).

A slot's lock file is opened with share mode 0 and holds nothing, so nobody can read a pid out of it.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from pathlib import Path
from typing import Any, List

__all__ = ["holders"]

ERROR_MORE_DATA = 234
SESSION_KEY_CHARS = 33          # CCH_RM_SESSION_KEY + 1
GROW_TRIES = 4                  # the list can grow between the call that sizes it and the call that fills it


class _UniqueProcess(ctypes.Structure):
    _fields_ = [("pid", wintypes.DWORD), ("started", wintypes.FILETIME)]


class _ProcessInfo(ctypes.Structure):
    """``RM_PROCESS_INFO``."""

    _fields_ = [("process", _UniqueProcess), ("app_name", wintypes.WCHAR * 256), ("service", wintypes.WCHAR * 64),
                ("app_type", ctypes.c_int), ("status", wintypes.ULONG), ("session", wintypes.DWORD),
                ("restartable", wintypes.BOOL)]


def _load() -> Any:
    """``rstrtmgr.dll`` with its argument types; OSError where it is missing."""
    dll = ctypes.WinDLL("rstrtmgr")
    dword_p = ctypes.POINTER(wintypes.DWORD)
    for name, argtypes in (
            ("RmStartSession", [dword_p, wintypes.DWORD, wintypes.LPWSTR]),
            ("RmRegisterResources", [wintypes.DWORD, wintypes.UINT, ctypes.POINTER(wintypes.LPCWSTR), wintypes.UINT,
                                     ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p]),
            ("RmGetList", [wintypes.DWORD, ctypes.POINTER(wintypes.UINT), ctypes.POINTER(wintypes.UINT),
                           ctypes.POINTER(_ProcessInfo), dword_p]),
            ("RmEndSession", [wintypes.DWORD])):
        function = getattr(dll, name)
        function.argtypes, function.restype = argtypes, wintypes.DWORD
    return dll


def _check(code: int, call: str) -> None:
    if code != 0:
        raise OSError(f"{call} failed with Windows error {code}")


def holders(path: Path) -> List[int]:
    """The pids that have ``path`` open (empty when none is known). OSError when the Restart Manager cannot be asked."""
    dll = _load()
    session = wintypes.DWORD()
    key = ctypes.create_unicode_buffer(SESSION_KEY_CHARS)
    _check(dll.RmStartSession(ctypes.byref(session), 0, key), "RmStartSession")
    try:
        files = (wintypes.LPCWSTR * 1)(str(path))
        _check(dll.RmRegisterResources(session, 1, files, 0, None, 0, None), "RmRegisterResources")
        needed, count, reasons = wintypes.UINT(), wintypes.UINT(), wintypes.DWORD()
        rows = None
        for _ in range(GROW_TRIES):
            code = dll.RmGetList(session, ctypes.byref(needed), ctypes.byref(count), rows, ctypes.byref(reasons))
            if code != ERROR_MORE_DATA:
                _check(code, "RmGetList")
                return [rows[index].process.pid for index in range(count.value)] if rows is not None else []
            rows = (_ProcessInfo * needed.value)()
            count = wintypes.UINT(needed.value)
        raise OSError("RmGetList: the list of holders kept growing")
    finally:
        dll.RmEndSession(session)
