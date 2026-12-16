---
id: laz-1111
title: lazpy
order: 1111
kind: step
parent: laz-1100
page: -
hours: -
---
# Full registers (r0-r12) and single step

## What it is
M core: extend patch 0009; mGBA-level debugging; needed before breakpoints. (rank 12 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-16 01:17 In progress: C2a lane (sonnet a070c07076119209b, brief docs/briefs/p13-c2a.md) started from main ddb0532.
- 2026-12-16 02:18 C2a (sonnet a070c07076119209b, 01:16-02:17, brief docs/briefs/p13-c2a.md, report docs/reviews/p13-c2a-report.md) merged d5f1cc6: core patch 0020 part 1 (lazpy_debug: regs, set_reg, step, break, stop record, continue; dynarmic PreCodeReadHook emission, all-core cache clear). Fresh apply 0000-0021 --fuzz 0 ok; driver runs/p13/c2a/drv.py `DRIVER 12/12 scenarios PASS` (regs_step x3 identical; 16 bps cost 1.05, not gated); `E2E: 10/10 PASS` (phase 12 on the dev core); `gate_c: 28 passed, 0 failed`; fast `1004 passed, 19 skipped`; no serialized debug state. REDs a, b, d, e RED; c (partial invalidation) SURVIVED on arm64 as in S1, PC run in B guards it. Anchors: 5c uses two listed addresses (bp_loop's tst runs 3 times); a guest BKPT is stop_reason 3; bp_target runs once at f=120. Ran with LAZ_ANY_CORE=1 (MAIN's Mac libazhost predates pins.h). Unproven: PC build (B), 5 % cost line, x86 invalidation, IT-block bps. C2b (sonnet a47ee0e7c0f90bf17) launched from d5f1cc6.
- 2026-12-17 01:04 Closed with phase 13 (laz-1300 Evidence: E2E Mac and PC, full suite green, PC live on protocol 6).

## Pointers
- docs/research/feature-gap.md (rank 12 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 13 core wave (docs/plans/phase-11.md D1, section 10). It needs a core patch: patch 0009 copies only thread pc/lr/sp/cpsr, not the live CPU context, and single step needs the CPU loop to stop after one instruction under the JIT.
- Batched with laz-1112 and the gyro scale pin so the core rebuild (Mac and PC), state compatibility check and release audit are paid once. A spike (risk R1 of the phase 11 plan) comes first.
