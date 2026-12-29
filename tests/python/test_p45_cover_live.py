"""Which code ran, on the real core (docs/plans/phase-45.md, test R2): the test app's bp hooks, an ARM and a Thumb
function that run once, at its frame 120. One boot: not reached, reached, start again, after a state load.

Needs our core lazpy.9 (LAZ_CORE) and the source-built test app in build/."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

import testapp_log
from conftest import _exports, _missing, need_source_app
from libazahar import Emulator

pytestmark = pytest.mark.slow

HOOKS = {"bp_target", "bp_thumb", "bp_thumb_leaf"}         # ARM, Thumb, Thumb


def test_the_functions_that_ran(host_paths: Any, tmp_path: Path) -> None:
    if not _exports(host_paths.core, "lazpy_cover_watch"):
        _missing(host_paths.core, "set LAZ_CORE to a lazpy.9 core", "lazpy_core")
    elf = need_source_app(host_paths.app.with_suffix(".elf"))
    testapp_log.write_control(tmp_path / "seed", bp=1)
    state = tmp_path / "before"
    with Emulator(host_paths.app, tmp_path / "work", sd_seed=tmp_path / "seed", elf=elf) as emu:
        emu.run(60)                                         # the app's frame counter is well under 120
        emu.save_state(state)
        emu.cover.start()
        emu.run(10)
        early = set(emu.cover.functions())
        assert "main_loop" in early and not early & HOOKS, sorted(early & HOOKS)
        emu.run(90)
        assert HOOKS <= set(emu.cover.functions())
        emu.cover.start()                                   # translated anew: what runs now is noted again
        assert not emu.cover.functions()
        emu.run(10)
        again = set(emu.cover.functions())
        assert "main_loop" in again and not again & HOOKS, sorted(again & HOOKS)
        emu.load_state(state)
        emu.run(100)
        assert HOOKS <= set(emu.cover.functions())
