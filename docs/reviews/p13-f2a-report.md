# p13-f2 report (part 1 of 2: steps 1-6, waiting on F1)

Verdict: steps 1-6 done and committed (lane p13-f2, commit 91cf22c). Steps 7-10 (merge main after F1, test app, proof, plants, cost, gate) NOT run: F1 is not an ancestor of main yet.

## What changed (all in 0020, no 0021, core version stays -lazpy.4)
- arm64 a32_address_space.cpp: A32GetSetElimination skipped when check_halt_on_memory_access (0BSD note added).
- lazpy_debug.h: MemClass(thumb, word) (0 none, 1 memory, 2 atomic) with the brief's masks, plus 0xF4xxxxxx (ASIMD VLDn/VSTn, over-inclusive, writeback forms); Snap {valid, atomic, pc, seq, cpsr, gpr[16], ext[64]} x 4 cores; State gains resume_from_watch, mute, mute_core, hit_exact, hit_seq, snap_seq, snap[]; suppress/sup_* removed; inline AfterRun removed (now a static LazpyAfterRun in arm_dynarmic.cpp).
- config.h Exception::LazpyPreAccess; a32_translate_impl.cpp LazpyEmitPreAccess (ExceptionRaised, no terminal).
- arm_dynarmic.cpp: PreCodeReadHook (bp first, else snapshot request when g_exact_watch && nw>0 && MemClass != 0); ExceptionRaised case fills snap[core] (atomic recomputed from the code word + CPSR T); CallSVC clears snap valid; LazpyAfterRun restores r0-r15 (r15=P), ext regs, CPSR when valid && seq==hit_seq && pc==P, reports pc_exact 1, arms resume_from_watch + mute_core, invalidates snapshot; else pc_exact 0 and LOG_ERROR "lazpy: unsnapped exact watch hit".
- lazpy_debug.cpp: WatchHook mute check, exact halt only with a valid non-atomic snapshot (else UserDefined1), records hit_seq; WatchAdd/WatchDel call ClearCaches when exact; ResumeFromBreakpoint handles bp or watch resume (mute around the one StepOnce); lazpy_step first step consumes a pending watch resume muted; lazpy_stop no longer arms suppression.
- S2: lazpy_step writes resume_from_bp/stop_tid/stop_core only when !g.stopped after the loop; stop_tid = out[7] (new thread after a thread_switch).
- S3 core: lazpy_regs writes the tid into out[83] (buffer now 84 words; the host/python side that sizes the buffer is F1's, it must allocate 84 or the core overflows by one word); retro_run resets stop_core=-1, stop_tid=0 when a run ends with no stop.
- N5: OnReload calls SetWatchPagesStripped(true) before g = State{}. N6: WriteExclusive watch hooks fire only when the CAS succeeded (rasterizer-watch case now computes the CAS first).
- core/README.md: rows 0016-0019 added, 0020 row pulled into the table and updated.

## Step 3 answer
arm64 EmitA32CheckMemoryAbort (emit_arm64_a32.cpp:166-178, called through emit_check_memory_abort from emit_arm64_memory.cpp:438/482/567/621) tests only `HaltReason::MemoryAbort` (TST Xhalt with the MemoryAbort bit), as x64 does. So the approximate UserDefined1 halt does not return mid-instruction. No stop needed. Mid-block ExceptionRaised is supported on both backends (x64 EmitA32ExceptionRaised, arm64 same, no terminal needed); the build compiled and linked.

## Builds and checks
- Incremental build b1 (dev tree, under the Mac lock): 69 s (the brief's ~17 min did not apply; only dynarmic frontend, arm64 address space and core TUs rebuilt), rc 0. Log runs/p13/f2/b1.log.
- Regenerated 0020 from the dev tree with runs/p13/f2/genpatch.sh (base = tarball + 0000-0019; the script first reproduced the old 0020 exactly). Fresh-tree apply of 0000-0019 (base) + 0020 with --fuzz 0: no failures, every touched file cmp-equal to the dev tree.
- gate_f2 --only symbols with dev paths: `PASS symbols.ours the 25 retro_* names plus the 12 lazpy_* names`, `PASS symbols.stock exactly the 25 retro_* names`, `gate_f2: 0 FAIL, gate_c.failed 0`. (Default `--only keyblob,symbols` still fails keyblob on any dev core, as C2b recorded.)
- No behaviour test has run yet: nothing proves the snapshot/restore on arm64 until F1's check 29 exists.

## State left
- Dev tree runs/p9/devcore-mac: 0000-0020 applied as built (0020 = the new one), dev dylib built 2026-12-16 23:04. Mac lock released.
- runs/p13/f2/: base/ (a full pre-0020 source tree, needed by genpatch.sh for any plant/regen; delete at the end of F2), scripts build.sh, genpatch.sh, gate_sym.sh, logs. fresh/ already deleted. No storage rows written (main loop's).
- Not run: steps 7-10 (proof, plants P1-P3, cost, gate 12/gate_c/pytest). Not built: the "attribution only" fallback.
- Untouched: F1's files, MAIN.

Resume: main loop SendMessage after merging F1; then `git merge main` in the lane, build testapp, steps 8-10.
