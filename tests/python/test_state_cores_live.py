"""Row S3 of phase 30: a state written by a lazpy.6 core loads on lazpy.7 and the other way round.

Control: the lazpy.6 core boots the test app, runs 100 frames, saves a state, runs N more frames; its frame count and the
screen digest then are the control. The state boots on the lazpy.7 core and runs N frames: the same frame count and the
same digest. Back: a state written by lazpy.7 to .9 boots on lazpy.6 and gives the same again; one written by lazpy.10 or
later (patch 0058 stores one more field) is refused with a StateError, never loaded wrongly. The first lazpy.6 boot also
asks for the draw list, which raises NeedsLazpyCore ("needs core lazpy.7"), and runs on. The two boots that write a
state then time 20 in-memory loads each and print both medians (also in <LAZ_P30_RUN>/s3-load-times.txt, default
runs/p30/s3). The plant (LAZ_TEST_PLANT_RED=1) flips one byte of the lazpy.6-written state 100 bytes before its end, in
the part of the file the loader checks, so the lazpy.7 load must fail and the test goes RED.
Needs LAZ_CORE (lazpy.7 or later) and LAZ_CORE_OLD6 (lazpy.6); a state does not carry across systems, so this runs where both
cores are the same system."""
from __future__ import annotations

import os
import shutil
import statistics
import sys
import time
from pathlib import Path
from typing import List, Tuple

import pytest

import p9_probe as pp
from conftest import _missing
from libazahar import Emulator, NeedsLazpyCore, StateError, images

pytestmark = pytest.mark.slow

SAVE_AT = 100
AFTER = 120
FLIP_FROM_END = 100             # the refused flip of 903 was at 209948 of 210048 bytes: 100 bytes before the end
LOADS = 20
REPO = Path(__file__).resolve().parents[2]


def _after(emu: Emulator) -> Tuple[int, str]:
    emu.run(AFTER)
    return emu.frame_total, images.digest(emu.screens())


def _load_times(emu: Emulator) -> List[float]:
    """Seconds of each of LOADS in-memory loads of the state as it is now."""
    state = emu.save_raw_state()
    times = []
    for _ in range(LOADS):
        began = time.perf_counter()
        emu.load_raw_state(state)
        times.append(time.perf_counter() - began)
    return times


def _write_state(app: Path, core: Path, folder: Path, state: Path,
                 old: bool = False) -> Tuple[Tuple[int, str], float]:
    """Boot on ``core``, run, save ``state``, run on: the control (frame count, digest) of that core, and the median
    time of an in-memory load, taken after it. ``old``: the core must refuse a draw list, and the run goes on."""
    with Emulator(app, folder, core=core) as emu:
        emu.run(SAVE_AT)
        if old:
            with pytest.raises(NeedsLazpyCore, match=r"needs core lazpy\.7"):
                emu.gpu.watch(draws=True)
        emu.save_state(state)
        control = _after(emu)
        return control, statistics.median(_load_times(emu))


def _load_and_run(app: Path, core: Path, folder: Path, state: Path) -> Tuple[int, str]:
    with Emulator(app, folder, core=core, state=state) as emu:
        return _after(emu)


def test_s3_states_cross_lazpy6_and_lazpy7(lazpy_core, old6_core, host_paths, workdir):
    if b"lazpy_draw_watch" not in Path(lazpy_core).read_bytes():
        _missing(lazpy_core, "set LAZ_CORE to a lazpy.7 core", "lazpy_core")
    plant = os.environ.get("LAZ_TEST_PLANT_RED") == "1"
    app = host_paths.app
    for name in ("old-make", "new-load", "new-make", "old-load"):
        (workdir / name).mkdir()
    state_old, state_new = workdir / "old-make" / "state", workdir / "new-make" / "state"
    control, old_load_s = _write_state(app, old6_core, workdir / "old-make", state_old, old=True)
    if plant:
        data = bytearray(state_old.read_bytes())
        data[len(data) - FLIP_FROM_END] ^= 0xFF
        state_old.write_bytes(bytes(data))
    forward = _load_and_run(app, lazpy_core, workdir / "new-load", state_old)
    new_control, new_load_s = _write_state(app, lazpy_core, workdir / "new-make", state_new)
    if b"lazpy_app_events" in Path(lazpy_core).read_bytes():       # lazpy.10 or later
        with pytest.raises(StateError, match="refused the state"):
            _load_and_run(app, old6_core, workdir / "old-load", state_new)
        back = control
    else:
        back = _load_and_run(app, old6_core, workdir / "old-load", state_new)
    medians = f"median of {LOADS} in-memory loads: lazpy.6 {old_load_s * 1000:.2f} ms, " \
              f"lazpy.7 {new_load_s * 1000:.2f} ms"
    print(medians, file=sys.stderr)
    run = Path(os.environ.get("LAZ_P30_RUN") or REPO / "runs" / "p30" / "s3")
    run.mkdir(parents=True, exist_ok=True)
    with (run / "s3-load-times.txt").open("a") as out:
        out.write(medians + "\n")
    pp.note(f"s3 control(lazpy.6)={control[0]},{control[1][:12]} forward={forward[0]},{forward[1][:12]} "
            f"lazpy.7 control={new_control[0]},{new_control[1][:12]} back={back[0]},{back[1][:12]} plant={plant}")
    assert forward == control, "a lazpy.6 state loaded on lazpy.7 does not continue as lazpy.6 does"
    assert new_control == control, "lazpy.7 does not continue as lazpy.6 does"
    assert back == control, "a lazpy.7 state loaded on lazpy.6 does not continue as lazpy.6 does"


# Phase 54: a state written by lazpy.10 loads on lazpy.11, plain and with every setting. The state, the app it was made
# with and the picture one frame after the save lie in LAZ_P54_STATES (default runs/p54/states; make.py there is the
# recipe): lazpy10.state (saved at frame 120), lazpy10.rgb (both screens at frame 121), testapp-1.16.0.3dsx. They are
# not in the repository: in a clone that names none the test is skipped, and a named folder without them is a failure.
P54_SETTINGS = {"plain": {}, "strict-times": {"strict": True, "times": "sd"}}


@pytest.mark.parametrize("name", P54_SETTINGS)
def test_p54_a_lazpy10_state_loads_on_lazpy11(name, lazpy_core, host_paths, workdir):
    if b"citra_lazpy_strict" not in Path(lazpy_core).read_bytes():
        _missing(lazpy_core, "set LAZ_CORE to a lazpy.11 core", "lazpy_core")
    states = Path(os.environ.get("LAZ_P54_STATES") or REPO / "runs" / "p54" / "states")
    state = states / "lazpy10.state"
    if not state.is_file():
        if not os.environ.get("LAZ_P54_STATES"):
            pytest.skip("needs a lazpy.10 state, which the repository does not hold: make one with a lazpy.10 core "
                        "and set LAZ_P54_STATES to its folder")
        _missing(state, "make the lazpy.10 state (runs/p54/states/make.py) or set LAZ_P54_STATES", "p54_state")
    data = bytearray(state.read_bytes())
    if os.environ.get("LAZ_TEST_PLANT_RED") == "1":           # one byte of a part the loader checks
        data[len(data) - FLIP_FROM_END] ^= 0xFF
    mine = workdir / "lazpy10.state"
    mine.write_bytes(bytes(data))
    for beside in (state.with_name("lazpy10.state.meta"),):
        shutil.copyfile(beside, workdir / beside.name)
    if state.with_name("lazpy10.state.sd").is_dir():
        shutil.copytree(state.with_name("lazpy10.state.sd"), workdir / "lazpy10.state.sd")
    with Emulator(states / "testapp-1.16.0.3dsx", workdir / "run", core=lazpy_core, state=mine,
                  **P54_SETTINGS[name]) as emu:
        if name == "plain":
            emu.run(1)
            top, bottom = emu.screens()
            assert emu.frame_total == 121
            assert top.tobytes() + bottom.tobytes() == (states / "lazpy10.rgb").read_bytes()
        else:
            began = emu.frame_total
            emu.run(60)
            assert emu.frame_total == began + 60


# Phase 56: a state written by lazpy.11 loads on lazpy.12, plain and with every word of times=. Beside the state in
# LAZ_P55_STATES (default runs/p55/states; its README.md is the recipe): lazpy11.state (saved at frame 120), lazpy11.rgb
# (both screens at frame 121), testapp.3dsx. As above: skipped where no folder is named,
# a failure where a named one lacks them.
P55_SETTINGS = {"plain": {}, "all-words": {"times": "sd,draw,calls,cpu"}}


@pytest.mark.parametrize("name", P55_SETTINGS)
def test_p55_a_lazpy11_state_loads_on_lazpy12(name, lazpy_core, host_paths, workdir):
    if b"citra_lazpy_cpu_times" not in Path(lazpy_core).read_bytes():
        _missing(lazpy_core, "set LAZ_CORE to a lazpy.12 core", "lazpy_core")
    states = Path(os.environ.get("LAZ_P55_STATES") or REPO / "runs" / "p55" / "states")
    state = states / "lazpy11.state"
    if not state.is_file():
        if not os.environ.get("LAZ_P55_STATES"):
            pytest.skip("needs a lazpy.11 state, which the repository does not hold: make one with a lazpy.11 core "
                        "and set LAZ_P55_STATES to its folder")
        _missing(state, "make the lazpy.11 state (runs/p55/states/README.md) or set LAZ_P55_STATES", "p55_state")
    mine = workdir / "lazpy11.state"
    shutil.copyfile(state, mine)
    shutil.copyfile(state.with_name("lazpy11.state.meta"), workdir / "lazpy11.state.meta")
    if state.with_name("lazpy11.state.sd").is_dir():
        shutil.copytree(state.with_name("lazpy11.state.sd"), workdir / "lazpy11.state.sd")
    with Emulator(states / "testapp.3dsx", workdir / "run", core=lazpy_core, state=mine, **P55_SETTINGS[name]) as emu:
        if name == "plain":
            emu.run(1)
            top, bottom = emu.screens()
            assert emu.frame_total == 121
            assert top.tobytes() + bottom.tobytes() == (states / "lazpy11.rgb").read_bytes()
        else:
            began = emu.frame_total
            emu.run(60)
            assert emu.frame_total == began + 60
