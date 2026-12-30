# SPDX-License-Identifier: GPL-3.0-or-later
"""The two operations test_p57_core_live.py adds to its worker process: azh_past_set and azh_past_read."""
from __future__ import annotations

import ctypes
from typing import Any, Tuple

from libazahar import _abi, _host


# ------------------------------------------------------------------ the two operations, in the worker process

def _op_past_set(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    _host.call(lib, "azh_past_set", *args)


def _op_past_read(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Any:
    what, first, max_rows = args
    words = (_abi.AZH_PAST_STATUS_WORDS, _abi.AZH_PAST_HIT_WORDS, _abi.AZH_PAST_SLICE_WORDS)[what]
    out = (ctypes.c_uint64 * (words * max_rows))()
    rows = ctypes.c_int32(0)
    _host.call(lib, "azh_past_read", what, first, out, max_rows, ctypes.byref(rows))
    if rows.value < 0:
        return None  # the row is no longer kept
    return [tuple(out[words * i:words * (i + 1)]) for i in range(rows.value)]


def register() -> None:
    """Called in the worker before its main loop."""
    from libazahar import _worker
    _worker._OPS.update(past_set=_op_past_set, past_read=_op_past_read)
