# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 57, going backwards with ``emu.past`` (C1 and C3 of the plan) on core lazpy.13 and the test app."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

import testapp_log as tl
from conftest import need_source_app
from libazahar import Emulator, Rewind
from libazahar import elf as elfmod

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"
EVERY = 20


def sym(name: str) -> int:
    return elfmod.symbols(need_source_app(ELF))[name].addr & ~1


def boot(host_paths: Any, lazpy_core: Path, folder: Path, frames: int = 115, **control: object) -> Emulator:
    seed = folder / "seed"
    tl.write_control(seed, **control)
    emu = Emulator(host_paths.app, folder / "run", sd_seed=seed, core=lazpy_core, elf=ELF, exact_watch=True, fixed_ids=True,
                   rewind=Rewind(every=EVERY, keep=8, debug=True))
    log = (folder / "run" / "host.log").read_text(errors="replace")
    print(next((line for line in log.splitlines() if "lazpy" in line.lower()), "no version line"))
    emu.run(frames)
    return emu


def value(emu: Emulator, addr: int) -> int:
    return int.from_bytes(emu.memory.read(addr, 4), "little")


def test_c1_last_and_cont(host_paths, lazpy_core, tmp_path: Path) -> None:
    """``g_frame_pub`` is written once a frame; bp_target runs in frame 120 only."""
    pub, target = sym("g_frame_pub"), sym("bp_target")
    with boot(host_paths, lazpy_core, tmp_path, 100, bp=1) as emu:
        emu.run(40)
        now, frame = value(emu, pub), emu.frame_total

        # three stores, newest first: each place holds the value from before that write
        place = emu.past.last(pub, go=False)
        assert (place.reason, place.value) == ("watchpoint", (now - 1).to_bytes(4, "little")), place
        assert place.function == "hooks_frame" or place.function.startswith("hooks_frame"), place
        assert (emu.frame_total, value(emu, pub)) == (frame, now), "a question left the guest elsewhere"
        ran = emu.past.last(target, kind="x", go=False)
        assert ran.reason == "breakpoint" and ran.pc == target and ran.frame < frame - 10, ran

        emu.breakpoints.add(target)
        emu.watchpoints.add(pub, 4, "w")
        first = emu.past.cont()
        assert (first.reason, first.value) == ("watchpoint", (now - 1).to_bytes(4, "little")), first
        assert value(emu, pub) == now - 1 and emu.regs().pc == first.pc
        second = emu.past.cont()                       # the hit we stand at does not count
        assert (second.reason, second.value) == ("watchpoint", (now - 2).to_bytes(4, "little")), second
        emu.watchpoints.remove(pub)
        third = emu.past.cont()
        assert (third.reason, third.pc, third.frame) == ("breakpoint", target, ran.frame), third

        # on again from there: the run stops at the same places a replay goes back to
        oldest = emu.rewind_range[0]
        start = emu.past.cont()
        assert start.reason == "history_start" and emu.frame_total <= oldest + 1, (start, oldest)
        result = emu.run(frame)
        assert result.stopped_by == "breakpoint" and emu.regs().pc == target, result
        emu.breakpoints.remove(target)
        emu.run(frame - emu.frame_total)
        assert value(emu, pub) == now


def test_c1_fault_is_the_instruction(host_paths, lazpy_core, tmp_path: Path) -> None:
    """origin=F writes a bad pointer and stores through it in frame F."""
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=130) as emu:
        emu.run(20)
        emu.run(20)
        frame = emu.frame_total
        found = emu.past.fault()
        assert found.pc_exact and found.function.startswith("origin_use"), found
        assert emu.frame_total == frame
        there = emu.past.fault(go=True)
        assert there == found and emu.frame_total == found.frame - 1, (there, found, emu.frame_total)
        assert (emu.regs().pc, value(emu, sym("origin_ptr"))) == (found.pc, found.addr)     # before the load
        assert emu.run(2).stopped_by == "app_crashed"
