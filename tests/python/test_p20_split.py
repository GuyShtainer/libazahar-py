"""Rows U1 to U4 of phase 20: the batch splitter (python/libazahar/_split.py) without a boot."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar import _split, _worker
from libazahar.errors import HostCallError, HostError
from libazahar.results import MemoryFault, RunResult, Shot, StopInfo, WatchRow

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


# ---- U1: the arithmetic of section 2's table ----
def part(first, frames, **over):
    """A part's RunResult: its first absolute frame and whole frames run."""
    fields = dict(frames=frames, stopped_by="frames", first_frame=first, last_frame=first + frames - 1,
                  frame_total=first + frames - 1, vblanks=frames, wall_s=0.5)
    fields.update(over)
    return RunResult(**fields)


def rows(*frames):
    return tuple(WatchRow(frame, 0, (b"",)) for frame in frames)


def shot(frame, total):
    return Shot(frame, Path(f"{total}_top"), Path(f"{total}_bottom"), total)


def test_u1_merged_fields():
    fault = MemoryFault(addr=4, pc=8, kind="load", size=4, frame=112, count=1)
    stop = StopInfo("watchpoint", 1, 2, 4, 8, True, 1)
    # watch every 4: parts of 3, 5 (starts off a multiple) and 2 whole frames from absolute frame 101; a save ran two
    # extra frames before the last one; it ends on a debug stop with a frame open
    parts = [part(101, 3, shots={2: shot(2, 102)}, watch=rows(103), fault=fault),
             part(104, 1, watch=rows(104)),
             part(105, 4, watch=rows(108)),
             part(111, 2, shots={1: shot(1, 111)}, watch=rows(112), stopped_by="watchpoint", stop=stop, frame_open=1,
                  message="m")]
    merged = _split.merge(parts, watch_every=4)
    assert (merged.frames, merged.vblanks, merged.wall_s) == (10, 10, 2.0)
    assert (merged.first_frame, merged.last_frame, merged.frame_total) == (101, 112, 112)
    assert (merged.stopped_by, merged.stop, merged.frame_open, merged.message, merged.fault) \
        == ("watchpoint", stop, 1, "m", None)
    assert merged.shots == {2: shot(2, 102), 9: shot(9, 111)}       # keys and Shot.frame count from the run's start
    # run frames 4 and 8 are multiples (absolute 104, 108), 10 is the last whole frame; the row at cut 3 is dropped
    assert [row.frame for row in merged.watch] == [104, 108, 112]


def test_u1_a_stop_in_the_first_frame_after_a_cut_keeps_the_cuts_row():
    parts = [part(1, 3, watch=rows(3)), part(4, 0, stopped_by="breakpoint", frame_open=1)]
    assert [row.frame for row in _split.merge(parts, watch_every=4).watch] == [3]


def test_u1_a_dead_worker_and_one_part():
    parts = [part(1, 5, vblanks=50), part(6, 2, vblanks=70, stopped_by="guest_exited")]
    assert _split.merge(parts, died=True).vblanks == 70
    assert _split.merge(parts).vblanks == 120
    assert _split.merge(parts[:1]) == parts[0]


def test_u1_the_lengths_and_the_slices():
    never = _split.NEVER
    assert _split.next_length(0, 100, 500, never, 0, 0) == 100
    assert _split.next_length(0, 100, 500, 511, 30, 7) == 11        # the cutter's frame
    assert _split.next_length(11, 100, 511, 540, 30, 7) == 3        # off a watch multiple: up to 14
    assert _split.next_length(14, 100, 514, 540, 30, 7) == 16       # on one: the stop text's multiple 30
    assert _split.next_length(98, 100, 598, 599, 30, 0) == 1
    with pytest.raises(ValueError):
        _split.next_length(0, 9, 500, 500, 0, 0)
    assert _split.slice_shots([1, 4, 5, 8], 4, 4) == [1, 4]
    assert _split.slice_inputs([(9, "c"), (4, "a"), (5, "b"), (5, "d")], 4, 4) == [(1, "b"), (1, "d")]
    assert _split.slice_events([(4, "x"), (6, "y", 2)], 4, 4) == ((2, "y", 2),)


# ---- U2: the stop text ----
def test_u2_the_stop_text_rules(tmp_path):
    log = tmp_path / "log.txt"
    search = _split._StopText(log, b"ready f=80", False)
    assert search.hit() is False                                  # no file
    log.write_bytes(b"boot\nready ")
    assert search.hit() is False
    with log.open("ab") as file:
        file.write(b"f=80\n")
    assert search.hit() is True                                   # cut over two checks
    log.write_bytes(b"ready f=80")                                # shorter: read again from the start
    assert search.hit() is True
    fresh = _split._StopText(log, b"ready f=80", True)
    assert fresh.hit() is False                                   # only what is written from now on
    folder = tmp_path / "folder"
    folder.mkdir()
    with pytest.raises(HostError, match="cannot read the SD file"):
        _split._StopText(folder, b"x", False).hit()
