---
id: laz-1100
title: lazpy
order: 1100
kind: phase
page: Feature parity: everything libmgba-py has, plus the 3DS extras (memory search, reset, motion, mic, 3D eye, HOME, keyboard)
hours: phase-11
---
# Phase 11: feature parity with libmgba-py and the 3DS extras

## What it is
The gaps found by the feature inventory (docs/research/feature-gap.md, laz-1010): 132 features, 58 have, 25 partial,
43 missing, 4 not possible on this core. Ranks 2-15 are the steps below (rank 1, live memory, is laz-1008 in phase 10).
After them, in order: camera still image, local wireless between copies, GDB stub, .ctm movies (laz-833), NFC/amiibo,
disassembly helper, IPC log.

## Exit gate
An opus plan and one review loop pick and order the steps; each step's gate is set in that plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (Guy's ask 2026-12-15, laz-1010).

- 2026-12-15 08:28 opus plan launched (agent a6026199841ff8c44): docs/plans/phase-11.md; then one opus review, revise, execute.
- 2026-12-15 08:43 plan written: docs/plans/phase-11.md (7 lanes in 3 waves; 1108/1111/1112 deferred to one core revision, 1113/1114 to phase 12). Opus adversarial review launched (agent a53c7f6d77c6ebb64): docs/reviews/phase-11-plan-review.md.
- 2026-12-15 08:55 review: docs/reviews/phase-11-plan-review.md go-with-fixes (1 blocker: gyro scaled by host wall-clock frame time, not deterministic; 11 majors; 22 minors). Rev 1 by the plan agent (a6026199841ff8c44) launched.

## Pointers
- docs/research/feature-gap.md "Top 15 gaps to build, ranked" and the per-area tables.

## Lessons and notes
- Cheats through the libretro API are a no-op in this core; only the cheat file can work (cited in the research).
