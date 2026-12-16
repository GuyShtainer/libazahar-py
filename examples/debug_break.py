"""Stop the test app at a breakpoint and on a write watch (our core only). Run: python examples/debug_break.py"""
import shutil
import sys
from pathlib import Path

from libazahar import Emulator, NeedsLazpyCore

APP, ELF, WORK = "build/testapp.3dsx", "build/testapp.elf", Path("runs/debug_break")


def run_to_stop(emu, calls=40):
    """Run 10 frames at a time until the core reports a debug stop; exit with one line when none comes."""
    for _ in range(calls):
        result = emu.run(10)
        if result.stop is not None:
            return result
    sys.exit(f"debug_break failed: no stop in {calls * 10} frames")


def main():
    shutil.rmtree(WORK, ignore_errors=True)
    control = WORK / "seed/testapp/control.txt"            # the test app's hooks: bp=1 calls bp_target, watch=1 stores watch_word
    control.parent.mkdir(parents=True)
    control.write_text("bp=1\nwatch=1\n")
    with Emulator(APP, WORK / "run", sd_seed=WORK / "seed", elf=ELF, exact_watch=True) as emu:
        emu.breakpoints.add("bp_target")                   # an ELF symbol, or a plain address
        hit = run_to_stop(emu)
        regs = emu.regs()                                  # the stopped thread's registers
        print(f"stopped by {hit.stopped_by}: pc={regs.pc:#x} r0={regs.r[0]}")
        if hit.stopped_by != "breakpoint" or regs.pc != emu.symbols["bp_target"].addr:
            sys.exit(f"debug_break failed: stop {hit.stop}")
        stepped = emu.step(1)                              # one guest instruction, past the breakpoint
        moved = emu.regs().pc
        print(f"after step(1): reason={stepped.reason} pc={moved:#x}")
        if moved == regs.pc:
            sys.exit("debug_break failed: the pc did not move")
        emu.breakpoints.remove("bp_target")
        emu.watchpoints.add("watch_word", 4, "w")          # a write watch on 4 bytes
        hit = run_to_stop(emu)
        stop = hit.stop
        print(f"stopped by {hit.stopped_by}: addr={stop.addr:#x} value={stop.value:#x} size={stop.size} "
              f"pc={stop.pc:#x} pc_exact={stop.pc_exact}")
        if hit.stopped_by != "watchpoint" or stop.addr != emu.symbols["watch_word"].addr or not stop.pc_exact:
            sys.exit(f"debug_break failed: stop {stop}")
        emu.watchpoints.clear()
        frames = emu.run(30).frames                        # a plain run carries on past the stop
        if frames != 30:
            sys.exit(f"debug_break failed: only {frames} of 30 frames ran")
    print("debug_break ok")


try:
    main()
except NeedsLazpyCore:
    print("needs our core: see README, Two cores")
    sys.exit(3)
