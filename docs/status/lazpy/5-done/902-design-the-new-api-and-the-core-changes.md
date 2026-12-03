---
id: laz-902
title: lazpy
order: 902
kind: step
parent: laz-900
page: Phase 9: design the new API and the core changes
hours: -
---
# Phase 9: design the new API and the core changes

## What it is
902a: every new call shape with signature, default and errors. 902b: each core question answered with file and line, the export list, the X1 rule and the leak search's first rung.

## Exit gate
902a: every shape has a signature, a default and its errors; the main loop's USING check recorded. 902b: each question answered with `file:line`; the export list complete; the X1 rule and its decision stated. Plan: `docs/plans/phase-9.md:169` (902a) and `docs/plans/phase-9.md:170` (902b).

## Evidence
- 2026-12-03 01:51: lane design9 merged (d5ebedc): 375277f `docs/research/p9-api.md` (902a, public shapes) and
  42f98fc `docs/research/p9-design.md` (902b). X1: rule (b') holds (a hook at the top of `GPU::VBlankCallback`,
  before the first VBlank interrupt, `gpu.cpp:490`; switched by a new export `lazpy_exact_inputs`); no fallback.
  Leak rung 1, ranked: a condition variable destroyed while busy keeps its winpthreads semaphores (libstdc++ ignores
  EBUSY; per-load owners: the Vulkan renderer stack, or the IPC Recorder's `shared_mutex`), then a leaked timer
  queue or UDS queue. Plan anchors off but no decision broken; the plan missed `build-core-win64.sh:182` (a hard
  count of 4 exports).
- 2026-12-03 01:52 (main): the USING check (`docs/USING.md:8-13`) against `libazahar.__all__`: every new name and
  shape is an addition (C1-C9 in p9-api.md section 7); `ImageStats` avoids the taken `Stats`; `NeedsLazpyCore` is
  reused. Main-loop decisions on section 8: keep `--watch-every` (an addition the 4 MiB row area needs); USING
  promises the names listed under `libazahar.images` and `libazahar.elf` in section 20 from 1.4.0; the input
  script stays 7 fields in 1.4.0 (C-stick from Python only).

## Pointers
- Plan section: `docs/plans/phase-9.md:169`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: design (API 902a, core 902b).
