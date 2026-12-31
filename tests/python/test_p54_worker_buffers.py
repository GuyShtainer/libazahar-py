"""The worker frees each request's buffer as soon as the call returns. ``ctypes.cast(buf, ...)`` tied the buffer into a
reference cycle, so every ``memory.read`` stayed in the worker until Python's collector ran, which big buffers do not
trigger: 100 reads of 16 MB held 1.6 GB. No core: the host library is a stand-in that accepts every call."""
from __future__ import annotations

import ctypes
import gc

import pytest

from libazahar import _abi, _worker


class _Host:
    """Every ``azh_`` function succeeds and leaves its buffers as they are."""

    def __getattr__(self, name):
        return lambda *args: 0


_INPUT = bytes(_worker._REC_BYTES)
_BATCH = bytes(_abi.Batch())
_PICTURE = (0, 0, 0, 2, 2, b"\x7f" * 12)

CALLS = {
    "read": (_worker._op_read, (0x100000, 4096)),
    "write": (_worker._op_write, (0x100000, b"\x01" * 4096)),
    "threads": (_worker._op_threads, ()),
    "fingerprint": (_worker._op_fingerprint, (((0x100000, 4096),),)),
    "probe": (_worker._op_probe, (0x100000, 4096)),
    "run": (_worker._op_run, (_INPUT, _BATCH)),
    "run with a picture": (_worker._op_run, (_INPUT, _BATCH, None, (_PICTURE,))),
    "camera": (_worker._op_camera, (0, b"\x7f" * 12, 2, 2)),
    "nfc place": (_worker._op_nfc_place, (b"\x01" * _worker.TAG_SIZE,)),
    "nfc read": (_worker._op_nfc_read, ()),
}


def _live_buffers():
    """The ctypes arrays that exist now. (Their types are cyclic in ctypes itself, small, and not counted.)"""
    return sum(isinstance(thing, ctypes.Array) for thing in gc.get_objects())


@pytest.mark.parametrize("name", CALLS)
def test_a_request_keeps_no_buffer(name):
    operation, args = CALLS[name]
    host = _Host()
    operation(host, args)        # the first call may fill caches
    was_on = gc.isenabled()
    gc.disable()
    try:
        gc.collect()
        before = _live_buffers()
        operation(host, args)
        assert _live_buffers() == before, f"{name}: the buffer waits for the collector"
    finally:
        if was_on:
            gc.enable()
