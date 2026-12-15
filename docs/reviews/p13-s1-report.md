# p13-s1 report (spike S1: breakpoints, continue, step, registers; Azahar libretro core, Mac arm64 JIT)

VERDICT: SHIP route (a). The Dynarmic PreCodeReadHook stops BEFORE the instruction on arm64. No drop rule (b/c) needed.
Patch: runs/p13/s1/s1.patch (419 lines, includes new src/core/lazpy_debug.h). Raw results: runs/p13/s1/*.jsonl.

## Design that worked
- PreCodeReadHook override in arm_dynarmic.cpp: hook-listed pc -> LazpyEmitBreakpoint(ir, pc) emits UpdateUpperLocationDescriptor, BranchWritePC(pc), ExceptionRaised(Breakpoint), SetTerm(CheckHalt{ReturnToDispatch}); skipped when SingleStepping.
- ExceptionRaised Breakpoint case: SetPC(pc), fill stop record, PrepareReschedule (halts JIT). retro_run returns early on a stop; RunLoop per-core loop breaks on stopped.
- Step: the un-ifdef'd GDB-stub branch of ExecuteCore (core.Step() inside RunLoop, so timing + Reschedule stay upstream). Continue from a bp does one step first (resume_from_bp).
- Every bp add/delete does ClearInstructionCache on all cores.
- Registers: r0-r15, cpsr, 64 VFP words, fpscr, fpexc (83 u32) via ThreadContext.
- Exports: lazpy_debug_mode/break/stop/step/regs/set_reg/debug_pick (in libretro.osx.def).

## Measurements (main scenario, 11 checks, 3 runs: main-run1..3.jsonl, all true each run)
- stop before instruction, ARM mid-block (0x100158): r1 == memory value (not executed); step -> pc+4, r1+1; continue stops again, var +1: PASS x3
- Thumb mid-block: T bit 1, step +2: PASS x3
- cond-fail ARM: stops on bp pc, step -> pc+4, r1 unchanged: PASS x3
- block start (arm_fn): stop, step, continue: PASS x3
- remove bp after block-start hit: progress 5 in 5 frames: PASS x3
- IT block: second slot ITSTATE 0x6 step +2; first slot ITSTATE 0x3: PASS (real ARM11 is armv6k, no Thumb-2, so IT never occurs on a real 3DS; asm needed -Wa,-march=armv7-a)
- loop: 5 hits in 5 continues, counter +1 each ([46..50]): PASS x3
- step over bp: PASS
- step over svcSleepThread: reason-10 thread_switch record (tid 0 -> 1); 600 frames render after (delta 600): PASS x3
- interpreter (citra_use_cpu_jit=disabled): step works (3 steps, pc advances), breakpoint never fires (translate hook not run): PASS / as documented. Interpreter breakpoints need a separate path or AZH_E_UNSUPPORTED.

## REDs
- RED (b) raw Step() without scheduler route: RED (caught). Thread-switch check fails (reason 0), frames still progress.
- RED (a) InvalidateCacheRange(bp,4) instead of full clear on removal: SURVIVED on arm64. remove-after-block-start-hit did not hang (5 s child watchdog), tried with the add by full clear + delete by range, with and without another bp listed (nbp>0), and with nbp==0. The plan's B1 hang came from x64 code reading; arm64 evicts the zero-length block anyway (likely relink in InvalidateBasicBlocks). Keep the full clear anyway (safe, cost shown below); do not rely on RED (a) as a guard for arm64.

## Cost (interleaved, median of 5 reps, 1500 frames, Mac load 80-300)
- 16 bps set vs 0 bps: ratio 1.11
- 16 adds in a loop (each add = full cache clear, 100 frames between) vs 0 bps same frames: ratio 1.06
- Noisy (per-rep spread +-40%); the cost is within noise. Frames are ~0.2 ms-2 ms at this app.

## Anchors corrected / plan deviations for C2a
- All plan anchors held (config.h:68-72, translate_arm.cpp:33, translate_thumb.cpp:114, arm64 a32_address_space.cpp:419-421, arm_dynarmic.cpp :100/:316/:322, core.cpp :93/:110/:236/:286/:353/:544/:562, retro_run :236/:306).
- CORRECTION: Dynarmic internal headers (a32_ir_emitter.h) are NOT usable from arm_dynarmic.cpp: mcl/stdint.hpp is not on the citra_core include path. The emitter must live in the dynarmic target (I appended LazpyEmitBreakpoint to a32_translate_impl.cpp, with a forward declaration in arm_dynarmic.cpp) or an mcl include path must be added to citra_core.
- CORRECTION: the plan expected zero-length stale block to hang on range invalidation; not on arm64 (RED a survived).
- Genuine guest BKPT at an unlisted pc while nbp>0 is swallowed as a stale hit; C2a should use a distinct marker/check.
- lazpy_stop reads and clears the stop; retro_run with an unread stop returns at once.
- Unit addresses must be full (base 0x100000); a driver bug cost one cycle.
- The "incremental" rebuild of the dev tree was a FULL rebuild (~16.7 min, all externals) at first; the revert rebuild afterwards was short. Budget for it.

## State left
- Dev tree runs/p9/devcore-mac source reverted (cmp identical to originals, lazpy_debug.h deleted), rebuilt once (build-revert.log rc=0, no lazpy_break export). Clean for S2.
- Scratch worktree .claude/worktrees/p13-s1 removed; SD/work dirs w-* deleted (were 12 GB); runs/p13/s1 now 1.1 MB. Mac lock released.
- Not done: no docs/storage/in-use.tsv row for the p13-s1 worktree (main read-only for me; runs/p13 already has a row). The worktree is gone, so none needed. Nothing committed anywhere. Driver code (p13s1/drv.py) died with the worktree; the scenarios are described above and results kept in jsonl.
- Test app source/binary kept in runs/p13/s1/app (sbp.c, sbp.S, sbp.3dsx).
