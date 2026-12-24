"""S4 and phase 25's L6 (Mac part): a state written by a lazpy.5 core loads on lazpy.6 and the other way round.

Control: the lazpy.5 core boots the test app, runs 100 frames, saves a state, runs N more frames; its frame count and the
screen digest then are the control. The state boots on the lazpy.6 core and runs N frames: the same frame count and the
same digest. Back: a state written by lazpy.6 boots on lazpy.5 and gives the same again. The first lazpy.5 boot also
asks it to close the lid, which raises NeedsLazpyCore, and runs on. The two boots that write a state then time 20
in-memory loads each and print both medians (also in <LAZ_P25_RUN>/l6-load-times.txt, default runs/p25/i). The plant
(LAZ_TEST_PLANT_RED=1) flips one byte of the lazpy.5-written state 100 bytes before its end (903's refused flip, offset
209948, was 100 bytes before the end of the 210048-byte fixture state), in the part of the file the loader checks
(docs/status/lazpy/5-done/903: that flip was refused), so the lazpy.6 load must fail and the test goes RED.
Needs LAZ_CORE (lazpy.6) and LAZ_CORE_OLD5 (lazpy.5); a state does not carry across systems, so this runs where both
cores are the same system."""
from __future__ import annotations

import os
import statistics
import sys
import time
from pathlib import Path
from typing import List, Tuple

import pytest

import p9_probe as pp
from conftest import _missing
from libazahar import Emulator, NeedsLazpyCore, images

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
    time of an in-memory load, taken after it. ``old``: the core must refuse a system control, and the run goes on."""
    with Emulator(app, folder, core=core) as emu:
        emu.run(SAVE_AT)
        if old:
            with pytest.raises(NeedsLazpyCore):
                emu.close_lid()
        emu.save_state(state)
        control = _after(emu)
        return control, statistics.median(_load_times(emu))


def _load_and_run(app: Path, core: Path, folder: Path, state: Path) -> Tuple[int, str]:
    with Emulator(app, folder, core=core, state=state) as emu:
        return _after(emu)


def test_s4_states_cross_lazpy5_and_lazpy6(lazpy_core, old5_core, host_paths, workdir):
    if b"lazpy_lid_set" not in Path(lazpy_core).read_bytes():
        _missing(lazpy_core, "set LAZ_CORE to a lazpy.6 core", "lazpy_core")
    plant = os.environ.get("LAZ_TEST_PLANT_RED") == "1"
    app = host_paths.app
    for name in ("old-make", "new-load", "new-make", "old-load"):
        (workdir / name).mkdir()
    state_old, state_new = workdir / "old-make" / "state", workdir / "new-make" / "state"
    control, old_load_s = _write_state(app, old5_core, workdir / "old-make", state_old, old=True)
    if plant:
        data = bytearray(state_old.read_bytes())
        data[len(data) - FLIP_FROM_END] ^= 0xFF
        state_old.write_bytes(bytes(data))
    forward = _load_and_run(app, lazpy_core, workdir / "new-load", state_old)
    new_control, new_load_s = _write_state(app, lazpy_core, workdir / "new-make", state_new)
    back = _load_and_run(app, old5_core, workdir / "old-load", state_new)
    medians = f"median of {LOADS} in-memory loads: lazpy.5 {old_load_s * 1000:.2f} ms, " \
              f"lazpy.6 {new_load_s * 1000:.2f} ms"
    print(medians, file=sys.stderr)
    run = Path(os.environ.get("LAZ_P25_RUN") or REPO / "runs" / "p25" / "i")
    run.mkdir(parents=True, exist_ok=True)
    with (run / "l6-load-times.txt").open("a") as out:
        out.write(medians + "\n")
    pp.note(f"l6 control(lazpy.5)={control[0]},{control[1][:12]} forward={forward[0]},{forward[1][:12]} "
            f"lazpy.6 control={new_control[0]},{new_control[1][:12]} back={back[0]},{back[1][:12]} plant={plant}")
    assert forward == control, "a lazpy.5 state loaded on lazpy.6 does not continue as lazpy.5 does"
    assert new_control == control, "lazpy.6 does not continue as lazpy.5 does"
    assert back == control, "a lazpy.6 state loaded on lazpy.5 does not continue as lazpy.5 does"
