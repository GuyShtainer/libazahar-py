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
from test_live_session_live import cli  # noqa: F401  (the real-core fixture)

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"
EVERY = 20


def sym(name: str) -> int:
    return elfmod.symbols(need_source_app(ELF))[name].addr & ~1


def boot(host_paths: Any, lazpy_core: Path, folder: Path, frames: int = 115, **control: object) -> Emulator:
    need_source_app(ELF)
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


def forward(emu: Emulator, count: int) -> list:
    """The pcs thread 1 comes by in its next ``count`` instructions (a step may run another thread instead)."""
    path: list = []
    for _ in range(20 * count):
        pc = emu.regs(1).pc
        if not path or pc != path[-1]:
            path.append(pc)
        if len(path) > count:
            return path
        if pc == sym("svcSleepThread"):     # nobody runs while it sleeps: a step cannot go on, a run can
            emu.breakpoints.add(pc + 4)
            assert emu.run(2).stopped_by == "breakpoint"
            emu.breakpoints.remove(pc + 4)
        else:
            emu.step(1)
    raise AssertionError(f"thread 1 did not run {count} instructions: {path}")


def back(emu: Emulator, count: int) -> list:
    """The pcs of thread 1 over ``count`` steps back, oldest first, the present last."""
    path = [emu.regs(1).pc]
    for number in range(count):
        place = emu.past.step()
        assert (place.reason, place.thread) == ("step", 1), (number, place)
        path.insert(0, place.pc)
    return path


def test_c3_step_over_a_call_and_a_system_call(host_paths, lazpy_core, tmp_path: Path) -> None:
    """Frame 120: bp_frame calls bp_target, then bp_svc_site (a sleep), bp_thumb and bp_loop."""
    start, end = sym("bp_target"), sym("bp_loop")
    with boot(host_paths, lazpy_core, tmp_path, 100, bp=1) as emu:
        emu.breakpoints.add(start)
        assert emu.run(40).stopped_by == "breakpoint"
        path = forward(emu, 80)
        assert end in path[:-30], path
        there = path[path.index(end) + 30]                  # in bp_loop's loop
        stop_at = path.index(there)                         # its first time, where a run stops
        emu.past.cont()
        emu.breakpoints.remove(start)
        emu.breakpoints.add(there)
        assert emu.run(2).stopped_by == "breakpoint"        # here by a run: the walk has to find its own way back
        emu.breakpoints.remove(there)
        assert stop_at >= 40, (stop_at, path)
        assert back(emu, 40) == path[stop_at - 40:stop_at + 1]


def test_c3_step_into_an_earlier_frame(host_paths, lazpy_core, tmp_path: Path) -> None:
    """The main thread waits for the VBlank before hooks_frame runs: the steps back cross the frame."""
    with boot(host_paths, lazpy_core, tmp_path, 110, bp=1) as emu:
        emu.breakpoints.add(sym("hooks_frame"))
        assert emu.run(5).stopped_by == "breakpoint"
        emu.breakpoints.remove(sym("hooks_frame"))
        frame = emu.frame_total
        steps, place = 0, None
        while place is None or place.frame > frame:
            place = emu.past.step(2000)
            steps += 2000
            assert steps < 100_000, (place, emu.frame_total)
        assert (emu.frame_total, place.thread) == (frame - 1, 1), (emu.frame_total, place)
        walked = back(emu, 40)
        print("C3 earlier frame: after", steps, "steps in frame", place.frame)
        assert forward(emu, 40) == walked


def test_c6_times_cpu_replays_the_same(host_paths, lazpy_core, tmp_path: Path) -> None:
    """rewrite=1 writes its code anew every frame; with times=cpu a wait is fixed when code is translated. Every call
    here checks its replay against the run, guest clock included."""
    need_source_app(ELF)
    seed = tmp_path / "seed"
    tl.write_control(seed, rewrite=1)
    with Emulator(host_paths.app, tmp_path / "run", sd_seed=seed, core=lazpy_core, elf=ELF, fixed_ids=True,
                  times="cpu", rewind=Rewind(every=EVERY, keep=8, debug=True)) as emu:
        emu.run(100)
        for _ in range(6):
            emu.run(10)
        emu.run(5)                                          # a breakpoint set and dropped in the middle of a stretch
        emu.breakpoints.add(sym("origin_use"))
        emu.breakpoints.remove(sym("origin_use"))
        emu.run(5)
        assert emu.past.last("origin_rewrites", go=False).reason == "watchpoint"
        emu.breakpoints.add(sym("origin_frame"))
        assert emu.run(3).stopped_by == "breakpoint"
        emu.breakpoints.remove(sym("origin_frame"))
        assert emu.past.last("origin_rewrites").reason == "watchpoint"
        assert [emu.past.step(n).reason for n in (1, 20, 20)] == ["step"] * 3
        emu.breakpoints.add(sym("origin_use"))              # never runs: back over everything kept
        assert emu.past.cont().reason == "history_start"


def test_c1_live_past_last_cont_and_step(cli, seed) -> None:
    """The same three in a session and on the command line: the answers, the frame the recipe goes back to."""
    app, elf = REPO / "build" / "testapp.3dsx", need_source_app(ELF)
    code, ready, _ = cli("live", "start", "p2", app, "--elf", elf, "--sd-seed", seed(bp=1), "--rewind=20,6,1024",
                         "--past")
    assert code == 0, ready
    try:
        code, stopped, _ = cli("live", "break", "p2", "add", "bp_target")
        code, stopped, _ = cli("live", "do", "p2", "wait 140", "--embed", "none")
        assert code == 0 and stopped["stopped_by"] == "breakpoint", stopped
        code, ran, _ = cli("live", "past", "p2", "last", "g_frame_pub")     # a question
        assert code == 0 and ran["place"]["reason"] == "watchpoint" and ran["place"]["value"], ran
        assert ran["place"]["function"].startswith("hooks_frame"), ran
        code, one, _ = cli("live", "past", "p2", "step", "2")
        assert code == 0 and one["place"]["reason"] == "step" and one["stale"], one
        assert one["place"]["pc"] != stopped["stop"]["pc"] and one["frame"] == one["place"]["segment_frame"] - 1, one
        code, start, _ = cli("live", "past", "p2", "cont")                   # the breakpoint ran once: nothing before
        assert code == 0 and start["place"]["reason"] == "history_start", start
        code, again, _ = cli("live", "continue", "p2", "200")
        assert code == 0 and again["stopped_by"] == "breakpoint" and again["stop"]["pc"] == stopped["stop"]["pc"], again
        assert cli("live", "past", "p2", "last")[0] == 2
        assert cli("live", "past", "p2", "cont", "x")[0] == 2
        assert cli("live", "past", "p2", "step", "1", "w")[0] == 2
    finally:
        assert cli("live", "stop", "p2")[0] == 0
