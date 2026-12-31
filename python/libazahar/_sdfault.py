"""``emu.sd_fault()``: an SD card that is full, breaks off, is locked or is gone (docs/USING.md 12y).

The core holds the switch. The result codes it answers with are a guess: nobody has measured them on a console.
"""
from __future__ import annotations

import operator
import warnings
from typing import Any, Optional, Tuple

from . import _abi
from .errors import ArgumentError

__all__ = ["KINDS", "arguments"]

KINDS = {"full": _abi.AZH_SD_FULL, "write": _abi.AZH_SD_WRITE, "locked": _abi.AZH_SD_LOCKED, "out": _abi.AZH_SD_OUT}


def _whole(value: Any, name: str, low: int, high: int) -> int:
    try:
        number = None if isinstance(value, bool) else operator.index(value)
    except TypeError:
        number = None
    if number is None or not low <= number <= high:
        raise ArgumentError(f"{name} must be an integer {low} to {high}, got {value!r}")
    return number


def arguments(kind: Optional[str], after: int, code: Optional[int]) -> Tuple[int, int, int, int]:
    """``(kind, after, code, failed)`` of the worker's ``sd_fault``; code 0 is the core's own. ArgumentError for a
    value it cannot take; a warning for a code an app would take as success."""
    if kind is None:
        if after or code is not None:
            raise ArgumentError("sd_fault(None) takes no after= and no code=")
        return _abi.AZH_SD_OK, 0, 0, 0
    if kind not in KINDS:
        raise ArgumentError(f"the SD fault must be one of {', '.join(KINDS)} or None, got {kind!r}")
    left = _whole(after, "after", 0, 2 ** 64 - 1)
    if code is None:
        return KINDS[kind], left, 0, 0
    number = _whole(code, "code", 1, 2 ** 32 - 1)
    if not number >> 31:
        warnings.warn(f"code {number:#x} has no bit 31: the app would take it as success", RuntimeWarning,
                      stacklevel=3)
    return KINDS[kind], left, number, 0
