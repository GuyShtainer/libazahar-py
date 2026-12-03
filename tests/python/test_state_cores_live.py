"""S4 (Mac part; docs/reviews/p9-as-built.md): a state written by a lazpy.2 core loads on lazpy.3 and the other way round.

Control: the lazpy.2 core boots the test app, runs 100 frames, saves a state, runs N more frames; its frame count and the
screen digest then are the control. The state boots on the lazpy.3 core and runs N frames: the same frame count and the
same digest. Back: a state written by lazpy.3 boots on lazpy.2 and gives the same again. The plant
(LAZ_TEST_PLANT_RED=1) flips one byte of the lazpy.2-written state 100 bytes before its end (903's refused flip, offset
209948, was 100 bytes before the end of the 210048-byte fixture state), in the part of the file the loader checks (docs/status/lazpy/5-done/903: that flip was refused), so the lazpy.3 load must fail and the test goes RED.
Needs LAZ_CORE (lazpy.3) and LAZ_CORE_OLD (lazpy.2); a state does not carry across systems, so this runs where both cores
are the same system."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Tuple

import pytest

import p9_probe as pp
from libazahar import Emulator, images

pytestmark = pytest.mark.slow

SAVE_AT = 100
AFTER = 120
FLIP_FROM_END = 100             # the refused flip of 903 was at 209948 of 210048 bytes: 100 bytes before the end


def _after(emu: Emulator) -> Tuple[int, str]:
    emu.run(AFTER)
    return emu.frame_total, images.digest(emu.screens())


def _write_state(app: Path, core: Path, folder: Path, state: Path) -> Tuple[int, str]:
    """Boot on ``core``, run, save ``state``, run on: the control (frame count, digest) of that core."""
    with Emulator(app, folder, core=core) as emu:
        emu.run(SAVE_AT)
        emu.save_state(state)
        return _after(emu)


def _load_and_run(app: Path, core: Path, folder: Path, state: Path) -> Tuple[int, str]:
    with Emulator(app, folder, core=core, state=state) as emu:
        return _after(emu)


def test_s4_states_cross_lazpy2_and_lazpy3(lazpy3_core, old_core, host_paths, workdir):
    plant = os.environ.get("LAZ_TEST_PLANT_RED") == "1"
    app = host_paths.app
    for name in ("old-make", "new-load", "new-make", "old-load", "new-control"):
        (workdir / name).mkdir()
    state_old, state_new = workdir / "old-make" / "state", workdir / "new-make" / "state"
    control = _write_state(app, old_core, workdir / "old-make", state_old)
    if plant:
        data = bytearray(state_old.read_bytes())
        data[len(data) - FLIP_FROM_END] ^= 0xFF
        state_old.write_bytes(bytes(data))
    forward = _load_and_run(app, lazpy3_core, workdir / "new-load", state_old)
    new_control = _write_state(app, lazpy3_core, workdir / "new-make", state_new)
    back = _load_and_run(app, old_core, workdir / "old-load", state_new)
    pp.note(f"s4 control(lazpy.2)={control[0]},{control[1][:12]} forward={forward[0]},{forward[1][:12]} "
            f"lazpy.3 control={new_control[0]},{new_control[1][:12]} back={back[0]},{back[1][:12]} plant={plant}")
    assert forward == control, "a lazpy.2 state loaded on lazpy.3 does not continue as lazpy.2 does"
    assert new_control == control, "lazpy.3 (flag off) does not continue as lazpy.2 does"
    assert back == control, "a lazpy.3 state loaded on lazpy.2 does not continue as lazpy.2 does"
