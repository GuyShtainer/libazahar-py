---
id: laz-2500
title: lazpy
order: 2500
kind: phase
page: One rebuild of the emulator core: lid, battery, POWER, muting single sound channels
hours: phase-25
---
# Phase 25: one core rebuild

## What it is
Everything that needs the core, once: core lazpy.6, host ABI 12. Must have: lid, battery and charging, POWER, voices, texture list, drain without a
save. May drop: sleep messages, steps, registers, lighter compression, cheats on and off, cycle counter, call log, code writes.

## Exit gate
The tests of the phase 25 entry pass for every row that ships, the full suite passes on both machines, and speed stays within the spread of lazpy.5.

## Evidence
- 2026-12-24 19:46 facts for its plan: a source reading on re-reading options and texture addresses (sonnet, acf2262f9e0c250de). No feature is built yet.
- Facts for the plan (2026-12-24, source reading only, nothing run): `docs/research/option-and-texture-facts.md`. The 3D slider gets
  its own small export; re-reading all options on a running app is not clean.
- 2026-12-24 21:32 the planner started (opus, a84289e89a1d54834) on `docs/briefs/p25-plan.md`.
- 2026-12-24 21:45 the plan is written (`docs/plans/phase-25.md` rev 1, 8 to 20 h, one patch file per part, `docs/reviews/p25-plan-report.md`); the fresh review runs (`docs/briefs/p25-review.md`).
- 2026-12-24 21:51 the review is back: go with changes, 4 blockers, 12 smaller findings, 7 nits, all accepted (`docs/reviews/p25-review.md`). Four optional parts are cut before any building (item laz-2590). The one revision is running, with the lane briefs.

## Pointers
- Plan section: `docs/plans/roadmap-2.md:248`
- Review: `docs/reviews/p25-review.md`

## Lessons and notes
- Guy named sleep on 2026-12-24: that row is dropped last, and Guy is told.
- A dropped row gets its own item here and ships no public name.
- From phase 23 (its review, S18): reword the core's "must be decrypted" text; `azhost run` prints it too.
