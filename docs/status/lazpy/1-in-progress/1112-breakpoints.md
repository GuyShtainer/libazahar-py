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

## Pointers
- docs/research/feature-gap.md (rank 13 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 13 core wave (docs/plans/phase-11.md D1, R1). The JIT hands BKPT only to the GDB stub (arm_dynarmic.cpp:99-106), and ENABLE_GDBSTUB cannot build for libretro (CMakeLists.txt:109-111, :165-179), so a host hook needs a core patch.
- Spike first, two routes: the interpreter (citra_use_cpu_jit=disabled, core_settings.cpp:147) with a per-instruction hook, or a planted BKPT plus instruction cache flush under the JIT. Measure speed and whether a hit stops before the instruction runs. Batched with laz-1111.
