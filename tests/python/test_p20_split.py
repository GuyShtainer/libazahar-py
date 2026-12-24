"""Rows U1 to U4 of phase 20: the batch splitter (python/libazahar/_split.py) without a boot."""
from __future__ import annotations

import json
import sys
import time
from array import array
from pathlib import Path

import pytest

from libazahar import _abi, _split, _worker
from libazahar.emulator import Emulator
from libazahar.errors import GuestError, HostCallError, HostError, StateError
from libazahar.inputs import Buttons, Held
from libazahar.wireless import Wireless
from libazahar.results import MemoryFault, RunResult, Shot, StopInfo, WatchRow

from test_audio import FakeLib
from test_client import make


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
    assert _split.slice_inputs([(4, "a"), (5, "b"), (5, "d"), (9, "c")], 4, 4) == [(1, "b"), (1, "d")]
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


# ---- U4: the loop's odd cases, on the fake worker ----
class Spy(_split.Cutter):
    """Notes every call; ``every`` sets its cuts, ``do`` maps a method name to what it also does there."""

    def __init__(self, every=0, order=50, **do):
        self.every, self.order, self.do, self.calls = every, order, do, []

    def next_cut(self, frame):
        return (frame // self.every + 1) * self.every if self.every else _split.NEVER

    def note(self, name, *args):
        self.calls.append((name, *args))
        if name in self.do:
            self.do[name](*args)

    def run_started(self, *args):
        self.note("run_started", *args)

    def before_part(self, *args):
        self.note("before_part", *args)

    def part_done(self, *args):
        self.note("part_done", *args)

    def at_cut(self, *args):
        self.note("at_cut", *args)

    def changed(self, *args):
        self.note("changed", *args)

    def run_ended(self, *args):
        self.note("run_ended", *args)

    def emulator_closing(self):
        self.note("emulator_closing")

    def seen(self, name):
        return [call[1:] for call in self.calls if call[0] == name]


@pytest.fixture
def fake(tmp_path):
    """An Emulator on the fake worker (mode p20), and ``script`` to set the replies of the next batches."""
    client = make(tmp_path, "p20")
    client.spawn(10.0)
    emu = object.__new__(Emulator)
    emu.timeout, emu.boot_timeout, emu._finalizer = 30.0, 300.0, None
    emu._workdir, emu._shots_dir, emu._sd = tmp_path, tmp_path / "shots", tmp_path / "sd"
    emu._held, emu._client = Held(), client
    emu.script = lambda *steps: (tmp_path / "host.map.script").write_text(json.dumps(steps))
    emu.ops = lambda: (tmp_path / "host.map.ops").read_text().split()
    emu.script()
    yield emu
    client.close(5.0)


def boom(text):
    def run(*args):
        raise RuntimeError(text)
    return run


def test_u4a_a_raising_cutter(fake):
    first, second = Spy(3, 10, at_cut=boom("cut"), run_ended=boom("end")), Spy(3, 20)
    _split.attach(fake, first)
    _split.attach(fake, second)
    with pytest.raises(RuntimeError, match="cut") as caught:
        fake.run(6)
    assert str(caught.value.__context__) == "end"       # the recorder's or a hook's later failure is not lost
    assert second.seen("at_cut") == [] and second.seen("run_ended") == [(None, None, 0)]
    assert not fake._in_callback and fake._stop_request is None
    first.do = {}
    result = fake.run(6)
    assert (result.frames, result.first_frame, result.frame_total, result.stopped_by) == (6, 4, 9, "frames")
    assert second.seen("at_cut") == [(6, False), (9, False)]


def test_u4b_nested_run_and_close_in_a_callback(fake):
    refused = []

    def inside(frame, stopped):
        with pytest.raises(StateError, match="inside a callback") as caught:
            fake.run(1)
        refused.append(caught.value)
        fake.close()
        _split.request_stop(fake, "callback")           # the first reason wins
        assert not fake.closed

    spy = Spy(3, at_cut=inside)
    _split.attach(fake, spy)
    result = fake.run(10)
    assert (result.frames, result.stopped_by, len(refused)) == (3, "closed", 1)
    assert fake.closed and [call[0] for call in spy.calls[-2:]] == ["run_ended", "emulator_closing"]


def test_u4c_a_debug_stop_then_a_guest_error(fake):
    spy = Spy(4)
    _split.attach(fake, spy)
    fake.script({"frames": 3, "stop": _abi.AZH_STOP_BREAKPOINT, "open": 1})
    result = fake.run(10)
    assert (result.stopped_by, result.frame_open) == ("breakpoint", 1)
    assert spy.seen("at_cut") == [] and spy.seen("run_ended")[0][0] == result
    spy.do["run_ended"] = boom("end")
    fake.script({"frames": 1, "stop": _abi.AZH_STOP_GUEST_ERROR})
    with pytest.raises(RuntimeError, match="end") as caught:
        fake.run(10)
    guest = caught.value.__context__
    assert isinstance(guest, GuestError) and guest.result == spy.seen("run_ended")[1][0]


def test_u4d_ctrl_c_sends_no_audio_stop(fake, monkeypatch):
    spy = Spy()
    _split.attach(fake, spy)
    wait = fake._client._wait

    def interrupted(op, *args):
        if op == "run":
            assert fake._client._conn.poll(10)          # the reply is on the way and stays unread
            raise KeyboardInterrupt
        return wait(op, *args)

    monkeypatch.setattr(fake._client, "_wait", interrupted)
    with pytest.raises(KeyboardInterrupt):
        fake.run(5, audio=True)
    assert fake.ops() == ["audio_start", "run"] and not (fake._workdir / "audio.raw").exists()
    assert spy.seen("run_ended") == [(None, None, 0)] and not fake._capture


def test_u4d_system_exit_in_a_callback_still_stops_the_sound(fake):
    _split.attach(fake, Spy(3, at_cut=lambda *args: sys.exit(3)))
    with pytest.raises(SystemExit):
        fake.run(5, audio=True)
    assert fake.ops() == ["audio_start", "run", "audio_stop"]
    assert not fake._capture and not (fake._workdir / "audio.raw").exists()


def test_u4e_a_refused_event_counts_in_the_run(fake):
    _split.attach(fake, Spy(3))
    picture = (1, 1, b"\0\0\0")
    fake.script({}, {"err": [_abi.AZH_E_ORDER, "frame 2: no"]})
    with pytest.raises(StateError, match="^frame 5: no"):
        fake.run(10, camera=[(1, picture, "inner"), (5, picture, "inner")])
    assert fake.ops() == ["events_check", "run", "run"]


def test_u4f_wall_limit_used_up_at_a_cut(fake):
    _split.attach(fake, Spy(2, at_cut=lambda *args: time.sleep(1.1)))
    result = fake.run(10, wall_limit=1.0)
    assert (result.frames, result.stopped_by) == (2, "wall_limit") and fake.ops() == ["run"]


def test_u4g_sound_of_a_run_that_ends_in_a_guest_exit(fake):
    spy = Spy()
    _split.attach(fake, spy)
    fake.script({"stop": _abi.AZH_STOP_GUEST_EXITED})
    result = fake.run(10, audio=True)
    assert result.stopped_by == "guest_exited" and fake.closed
    assert len(bytes(memoryview(result.audio))) == 40 and result.audio_rate == 32728
    assert spy.seen("run_ended")[0][1] is not None


def test_u4h_changes_reach_the_cutters_and_quiet_runs_do_not(fake, tmp_path):
    spy = Spy(before_part=lambda *args: fake._memory_request("write", (8, b"f")))
    _split.attach(fake, spy)
    fake._memory_request("write", (4, b"a"))
    fake.set_input(Buttons.A)
    fake.run(3)
    fake.load_state(tmp_path / "state")
    before = len(spy.calls)
    _split.run_quietly(fake, 3)
    assert len(spy.calls) == before
    assert [(kind, args) for kind, args in spy.seen("changed")][:1] == [("write", (4, b"a"))]
    assert [kind for kind, _ in spy.seen("changed")] == ["write", "input", "write", "load"]
    assert spy.seen("part_done")[0][0].held.buttons == int(Buttons.A)


def test_u4i_a_copy_with_a_cutter_cannot_join_a_link(fake):
    _split.attach(fake, Spy())
    with pytest.raises(StateError, match="hook, freeze, recording or rewind="):
        Wireless._join(object.__new__(Wireless), [fake])
    assert not (fake._workdir / "host.map.ops").exists()         # refused before the worker is asked anything


def test_u4j_two_inputs_of_one_frame_keep_their_order_in_a_part(fake):
    spy = Spy(3)
    _split.attach(fake, spy)
    fake.run(6, inputs=[(5, Buttons.A), (2, Buttons.X), (5, Buttons.B)])
    sent = [array("i", part.records) for part, in spy.seen("part_done")]
    assert [list(records[:2]) for records in sent] == [[2, int(Buttons.X)], [2, int(Buttons.B)]]


def test_u4k_on_stop_gets_the_result_of_a_run_that_stopped_early(fake):
    results = []
    fake.on_stop(results.append)
    fake.run(2)                                             # ends on its frame count: no call
    fake.script({"frames": 1, "stop": _abi.AZH_STOP_BREAKPOINT})
    stopped = fake.run(5)
    assert results == [stopped] and stopped.stopped_by == "breakpoint"


def test_u4l_stop_run_in_a_callback_ends_the_run(fake):
    fake.on_frame(lambda frame: fake.stop_run(), every=3)
    result = fake.run(10)
    assert (result.frames, result.stopped_by) == (3, "callback") and fake.ops() == ["run"]


def test_u4m_only_a_guest_error_hands_its_result_to_the_cutters(fake):
    def fail(*args):
        error = RuntimeError("own")
        error.result = "not a RunResult"
        raise error

    spy = Spy(3, at_cut=fail)
    _split.attach(fake, spy)
    with pytest.raises(RuntimeError, match="own"):
        fake.run(6)
    assert spy.seen("run_ended") == [(None, None, 0)]


def test_u4n_no_run_ended_when_the_sound_capture_cannot_start(fake, monkeypatch):
    spy = Spy()
    _split.attach(fake, spy)
    request = fake._client.request

    def refused(op, *args):
        if op == "audio_start":
            raise HostError("no capture")
        return request(op, *args)

    monkeypatch.setattr(fake._client, "request", refused)
    with pytest.raises(HostError, match="no capture"):
        fake.run(5, audio=True)
    assert spy.calls == []
