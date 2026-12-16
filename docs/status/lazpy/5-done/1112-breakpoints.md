---
id: laz-1112
title: lazpy
order: 1112
kind: step
parent: laz-1100
page: -
hours: -
---
# Address breakpoints and watchpoints

## What it is
L core: the biggest mGBA debugging feature we lack; costly on a JIT core. (rank 13 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-16 01:17 In progress: breakpoints in the C2a lane (sonnet a070c07076119209b, from main ddb0532), watchpoints in C2b (brief docs/briefs/p13-c2b.md) after C2a merges.
- 2026-12-16 02:18 C2a (sonnet a070c07076119209b, 01:16-02:17, brief docs/briefs/p13-c2a.md, report docs/reviews/p13-c2a-report.md) merged d5f1cc6: core patch 0020 part 1 (lazpy_debug: regs, set_reg, step, break, stop record, continue; dynarmic PreCodeReadHook emission, all-core cache clear). Fresh apply 0000-0021 --fuzz 0 ok; driver runs/p13/c2a/drv.py `DRIVER 12/12 scenarios PASS` (regs_step x3 identical; 16 bps cost 1.05, not gated); `E2E: 10/10 PASS` (phase 12 on the dev core); `gate_c: 28 passed, 0 failed`; fast `1004 passed, 19 skipped`; no serialized debug state. REDs a, b, d, e RED; c (partial invalidation) SURVIVED on arm64 as in S1, PC run in B guards it. Anchors: 5c uses two listed addresses (bp_loop's tst runs 3 times); a guest BKPT is stop_reason 3; bp_target runs once at f=120. Ran with LAZ_ANY_CORE=1 (MAIN's Mac libazhost predates pins.h). Unproven: PC build (B), 5 % cost line, x86 invalidation, IT-block bps. C2b (sonnet a47ee0e7c0f90bf17) launched from d5f1cc6.
- 2026-12-16 03:38 C2b (sonnet a47ee0e7c0f90bf17, 02:18-03:34, brief docs/briefs/p13-c2b.md, report docs/reviews/p13-c2b-report.md) merged (lane 532d701): core patch 0020 part 2 (watch hook, memory fixes, citra_lazpy_exact_watch boot option, save strip) and all export lists at 12 lazpy_ names. Fresh apply 0000-0020 --fuzz 0 clean; dev core `DRIVER 24/24 scenarios PASS`, gate_f2 symbols PASS, `gate_c: 28 passed, 0 failed`, `E2E: 10/10 PASS`, fast 1004 passed + 1 load flake (segv-within-a-second, passes alone, load 170-220), release_check self-test 66/66. REDs: (a2) RED, (b) RED, (c) RED, (d) RED; (a1) SURVIVED (the mapped-page pre-check returns -4 first), (e) SURVIVED (suppress cleared by any core's Run: the test app cannot reach it) - for R. Host and Python sides follow in H and P.
- 2026-12-17 01:04 Closed with phase 13 (laz-1300 Evidence: E2E Mac and PC, full suite green, PC live on protocol 6).

## Pointers
- docs/research/feature-gap.md (rank 13 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 13 core wave (docs/plans/phase-11.md D1, R1). The JIT hands BKPT only to the GDB stub (arm_dynarmic.cpp:99-106), and ENABLE_GDBSTUB cannot build for libretro (CMakeLists.txt:109-111, :165-179), so a host hook needs a core patch.
- Spike first, two routes: the interpreter (citra_use_cpu_jit=disabled, core_settings.cpp:147) with a per-instruction hook, or a planted BKPT plus instruction cache flush under the JIT. Measure speed and whether a hit stops before the instruction runs. Batched with laz-1111.
