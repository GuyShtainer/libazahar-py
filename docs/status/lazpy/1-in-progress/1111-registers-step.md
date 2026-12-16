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

- 2026-12-16 01:36 C2a lane p13-c2a started: core patch 0020 (core/patches/0020-lazpy-debug.patch: registers, step, breakpoints, continue, stop record); builds in the dev tree, driver runs/p13/c2a/drv.py; gate and REDs follow in this lane.
- 2026-12-16 02:16 C2a gate green on the Mac (lane p13-c2a): driver 12/12 (regs, step, 5 continues, core 1, removal no hang, reset, unread, guest BKPT kept, interpreter, cost 1.05), fresh tree 0000-0021 --fuzz 0, p11_e2e phase 12 10/10, gate_c 28 passed, fast suite 1004 passed; REDs a,b,d,e red, c survives on arm64 (as S1). Report /tmp/libazahar-py-p13-c2a-report.md. Item stays in progress until C2b and the PC build (step B).

## Pointers
- docs/research/feature-gap.md (rank 12 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 13 core wave (docs/plans/phase-11.md D1, section 10). It needs a core patch: patch 0009 copies only thread pc/lr/sp/cpsr, not the live CPU context, and single step needs the CPU loop to stop after one instruction under the JIT.
- Batched with laz-1112 and the gyro scale pin so the core rebuild (Mac and PC), state compatibility check and release audit are paid once. A spike (risk R1 of the phase 11 plan) comes first.
