# libazahar-py p13-f2 final report (Part F2, steps 1-10)

Branch p13-f2 (worktree .claude/worktrees/p13-f2), commits: 91cf22c (steps 1-6), 9a875df (merge main with F1), 41ad3f1 (regs refuse after a thread switch with no running thread), 647b3ab (livelock fix, see below). Core version stays -lazpy.4, patch 0020 only (no 0021). Not pushed, not merged.

## Result
- Proof `p11_e2e --phase 13` on the dev dylib: "E2E: 31/32 PASS, 1 SKIP, 0 FAIL" (18 bp_it is the known skip). Checks 29-32 PASS (29 "8 w2 lines and the data block equal the unwatched run; 10 stops, one per non-atomic site at its label, 2 atomic (not exact)"; 31 two continues moved on; 32 regs read core 0's thread 3).
- One line of the run is not green: "E2E golden: DIFFERS from tests/data/p13-golden.json in ['watch_r','watch_w']". Cause: the golden holds addr 0x124da8, the merged test app now has the watch target at 0x125dac (layout moved after F1's last test app edit); pc and word are unchanged. Not touched (tests/data is F1's); main loop should re-record the golden (delete it and re-run phase 13 once).
- Gate: `p11_e2e --phase 12`: "E2E: 10/10 PASS"; gate_c: "gate_c: 28 passed, 0 failed"; fast pytest: "1046 passed, 20 skipped, 192 deselected" (exit 0). gate_f2 symbols (dev paths): pass (keyblob fails on any dev core, expected).

## The bug found at step 8 and its fix
First proof run: checks 22, 23, 28, 29 hung (30 s host timeout). Cause (measured with a backtrace and register dump): a CONDITIONAL memory instruction (ldrne at 0x10f500 in hidScanInput) as the first instruction of a block. The pre-access exception was emitted first, so the block was no longer empty, dynarmic's condition handling ends the block at the same location ("we have emitted instructions, make a new block here"), the next block did the same, for ever, with a zero-cycle block (time never advanced). Fix in 0020: the hook marks the snapshot pending when the instruction is conditional (ARM cond not AL/NV, or inside a Thumb IT block) and `IsConditionPassed` emits it only after the condition resolved and passed. Files added to the patch: a32_ir_emitter.h (field lazpy_pending_pre), conditional_state.cpp, a32_translate_impl.cpp.
Second change in the same commit: the pre-access exception no longer syncs the cycle counters in the arm64 emitter (and the x64 emitter, written the same way but NOT built or run here: PC-only, F3): each callback would credit a few ticks that the timer's clock scale truncates to 0 and a tight loop of such blocks never ends the slice. Third: three exception kinds (plain, atomic, ext) so the handler does not re-read code and copies ext regs only for coprocessor/ASIMD transfers.
Patch applies fuzz 0 on tarball + 0000-0019 and every touched file equals the dev tree (cmp). Dev tree left with 0000-0020 applied as built (runs/p9/devcore-mac, dylib is the final good build).

## Planted faults (each built, run, reverted, rebuilt; all RED)
- P1 AfterRun skips the restore (regs not put back): check 29 FAIL "GuestError: Fatal Error encountered (14): Thread: testapp-main" (the guest crashes on the unrestored registers; the stop lines are not reached).
- P2 mute off + S2 guard reverted + stop_core reset removed: 29 FAIL "41 stops and still going (livelock); last pc 0x1046ec addr 0x137004"; 31 FAIL "continue made no progress: pc 0x101a50, core-1 calls 12"; 32 FAIL "regs tid 4, core 0's current thread is 3".
- P3 arm64 GetSetElimination back on: 29 FAIL "41 stops and still going (livelock); last pc 0x1046ec addr 0x137004" (not the `stale` line the brief expected: the stale value makes the muted re-run stop again at the same stm).
- Atomic plant not run (PC-only, F3).

## Cost (tests/p13_watch_cost.py, 3 reps, Mac load1 10-11, not gated)
exact on: c2b ratio 1.08 (0.145 s vs 0.135 s), s2like 1.38 (0.186 vs 0.135). exact off: c2b 1.17, s2like 1.32. E's earlier numbers (load 68-89, noisy): exact on 1.05 / 1.01, off 1.33 / 1.24. So with the snapshot route the exact route costs about the same as the approximate one in this test app; s2like (many watches) is the dearer set. A real game with many memory instructions per block has not been measured; the snapshot exception sits before every memory instruction while any watch is set, and only then. Guy's call on the cost is still his; no fallback built.

## Also in this lane
S2 (step keeps another core's breakpoint stop), S3 core (regs word 83 = tid; regs/set_reg refuse with -2 after a thread switch left no running thread, as F1 asked: check 13 PASS), N5, N6, README rows 0016-0020.

## Not proven
Everything is an emulator run on the Mac arm64 backend; x64 (PC) is untouched by any run (emitter edit written, never compiled), real hardware has no exact watch at all. Check 18 (bp_it) stays a skip by design. Timings come from one loaded Mac.

## Housekeeping
Run folder MAIN/runs/p13/f2 (logs kept, ~330 MB: cost/pr-*/c4/e2e12 result dirs and live/); base tree, probe dirs, test SD images deleted. Mac lock released. Storage rows are the main loop's.
