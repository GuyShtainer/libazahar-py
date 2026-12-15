---
id: laz-1300
title: lazpy
order: 1300
kind: phase
page: Core wave: HOME button, CPU registers and single step, breakpoints and watchpoints, pinned gyro scale, all needing patches to the Azahar core
hours: phase-13
---
# Phase 13: core wave (HOME, registers and step, breakpoints, gyro pin)

## What it is
The last deferred items, each needing a patch to the Azahar libretro core and a core rebuild on the Mac and the PC:
HOME button (laz-1108, parked from phase 12), CPU registers and single step (laz-1111), breakpoints and watchpoints
(laz-1112), pinned gyro scale (laz-1115), plus phase 12's left-overs for the core (a larger mic read size, the
stereo touch fix). Guy 2026-12-15 22:49 (via the 3DP goodnight round), to "start phase 13 once phase 12 closes":
"Yes, all four (Recommended)".

## Exit gate
docs/plans/phase-13.md section 1, once written and revised.

## Evidence
- 2026-12-15 22:57 item filed; opus planner launched (a502e78e39672e419) while phase 12 lanes run, plan to /tmp/libazahar-py-phase-13-plan.md (plan only, nothing built before the revision).
- 2026-12-15 23:09 Plan Rev 0 in docs/plans/phase-13.md (planner a502e78e39672e419, 22:58-23:09; 364 lines): ABI 10, live protocol 6, core lazpy.4; M0 dev core tree, spikes S1-S3 (breakpoints/step/registers, watchpoints, HOME), L0 app hooks, C1 core patches 0016-0019+0021, C2 patch 0020 debug, B one rebuild per machine, H, P, LV, E, R, F, D1-D3; ~18 agent h + 5.5 main h. Desk check: breakpoints via dynarmic PreCodeReadHook look feasible (GDB stub is a fatal error for libretro, CMakeLists.txt:108-111); watchpoints via RegisterWatchpoint plus two upstream bug fixes; HOME needs a fake round trip (applet_manager.cpp:1745, :1609-1627). Opus review launched (a23250e8be1058a43).
- 2026-12-15 23:23 Plan review (a23250e8be1058a43, 23:09-23:22): APPROVE WITH CHANGES, 4 blockers (B1 breakpoint at a block's first instruction never evicted: JIT loops forever on removal, clear the cache on every change; B2 continue re-hits: step then run; B3 Step() skips the scheduler: use the gdb_single_step route; B4 HOME round trip belongs in JumpToHomeMenu), 8 majors, 14 minors; base holds (PreCodeReadHook in the frontend, no fastmem, both watchpoint bugs real, one rebuild safe, PC recipe real); ~27 h. docs/reviews/phase-13-plan-review.md. Rev 1 by the planner (a502e78e39672e419, resumed).
- 2026-12-15 23:27 Plan Rev 1 (planner, 23:24-23:27; 433 lines, Rev 1 changes table, all 26 findings taken) is the green light: ABI 10, protocol 6, lanes M0, S1-S3, L0, C1, C2a, C2b, B, H, P, LV, E, R, F, D1-D3; 20.25 agent h + 6 main h. M0: the phase 9 dev tree runs/p9/devcore-mac is reused in place (core/ identical to main, full build of 2026-12-03 present; CMake paths are absolute so it is not moved), saving the 27-min build. tests/data/p12-golden.json does not exist yet: C1 waits for phase 12 E. Briefs docs/briefs/p13-s1.md, p13-L0.md.
- 2026-12-16 00:06 S1 breakpoints/step/registers spike (lane aa94682aa987de42f, report docs/reviews/p13-s1-report.md, patch runs/p13/s1/s1.patch): SHIP route (a), PreCodeReadHook stops before the instruction on arm64; 11 checks x3 runs all true; interpreter: step works, breakpoints never fire (D1 night default AZH_E_UNSUPPORTED holds); RED (b) raw Step() caught; RED (a) InvalidateCacheRange SURVIVED on arm64 (full clear kept); cost 16 bps 1.11x, 16 adds 1.06x (noise, load 80-300). C2a notes: emitter in the dynarmic target, distinct marker for guest BKPT, lazpy_stop read-and-clear, dev build ~17 min.
- 2026-12-16 00:08 L0 test app hooks (lane a7c0bd039982f9304, report docs/reviews/p13-app-report.md, branch p13-app 997f230 8480a8a): home=1|2, bp=1|2 (core-1 thread, SVC site), watch=1; `make testapp` rc 0, "host_test ok", fast "864 passed, 19 skipped, 169 deselected"; RED inlined bp_target caught by test_p13_app_symbols.py. Thumb leaf uses BL + conditional branch (ARMv6K has no IT). Emulator gate (golden on lazpy.3, hook lines) on the PC before merge.
- 2026-12-16 00:32 Spike S2 watchpoints (a6c7761f54d29b4ad, 00:07-00:32, report docs/reviews/p13-s2-report.md, patch runs/p13/s2/s2.patch): SHIP (a) exact stop, option off by default. Route (a) stops at the accessing pc in the same frame (write/read, heap/stack/.data/.bss, byte stores); (b) 0-1 frames late, pc inexact. HLE GetPointer fix needed (returns null on watched pages); RegisterWatchpoint :458 loops forever on an unmapped page. RED: suppress flag off re-hits forever (rc 137). Cost: 4 watches on hot pages ~11x (a) / 10.7x (b), 0 watches with the option on ~free, cold pages free. FAIL: a save with watches is not byte-identical (+3281 bytes with 4; +3 after add and clear; +4 stripped), cause unlocated: C2b finds it or the claim narrows. C2b changes: suppress keyed on addr/kind/core cleared when that core's Run returns; stop-break in RunLoop and retro_run; page check before RegisterWatchpoint; drop spike exports lazpy_watch_red/strip. Dev tree reverted (cmp clean) and rebuilt.
- 2026-12-16 00:35 L0 merged cbe6cbd (lane a7c0bd039982f9304, follow-up 00:06-00:33, report docs/reviews/p13-app-report.md): the PC hook-line failures were stale test-app objects, no source change; clean rebuild gives tests/python/test_p13_app_live.py `5 passed` on the Mac lazpy.3 core. Main: tests/data/p12-golden.json set to the re-recorded golden, test app rebuilt clean (rm testapp/build), D1 gate running (runs/p13/d1). S3 launched (a18880a02c608cfbb, brief docs/briefs/p13-s3.md).
- 2026-12-16 00:47 Spike S3 HOME (a18880a02c608cfbb, 00:35-00:44, report docs/reviews/p13-s3-report.md, patch runs/p13/s3/s3.patch): SHIP. home=1 option on: home_rejected=1 at f=151 and 219, APT stays Application; home=2: suspend then restore per press, frame counter +60 after the second; option off: no suspend, id 14 swaps screens. D5 correction: IsRegistered(HomeMenu) true when on (libctru polls it after Prepare; else hang). C1: that line, register citra_lazpy_home, let id 14 through host/input.c, touch sources after cp -p revert, drop LOG_CRITICAL lines. Plan exit lines 3, 5, 6, 6b got Rev 1.1 notes (6b NIGHT DECISION: C2b finds the save residue, else 6b narrows; flip = keep byte identity as a blocker). Golden: the clean test-app rebuild moved f=1 s= 4764777 -> 4764812 (the only diff); re-recorded on the PC (record 1 passed, two compares passed), copied to p11- and p12-golden.json. PC: hooks.py all cases right on the clean build, test_p13_app_live.py 5 passed twice (runs/p13/l0pc/run5.log). Mac D1: fast 941 passed; golden failed on the same tick before the re-record; rerun running.
- 2026-12-16 00:48 Mac D1 rerun after the golden re-record (runs/p13/d1/gate2.log, load 40-59): golden + p13 app live + p12 app `26 passed`, `E2E: 10/10 PASS`. M0: p12-golden.json holds check 8's mic-off run, so D7 goes unconditional (night default as planned). C1 launched (a77fa36d337a6aada, brief docs/briefs/p13-c1.md); 1108 and 1115 moved to in progress.

## Pointers
- Phase 12 notes for phase 13: docs/plans/phase-12.md section 11 (:466)
- Items: docs/status/lazpy/4-not-started/1108-home-button.md, 1111-registers-step.md, 1112-breakpoints.md, 1115-gyro-scale-pin.md

## Lessons and notes
- The core's fast mode gives breakpoints only to a debugger part that may not build into the libretro core (1112 risk, noted 2026-12-15).
