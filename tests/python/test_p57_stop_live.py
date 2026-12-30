# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 57, backwards debugging on the test app (A8 of the plan): the script's own stops, steps and register writes are
repeated, and past.stop() goes back to them one by one."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar import Rewind, StateError
from test_p57_changed_live import boot

pytestmark = pytest.mark.slow


def where(emu) -> tuple:
    regs = emu.regs()
    return emu.frame_total, regs.pc, tuple(regs.r[:4]), emu.memory.u32("origin_rewrites")


def test_a8_stops_steps_and_register_writes_are_repeated(host_paths, lazpy_core: Path, workdir: Path):
    with boot(host_paths, lazpy_core, workdir, {"origin": 200}, rewind=Rewind(every=20, keep=8, debug=True)) as emu:
        emu.run(30)
        emu.breakpoints.add("origin_frame")                         # called once every frame
        seen = []
        assert emu.run(10).stopped_by == "breakpoint"
        emu.set_reg(2, 1)                                           # rewrite=1 from here: the replay must do it too
        emu.step(2)
        seen.append(where(emu))                                     # 0: after a step
        assert emu.run(10).stopped_by == "breakpoint"
        seen.append(where(emu))                                     # 1: a stop
        emu.step(3)
        seen.append(where(emu))                                     # 2: a step
        assert emu.run(10).stopped_by == "breakpoint"
        emu.run(1)
        assert emu.run(10).stopped_by == "breakpoint"
        assert seen[1][3] > 0                                       # the written register changed what the app did

        emu.past.stop()                                             # the stop before the newest one
        emu.past.stop()
        assert where(emu) == seen[2], (where(emu), seen)
        emu.past.stop()
        assert where(emu) == seen[1], (where(emu), seen)
        emu.past.stop()
        assert where(emu) == seen[0], (where(emu), seen)
        with pytest.raises(StateError, match=r"stop\(9\): you have \d+ stops or steps before this place"):
            emu.past.stop(9)
        assert emu.run(10).stopped_by == "breakpoint"
        assert where(emu) == seen[1], (where(emu), seen)
