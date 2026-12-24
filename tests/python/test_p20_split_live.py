"""Row V1 of docs/plans/phase-20.md: on the real core a run cut into parts equals an unsplit one, and a key pressed in a
callback counts from the next frame. A second, short run ends on a debug text. Two fresh boots: from one boot and a state, a red row could not tell the split from
the load."""
from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

import d_helpers as dh
from conftest import need_source_app
from libazahar import _split
from libazahar.inputs import Buttons, Touch

pytestmark = pytest.mark.slow

TEXT = "ready f=80 "                    # the app logs it at its frame 80
SECOND = "f=110 "                        # its line of frame 110, for the run that ends on a debug text
WARM, FRAMES = 13, 120
PRESS_AT = 32                           # batch frame of the key in the unsplit run
SHOTS = (7, 60, 61)


class Every11(_split.Cutter):
    """Due at every multiple of 11; presses A after the frame before the unsplit run's input takes effect."""

    def __init__(self, emu):
        self.emu, self.frames = emu, []

    def next_cut(self, frame):
        return (frame // 11 + 1) * 11

    def at_cut(self, frame, stopped):
        self.frames.append(frame)
        if frame == WARM + PRESS_AT - 1:
            self.emu.set_input(Buttons.A)


def batches(emu) -> int:
    return (emu.workdir / "host.log").read_text(errors="replace").count("batch frames=")


def as_dict(result) -> dict:
    """The result's fields but ``wall_s``. Sound is compared in test_audio_live.py: this app makes none."""
    return {f.name: getattr(result, f.name) for f in dataclasses.fields(result) if f.name != "wall_s"}


def run_one(host_paths, folder: Path, seed_dir: Path, split: bool):
    """One fresh boot: warm up, then the run under test. Returns the result as a dict, the app's log, the frames the
    cutter noted and the batches the run sent."""
    elf = need_source_app()
    with dh.boot(host_paths, folder, seed_dir, elf=elf) as emu:
        emu.run(WARM)
        cutter = Every11(emu)
        inputs = [(50, Touch(100, 120))]
        if split:
            _split.attach(emu, cutter)
        else:
            inputs.insert(0, (PRESS_AT, Buttons.A))
        before = batches(emu)
        result = emu.run(FRAMES, inputs=inputs, shots=SHOTS, watch=[("g_record", 4)], watch_every=7, exact_inputs=True,
                         stop_file=dh.LOG, stop_text=TEXT, stop_every=30)
        fields = as_dict(result)
        fields["shots"] = {frame: (shot.frame, shot.frame_total, shot.top.read_bytes(), shot.bottom.read_bytes())
                           for frame, shot in result.shots.items()}
        fields["second"] = as_dict(emu.run(40, debug_text=SECOND))
        return fields, (emu.sd / dh.LOG).read_text(errors="replace").splitlines(), cutter.frames, batches(emu) - before


def test_v1_a_split_run_equals_an_unsplit_one(host_paths, workdir, seed):
    seed_dir = seed(ready_at=80)
    plain, plain_log, _, plain_batches = run_one(host_paths, workdir / "a", seed_dir, False)
    split, split_log, noted, split_batches = run_one(host_paths, workdir / "b", seed_dir, True)
    assert (plain["frames"], plain["stopped_by"]) == (90, "sd_text")
    assert plain["second"]["stopped_by"] == "debug_text" and 0 < plain["second"]["frames"] < 40
    for name in plain:
        assert split[name] == plain[name], name
    assert split_log == plain_log
    assert noted[:8] == list(range(22, 100, 11)) and noted[8:] == [110]
    assert plain_batches == 2 and split_batches > 3
