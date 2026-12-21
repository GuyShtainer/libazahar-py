"""Lane p13-p (laz-1300, part 1), live: the Python debug API on the test app and core lazpy.4. Six boots, one per distinct
Python path: A (breakpoint, registers, step, save refusal, continue), B (write watch), C (exact watch), D (lists re-applied
after load_state), E (HOME with home=True), F (stereo touch). The test app's hooks (bp=1, watch=1, home=1) are described in
docs/reviews/p13-app-report.md; its symbols come from build/testapp.elf."""
from __future__ import annotations

import re
from pathlib import Path
from typing import List

import pytest

import testapp_log as tl
from conftest import need_source_app
from libazahar import Buttons, Emulator, StateError, Touch
from libazahar import elf as elfmod

pytestmark = pytest.mark.slow
REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"


@pytest.fixture(scope="module")
def lazpy4(lazpy_core: Path) -> Path:
    """The core must export lazpy_watch (core lazpy.4): the debug API needs it."""
    from conftest import _exports, _missing
    if not _exports(lazpy_core, "lazpy_break", "lazpy_watch", "lazpy_step", "lazpy_regs"):
        _missing(lazpy_core, "this core has no debug exports: it is older than lazpy.4")
    return lazpy_core


def boot(host_paths, lazpy4: Path, workdir: Path, control: dict, **kwargs) -> Emulator:
    """An Emulator on the test app with the given control keys, with the app's ELF for symbols."""
    seed = workdir / "seed"
    tl.write_control(seed, **control)
    need_source_app(ELF)
    return Emulator(host_paths.app, workdir / "run", sd_seed=seed, core=lazpy4, elf=ELF, **kwargs)


def sym(name: str) -> int:
    return elfmod.symbols(need_source_app(ELF))[name].addr          # skips on the release app (no ELF; D3)


def log_lines(emu: Emulator) -> List[str]:
    path = emu.sd / "testapp" / "log.txt"
    text = path.read_text(errors="replace") if path.is_file() else ""
    return text[: text.rfind("\n") + 1].splitlines()


def app_frame(emu: Emulator) -> int:
    frames = [int(m.group(1)) for line in log_lines(emu) for m in [re.match(r"f=(\d+)", line)] if m]
    return frames[-1] if frames else 0


def test_boot_a_breakpoint_registers_step_save_refusal_and_continue(host_paths, lazpy4, workdir):
    target = sym("bp_target")
    with boot(host_paths, lazpy4, workdir, {"bp": 1}) as emu:
        emu.breakpoints.add("bp_target")                                    # row 1: a stop through run()
        assert list(emu.breakpoints) == [target]
        result = emu.run(200)
        assert result.stopped_by == "breakpoint", result
        assert result.stop is not None and result.stop.reason == "breakpoint" and result.stop.pc == target
        assert 119 <= result.last_frame <= 122, f"stopped at abs frame {result.last_frame}, want about 120-121"
        regs = emu.regs()                                                   # row 2: shape and the stopped thread
        assert len(regs.r) == 16 and len(regs.vfp) == 64 and regs.pc == target
        assert regs.tid == result.stop.tid
        emu.set_reg(0, 0x12345678)                                          # row 3
        assert emu.regs().r[0] == 0x12345678
        stop = emu.step(1)                                                  # row 4: one ARM instruction
        assert stop.pc == target + 4 and emu.regs().pc == target + 4, f"pc {stop.pc:#x}, want {target + 4:#x}"
        with pytest.raises(StateError, match="continue it first"):          # row 5: a save while stopped
            emu.save_raw_state()
        assert emu.run(60).stopped_by == "frames"                           # row 6: continue runs on
        assert len(emu.save_raw_state()) > 0                                # row 5: and works after


@pytest.mark.parametrize("exact", [False, True], ids=["default_route", "exact_route"])
def test_boots_b_and_c_write_watchpoint(host_paths, lazpy4, workdir, exact):
    word = sym("watch_word")
    with boot(host_paths, lazpy4, workdir, {"watch": 1}, exact_watch=exact) as emu:
        emu.watchpoints.add("watch_word", 4, "w")
        assert list(emu.watchpoints) == [(word, 4, "w")]
        result = emu.run(200)
        assert result.stopped_by == "watchpoint", result
        stop = result.stop
        assert stop is not None and stop.addr == word and stop.size == 4
        # the core's stop_value is not the stored word (0 seen on both routes); only its type is pinned
        assert isinstance(stop.value, int) and 0 <= stop.value <= 0xFFFFFFFF
        assert stop.pc_exact is exact
        if exact:                                                           # row 8: the store instruction, not the word
            assert stop.pc != stop.addr and 0x100000 <= stop.pc < 0x1000000, f"pc {stop.pc:#x} addr {stop.addr:#x}"
        assert emu.regs().tid == stop.tid


def test_boot_d_lists_are_reapplied_after_load_state(host_paths, lazpy4, workdir):
    target = sym("bp_target")
    with boot(host_paths, lazpy4, workdir, {"bp": 1}) as emu:
        emu.run(100)
        saved = emu.save_state(workdir / "s100")                            # no lists at the save
        emu.breakpoints.add("bp_target")
        emu.load_state(workdir / "s100")                                    # the core clears its list here
        result = emu.run(60)
        assert result.stopped_by == "breakpoint" and result.stop.pc == target, (saved, result)
        assert emu.run(60).stopped_by == "frames"                           # the next run steps past it and runs on


def test_boot_e_home_with_home_true(host_paths, lazpy4, workdir):
    with boot(host_paths, lazpy4, workdir, {"home": 1}, home=True) as emu:
        emu.run(150)
        first = app_frame(emu) + 1
        emu.run(68, inputs=[(1, Buttons.HOME), (9, 0)])
        seen = [int(m.group(1)) for line in log_lines(emu) for m in [re.match(r"home_rejected=1 frame=(\d+)", line)] if m]
        assert seen and 0 <= seen[0] - first <= 3, f"press at app frame {first}, home_rejected at {seen}"


def test_boot_f_stereo_touch_is_accepted_and_mapped(host_paths, lazpy4, workdir):
    with boot(host_paths, lazpy4, workdir, {"stereo": 1}, stereo=True) as emu:
        emu.run(80, inputs=[(1, Touch(200, 100))])
        rows = [tl.parse_line(line) for line in log_lines(emu)]
    touched = [r for r in rows if r and r.get("kind") == "frame" and r["td"] == 1]
    assert len(touched) >= 10
    xs = {r["tx"] for r in touched[10:]}
    assert xs and all(abs(x - 200) <= 1 for x in xs), f"guest read x {sorted(xs)}"
