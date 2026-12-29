"""The New 3DS's fast mode on the real core (docs/plans/phase-49.md, test M4). The test app asks for it with
osSetSpeedupEnable (fast=1) and works with load=: with speedup=True its busy ticks are a third, also after a state
load; without, nothing changes.

Needs our core lazpy.9 (LAZ_CORE) and the source-built test app in build/."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

import testapp_log
from conftest import _exports, _missing, need_source_app
from libazahar import Emulator

pytestmark = pytest.mark.slow

FRAMES = 60


def _ticks(emu: Any) -> int:
    """The busy ticks of core 0 over the next FRAMES frames."""
    before = emu.busy[0]
    emu.run(FRAMES)
    return emu.busy[0] - before


def test_the_fast_mode_also_after_a_state_load(host_paths: Any, tmp_path: Path) -> None:
    if not _exports(host_paths.core, "lazpy_busy"):
        _missing(host_paths.core, "set LAZ_CORE to a lazpy.9 core", "lazpy_core")
    need_source_app(host_paths.app.with_suffix(".elf"))         # load= and fast= are in the source-built app only
    testapp_log.write_control(tmp_path / "seed", load=200, fast=1)
    with Emulator(host_paths.app, tmp_path / "off", sd_seed=tmp_path / "seed") as emu:
        emu.run(60)
        off = _ticks(emu)
    state = tmp_path / "state"
    with Emulator(host_paths.app, tmp_path / "on", sd_seed=tmp_path / "seed", speedup=True) as emu:
        emu.run(60)
        on = _ticks(emu)
        emu.save_state(state)
        emu.run(10)
        emu.load_state(state)
        loaded = _ticks(emu)
    for found in (on, loaded):
        assert found * 3 == pytest.approx(off, rel=0.05), (off, on, loaded)
