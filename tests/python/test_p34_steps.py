"""Emulator.do and `run --steps` without an emulator (phase 34, rows A2, A3, A4)."""
from __future__ import annotations

from array import array
from pathlib import Path

import pytest

from libazahar import ArgumentError, Buttons, Emulator, StateError, _abi, _cli
from libazahar.inputs import Held
from libazahar.results import RunResult
from test_cli import FakeEmu, run_cli

A = int(Buttons.A)
B = int(Buttons.B)


class FakeClient:
    """Records the requests an Emulator sends; an answered run moves its frame count."""

    closed = False

    def __init__(self):
        self.requests = []
        self.final_frame_total = 0
        self.refuse = None

    def host_map(self):
        return None

    def annotate(self, exc):
        return exc

    def request(self, op, args, wait, frame_before=0):
        self.requests.append((op, args))
        if op == "run":
            if self.refuse is not None:
                error, self.refuse = self.refuse, None
                raise error
            result = _abi.Result()
            result.frames_run = _abi.Batch.from_buffer_copy(args[1]).frames
            self.final_frame_total += result.frames_run
            return "ok", bytes(result)
        return "ok", 0

    def ops(self):
        return [op for op, _ in self.requests]


def records(args):
    """(frame, buttons) of each input record of one run request: there is one per frame that has an input."""
    values = array("i", args[0])
    return [(values[at], values[at + 1]) for at in range(0, len(values), 15)]


def make_emulator(tmp_path):
    emu = object.__new__(Emulator)
    emu.timeout, emu.boot_timeout = 30.0, 300.0
    emu._workdir, emu._shots_dir, emu._sd = tmp_path, tmp_path / "shots", tmp_path / "sd"
    emu._sd.mkdir()
    emu._motion = False
    emu._held, emu._client = Held(), FakeClient()
    return emu


def held_release(tmp_path):
    """An Emulator after `hold A 3` with exact inputs: A still held, its release kept."""
    emu = make_emulator(tmp_path)
    result = emu.do("hold A 3", exact_inputs=True)
    assert result.frames == 3 and emu._client.ops() == ["run"]
    assert records(emu._client.requests[0][1]) == [(1, A)]
    assert int(emu.keys) == 0               # what the caller sees: the release is as good as given
    emu._client.requests.clear()
    return emu


# ---- A2: the kept release ----
def test_the_kept_release_is_first_in_the_next_run(tmp_path):
    emu = held_release(tmp_path)
    emu.run(2)
    assert emu._client.ops() == ["run"]
    assert records(emu._client.requests[0][1]) == [(1, 0)]
    emu._client.requests.clear()
    emu.run(1)
    assert records(emu._client.requests[0][1]) == []        # delivered once


def test_the_callers_item_at_frame_1_wins_over_the_kept_release(tmp_path):
    emu = held_release(tmp_path)
    emu.run(2, inputs=[(1, Buttons.B)])
    assert records(emu._client.requests[0][1]) == [(1, B)]


@pytest.mark.parametrize("call, op", [("load_state", "load_state"), ("save_state", "save_state")])
def test_the_kept_release_is_sent_before_a_state_call(tmp_path, call, op):
    emu = held_release(tmp_path)
    getattr(emu, call)(tmp_path / "one.state")
    assert emu._client.ops() == ["set_input", op]
    (record,) = emu._client.requests[0][1]
    assert record[1] == 0


def test_a_refused_run_keeps_the_release(tmp_path):
    emu = held_release(tmp_path)
    emu._client.refuse = StateError("refused")
    with pytest.raises(StateError):
        emu.run(2)
    emu._client.requests.clear()
    emu.load_state(tmp_path / "one.state")
    assert emu._client.ops() == ["set_input", "load_state"]


# ---- A3: refusals, and steps without frames ----
@pytest.mark.parametrize("text, message", [
    ("shot; wait 1", "shot: no frame yet: run first"),
    ("wait 1; home", "the home step needs Emulator(home=True)"),
    ("wait 1; motion 0 0 512 0 0 0 2", "the motion step needs Emulator(motion=True): the guest ignores it otherwise"),
])
def test_refused_steps_run_nothing(tmp_path, text, message):
    emu = make_emulator(tmp_path)
    with pytest.raises(ArgumentError) as error:
        emu.do(text)
    assert str(error.value) == message
    assert emu._client.requests == []


def test_steps_without_frames(tmp_path):
    emu = make_emulator(tmp_path)
    emu._client.final_frame_total = 7
    result = emu.do("down A")
    assert isinstance(result, RunResult)
    assert (result.frames, result.first_frame, result.last_frame, result.frame_total) == (0, 8, 7, 7)
    assert emu._client.ops() == ["set_input"]
    assert emu._client.requests[0][1][0][1] == A


# ---- A4: run --steps through the command line ----
class StepsEmu(FakeEmu):
    def do(self, text, **kwargs):
        self.did = (text, kwargs)
        return RunResult(frames=3, stopped_by="frames", first_frame=1, last_frame=3, frame_total=3, vblanks=3,
                         wall_s=0.1)


@pytest.fixture
def steps_emu(monkeypatch):
    FakeEmu.outcome, FakeEmu.last = None, None
    monkeypatch.setattr(_cli, "Emulator", StepsEmu)


def test_run_steps_reaches_do(capsys, tmp_path, steps_emu):
    steps = "press A; wait 2; shot"
    code, out, err = run_cli(capsys, "run", "app.3dsx", "--steps", steps, "--workdir", str(tmp_path / "w"))
    assert code == 0, err
    assert FakeEmu.last.did == (steps, {"exact_inputs": False, "stop_on_fault": False})
    assert FakeEmu.last.ran is None


@pytest.mark.parametrize("extra, message", [
    (["--steps", "wait 1", "--frames", "5"], "not allowed with argument"),
    ([], "one of the arguments --frames --steps is required"),
    (["--steps", "wait 1", "--shot", "1"], "--steps does not go with --shot"),
])
def test_run_wants_exactly_one_of_steps_and_frames(capsys, tmp_path, steps_emu, extra, message):
    try:
        code = _cli.main(["run", "app.3dsx", "--workdir", str(tmp_path / "w"), *extra])
    except SystemExit as exit_:                 # argparse's own refusals leave this way
        code = exit_.code
    out = capsys.readouterr()
    assert code == 2 and message in out.out + out.err
    assert FakeEmu.last is None
