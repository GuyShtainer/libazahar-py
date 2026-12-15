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

## Pointers
- docs/research/feature-gap.md (rank 12 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 13 core wave (docs/plans/phase-11.md D1, section 10). It needs a core patch: patch 0009 copies only thread pc/lr/sp/cpsr, not the live CPU context, and single step needs the CPU loop to stop after one instruction under the JIT.
- Batched with laz-1112 and the gyro scale pin so the core rebuild (Mac and PC), state compatibility check and release audit are paid once. A spike (risk R1 of the phase 11 plan) comes first.
