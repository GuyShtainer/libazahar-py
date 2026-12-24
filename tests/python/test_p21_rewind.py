"""Rows U2b, U3, U4 and the engine's part of U5 of phase 21: rewind's cutter and back(), without a boot or a worker."""
from __future__ import annotations

import time
import warnings
from collections import namedtuple
from pathlib import Path
from types import SimpleNamespace

import pytest

from libazahar import _abi, _gdb, _rewind, _split
from libazahar.debug import Breakpoints, Watchpoints
from libazahar.emulator import Emulator
from libazahar.errors import ArgumentError, GuestError, HostError, StateError
from libazahar.inputs import Held

LEFT_BEHIND = ("", ".sd", ".meta", ".tmp", ".sd.tmp", ".sd.old", ".meta.tmp")     # the seven names of a point
FOLDERS = (".sd", ".sd.tmp", ".sd.old")


class FakeClient:
    """Answers what a run and rewind send. ``script``: what the next batches do; ``fail``: per op, one entry for each
    coming request, an error to raise or None; ``dead``: every request is refused as after a failed load."""

    def __init__(self, sd):
        self.sd = sd
        self.closed = self.reply_pending = self.dead = False
        self.final_frame_total = 0
        self.requests, self.script, self.saves, self.fail, self.saved = [], [], [], {}, {}
        self.loads = 0

    def host_map(self):
        return None

    def annotate(self, exc):
        return exc

    def close(self, timeout=30.0):
        self.closed = True

    def request(self, op, args, wait, frame_before=0):
        assert not self.closed
        self.requests.append((op, args))
        if self.dead:
            raise HostError(f"{op} needs a successful azh_boot")
        queue = self.fail.get(op)
        error = queue.pop(0) if queue else None
        if op == "save_state":
            self._save(Path(args[0]), error)
        if error is not None:
            raise error
        if op == "run":
            return "ok", self._run(args)
        if op == "load_state":
            self.final_frame_total = self.saved[args[0]]
            self.loads += 1
            (self.sd / "restored").write_bytes(b"x" * self.loads)        # a load writes the SD folder
        return "ok", 0 if op == "save_state" else None

    def _save(self, path, error):
        """A save that fails leaves all that a cut-short one can; a good one the state, its .meta and its SD copy."""
        for suffix in LEFT_BEHIND if error is not None else ("", ".meta", ".sd"):
            made = path.parent / (path.name + suffix)
            if suffix in FOLDERS:
                made.mkdir()
                (made / "file").write_bytes(b"card")
            else:
                made.write_bytes(b"state")
        self.saves.append(self.final_frame_total)
        self.saved[str(path)] = self.final_frame_total

    def _run(self, args):
        step = self.script.pop(0) if self.script else {}
        frames = step.get("frames", _abi.Batch.from_buffer_copy(args[1]).frames)
        first = self.final_frame_total + 1
        self.final_frame_total += frames
        return bytes(_abi.Result(frames_run=frames, stop_reason=step.get("stop", 0), first_frame=first,
                                 last_frame=self.final_frame_total, vblanks=frames, frame_open=step.get("open", 0)))


def make(tmp_path, options=None, camera=None):
    emu = object.__new__(Emulator)
    emu.timeout, emu.boot_timeout, emu._finalizer, emu._memory, emu._symbols = 30.0, 300.0, None, None, {}
    emu._workdir, emu._shots_dir, emu._sd = tmp_path, tmp_path / "shots", tmp_path / "sd"
    emu._sd.mkdir(exist_ok=True)
    emu._held, emu._client, emu._rewind = Held(), FakeClient(emu._sd), None
    emu.breakpoints = Breakpoints(emu._debug_request, emu._address)
    emu.watchpoints = Watchpoints(emu._debug_request, emu._address)
    if camera:
        emu._camera_boot = camera
    if options:
        _rewind.attach(emu, options)
    return emu, emu._client


def broken(emu):
    """(frame of the point, where its journal is broken) of every point."""
    return [(point.frame, point.journal.broken_at) for point in emu._rewind.ring.points]


def test_u2b_points_at_their_frames_and_breaks_where_they_belong(tmp_path):
    emu, fake = make(tmp_path, _rewind.Rewind(every=20))            # two points are 2 frames apart or more
    emu.run(50)
    assert fake.saves == [1, 20, 40]                                # the first after the first frame
    fake.script = [{"frames": 10, "stop": _abi.AZH_STOP_BREAKPOINT, "open": 1}]
    emu.run(30)                                                     # the stop is at 60, on a due point
    assert fake.saves == [1, 20, 40] and emu.frame_total == 60
    emu.run(10)                                                     # it is saved once the open frame has ended
    assert fake.saves == [1, 20, 40, 61] and broken(emu)[-1] == (61, None)
    fake.script = [{"frames": 7, "stop": _abi.AZH_STOP_WATCHPOINT}]
    emu.run(9)                                                      # 77, stopped between two frames
    emu.set_reg(0, 1)
    emu.run(5)                                                      # wanted, but the guest is still stopped
    assert fake.saves == [1, 20, 40, 61, 78, 80] and broken(emu)[-3] == (61, 77)

    fake.fail["run"] = [HostError("the batch is lost")]
    with pytest.raises(HostError):
        emu.run(5)                                                  # from 82: the part never ends
    assert broken(emu)[-1] == (80, None)
    emu.run(1)
    assert broken(emu)[-2] == (80, 82) and fake.saves[-1] == 82
    fake.script = [{"frames": 3, "stop": _abi.AZH_STOP_GUEST_ERROR}]
    with pytest.raises(GuestError):
        emu.run(10)                                                 # 83 -> 86
    assert broken(emu)[-1] == (82, 86)
    emu.run(2)
    assert fake.saves[-1] == 86 and broken(emu)[-1] == (86, None)
    (emu.sd / "made by the script").write_bytes(b"1")
    emu.run(1)
    assert broken(emu)[-2] == (86, 88) and fake.saves[-1] == 88

    before = len(fake.saves)
    for _ in range(6):
        emu.set_reg(0, 1)
        emu.run(1)
    assert fake.saves[before:] == [90, 92, 94]

    emu.load_state(tmp_path / "rewind" / f"point-{len(fake.saves) - 1}")        # another past: nothing is kept
    assert _rewind.rewind_range(emu) == (94, 94)
    assert list((tmp_path / "rewind").iterdir()) == []


def test_u3_a_failed_and_a_slow_save(tmp_path, monkeypatch):
    folder = tmp_path / "rewind"
    (folder / "point-7.sd.tmp").mkdir(parents=True)                 # left by a killed script
    (folder / "notes.txt").write_bytes(b"mine")
    emu, fake = make(tmp_path, _rewind.Rewind(every=20))
    assert [path.name for path in folder.iterdir()] == ["notes.txt"]
    fake.fail["save_state"] = [None, HostError("AZH_E_IO: disk full")]
    with pytest.warns(RuntimeWarning) as caught:
        result = emu.run(30)
    assert (result.frames, result.stopped_by) == (30, "frames")
    assert [str(warning.message) for warning in caught] == [
        "rewind: a point at frame 20 could not be saved (AZH_E_IO: disk full); trying again in 2 frames"]
    assert fake.saves == [1, 20, 22] and broken(emu) == [(1, 20), (22, None)]
    assert not list(folder.glob("point-1*"))                        # none of the seven names of the failed one

    now = [0.0]

    def jump():
        now[0] += 3.0
        return now[0]

    monkeypatch.setattr(_rewind, "time", SimpleNamespace(monotonic=jump, sleep=time.sleep))
    with pytest.warns(RuntimeWarning) as caught:
        emu.run(30)                                                 # two points, one warning
    assert fake.saves[-2:] == [40, 60]
    assert [str(warning.message) for warning in caught] == [
        "rewind: saving a point took 3.0 s: put the workdir on an SSD, or raise every="]


def test_u4_back_sends_the_right_requests(tmp_path, monkeypatch):
    first, second = (1, 1, b"aaa"), (1, 1, b"bbb")
    emu, fake = make(tmp_path, _rewind.Rewind(every=100), camera={0: first, 1: first})
    emu.breakpoints.add(0x100)
    emu.run(10)
    emu._memory_request("write", (8, b"w"))
    emu.run(20)
    emu.set_camera(second, "inner")
    emu.set_camera(second, "outer_left")
    emu.run(10)
    point = emu._rewind.ring.points[0]

    del fake.requests[:]
    assert _rewind.back(emu, 15) == 25 and emu.frame_total == 25
    sent = [(op, _abi.Batch.from_buffer_copy(args[1]).frames if op == "run" else args) for op, args in fake.requests]
    assert sent == [("load_state", (str(point.path),)),
                    ("camera", (1, b"aaa", 1, 1)), ("camera", (2, None, 0, 0)),
                    ("run", 9), ("write", (8, b"w")), ("run", 15),
                    ("break", (_abi.AZH_DBG_ADD, 0x100))]
    emu.run(5)
    assert broken(emu) == [(1, None)] and fake.saves == [1]         # the load's own SD writes are no break

    del fake.requests[:]
    with monkeypatch.context() as patch:
        usage = namedtuple("usage", "total used free")(1, 1, 0)
        patch.setattr(_rewind.shutil, "disk_usage", lambda path: usage)
        with pytest.raises(StateError, match="1 MB needed, 0 MB free; nothing was changed"):
            _rewind.back(emu, 5)
    assert fake.requests == []

    emu._stop = stop = object()
    fake.fail["load_state"] = [StateError("bad file")]
    with pytest.raises(StateError, match=r"point at frame 1 was refused \(bad file\); the point was not loaded"):
        _rewind.back(emu, 5)
    assert [op for op, _ in fake.requests] == ["load_state", "audio_count"]
    assert emu._stop is stop and not emu.closed and broken(emu) == [(1, 30)]
    emu._stop = None

    del fake.requests[:]
    fake.script = [{"frames": 3}]
    with pytest.raises(StateError, match=r"replay of frame 2 to 25 ended early \(3 of 9 frames"):
        _rewind.back(emu, 5)
    assert fake.requests[-1] == ("break", (_abi.AZH_DBG_ADD, 0x100))
    assert emu.frame_total == 4 and broken(emu) == [(1, 4)]

    def die(op, args, wait, frame_before=0, request=fake.request):
        if op == "load_state":
            fake.dead = True
        return request(op, args, wait, frame_before)

    fake.request = die
    with pytest.raises(StateError, match="the SD folder is incomplete; point .*point-0 is kept"):
        _rewind.back(emu, 1)
    assert emu.closed
    emu.close()
    assert point.path.is_file() and Path(f"{point.path}.sd").is_dir()


def test_u5_the_engines_refusals(tmp_path):
    for bad in (dict(every=9), dict(every=100_001), dict(keep=0), dict(keep=1001), dict(max_mb=0),
                dict(max_mb=1_000_001), dict(every=True), dict(keep=2.0)):
        with pytest.raises(ArgumentError, match=f"Rewind {next(iter(bad))}= must be an integer"):
            _rewind.Rewind(**bad)

    emu, _ = make(tmp_path)
    with pytest.raises(ArgumentError, match=r"rewind= must be a Rewind\(\)"):
        _rewind.attach(emu, True)
    for call in (lambda: _rewind.back(emu, 1), lambda: _rewind.recorded_inputs(emu)):
        with pytest.raises(StateError, match=r"boot with rewind=Rewind\(\) to go back"):
            call()
    assert _rewind.rewind_range(emu) == (0, 0)

    _rewind.attach(emu, _rewind.Rewind(every=20))
    for bad in (-1, True, 1.5):
        with pytest.raises(ArgumentError, match="frames must be an integer 0 or more"):
            _rewind.back(emu, bad)
    with pytest.raises(StateError, match="frame 0 cannot be reached: back.. reaches from 0; nearest: none before"):
        _rewind.back(emu, 0)
    emu.run(30)
    emu.set_reg(0, 1)
    emu.run(10)                                                     # a break at 30, a point at once
    emu.set_reg(0, 1)                                               # one frame after a point: the next is at 42
    emu.run(30)
    assert _rewind.rewind_range(emu) == (2, 70) and _rewind.recorded_inputs(emu)
    with pytest.raises(StateError, match="frame 1 cannot be reached: back.. reaches from 2; nearest: none before it, "
                                         "2 after it"):
        _rewind.back(emu, 69)
    with pytest.raises(StateError, match="frame 41 cannot be reached.*nearest: 40 before it, 43 after it"):
        _rewind.back(emu, 29)
    _split.attach(emu, type("Back", (_split.Cutter,), {"run_ended": lambda self, *args: _rewind.back(emu, 1)})())
    with pytest.raises(StateError, match="back inside a callback"):
        emu.run(1)


@pytest.mark.parametrize("how", ["a cutter raises", "an interrupt"])
def test_a_back_left_by_an_exception_keeps_no_forgotten_future(tmp_path, how):
    emu, fake = make(tmp_path, _rewind.Rewind(every=100))
    emu.run(200)
    emu._memory_request("write", (8, b"w"))                         # so that the replay is two runs
    emu.run(150)
    emu._memory_request("write", (8, b"x"))
    assert [point.frame for point in emu._rewind.ring.points] == [1, 100, 200, 300]

    if how == "a cutter raises":
        def refuse(self, kind, args):
            if kind == "load":
                raise HostError("cannot read the log")

        _split.attach(emu, type("Raises", (_split.Cutter,), {"changed": refuse})())
        with pytest.raises(HostError, match="cannot read the log"):
            _rewind.back(emu, 100)
    else:
        fake.fail["run"] = [KeyboardInterrupt()]
        with pytest.raises(KeyboardInterrupt):
            _rewind.back(emu, 100)

    assert [point.frame for point in emu._rewind.ring.points] == [1, 100, 200]
    emu.run(150)
    assert fake.saves[4:] and emu._rewind.ring.points[-1].frame > 200      # points of the new past


def test_gdb_and_rewind_refuse_each_other_and_open_no_port(tmp_path, monkeypatch):
    def no_port(port):
        raise AssertionError("a port was opened")

    monkeypatch.setattr(_gdb, "_listen", no_port)
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    emu, fake = make(tmp_path / "a", _rewind.Rewind())
    with pytest.raises(StateError, match=r"gdb_server\(\) does not go with rewind=: boot without rewind="):
        _gdb.GdbServer(emu)
    assert fake.requests == []

    monkeypatch.setattr(_gdb, "_listen", lambda port: SimpleNamespace(getsockname=lambda: ("", 1), close=lambda: None))
    emu, _ = make(tmp_path / "b")
    server = _gdb.GdbServer(emu)
    with pytest.raises(StateError, match=r"rewind= does not go with gdb_server\(\): close the server first"):
        _rewind.attach(emu, _rewind.Rewind())
    server.close()
    _rewind.attach(emu, _rewind.Rewind())


POKES = [("write", (8, b"w")), ("camera", (0, b"abc", 1, 1)), ("nfc_place", (b"tag",)), ("nfc_remove", ())]
CHANGES = ([(kind, args, False, "poke") for kind, args in POKES]
           + [(kind, args, True, "break") for kind, args in POKES]
           + [("input", (), False, "none"), ("input", (), True, "break")]
           + [(kind, (), False, "break") for kind in ("reg", "step", "reset")]
           + [(kind, (), False, "gone") for kind in ("load", "raw_load")])


@pytest.mark.parametrize("kind, args, frame_open, want", CHANGES)
def test_what_a_change_from_outside_does_to_the_journal(tmp_path, kind, args, frame_open, want):
    emu, _ = make(tmp_path, _rewind.Rewind(every=100))
    emu.run(10)
    if frame_open:
        emu._stop, emu._open_frame = object(), 1
    _split.changed(emu, kind, args)
    points = emu._rewind.ring.points
    if want == "gone":
        assert points == []
    else:
        assert broken(emu) == [(1, 10 if want == "break" else None)]
        assert points[0].journal.pokes == ([(10, kind, args)] if want == "poke" else [])


def test_exact_inputs_drained_frames_and_close(tmp_path):
    emu, fake = make(tmp_path, _rewind.Rewind(every=20))
    loads, drain = [], [0]
    _split.attach(emu, type("Spy", (_split.Cutter,), {"changed": lambda self, kind, args: loads.append(kind)})())

    def request(op, args, wait, frame_before=0, plain=fake.request):
        reply = plain(op, args, wait, frame_before)
        if op != "save_state":
            return reply
        k, drain[0] = drain[0], 0
        fake.final_frame_total += k
        fake.saved[args[0]] += k
        return "ok", k

    fake.request = request

    def replayed(frames):
        del fake.requests[:]
        _rewind.back(emu, frames)
        batches = [_abi.Batch.from_buffer_copy(sent[1]) for op, sent in fake.requests if op == "run"]
        return [(batch.frames, batch.exact_inputs) for batch in batches]

    emu.run(30, exact_inputs=True)
    emu.run(30)
    assert replayed(25) == [(10, 1), (5, 0)] and emu.frame_total == 35
    assert [point.frame for point in emu._rewind.ring.points] == [1, 20] and loads == ["load"]
    assert replayed(10) == [(5, 1)]                                 # 25: before the change
    emu.run(10)
    assert replayed(2) == [(5, 1), (8, 0)]                          # the forgotten change at 31 is gone

    drain[0] = 2
    emu.save_state(tmp_path / "mine")                               # the script's own save ran 2 frames
    emu.run(1)
    assert broken(emu)[-2] == (20, 33)
    drain[0] = 2
    emu.run(20)                                                     # so did the point's at 40
    assert broken(emu)[-3:] == [(20, 33), (35, 40), (42, None)]
    emu.close()
    assert list((tmp_path / "rewind").iterdir()) == []
