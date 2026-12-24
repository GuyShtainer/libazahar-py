"""Rows U1 to U4 of phase 20: the batch splitter (python/libazahar/_split.py) without a boot."""
from __future__ import annotations

import pytest

from libazahar import _worker
from libazahar.errors import HostCallError

from test_audio import FakeLib


# ---- U3: the worker ops make the right host calls ----
class OpsLib(FakeLib):
    """FakeLib with an audio_info that can fail, and azh_events."""

    def __init__(self, info_rc=0, events_rc=0):
        super().__init__()
        self.info_rc, self.events_rc = info_rc, events_rc

    def azh_audio_info(self, frames, rate):
        super().azh_audio_info(frames, rate)
        return self.info_rc

    def azh_events(self, events, count):
        self.calls.append(("events", count))
        return self.events_rc


def test_u3_the_split_run_ops_make_the_host_calls():
    lib = OpsLib()
    _worker._OPS["audio_start"](lib, ("a.raw",))
    assert _worker._OPS["audio_count"](lib, ()) == (1234, 32728)
    assert _worker._OPS["audio_stop"](lib, ()) == (1234, 32728)
    assert lib.calls == [("capture", b"a.raw"), ("info",), ("info",), ("capture", None)]
    lib = OpsLib()
    _worker._OPS["events_check"](lib, (((1, 0, 0, 0, 0, None),),))
    assert lib.calls == [("events", 1), ("events", 0)]


def test_u3_audio_stop_disarms_also_after_a_failure():
    lib = OpsLib(info_rc=-7)
    with pytest.raises(HostCallError):
        _worker._OPS["audio_stop"](lib, ())
    assert lib.calls == [("info",), ("capture", None)]
