---
id: laz-2900
title: lazpy
order: 2900
kind: phase
page: Tests on GitHub fixed, slow saves explained, and what makes a rewind point slow is measured
hours: phase-29
---
# Phase 29: what 1.9.0 needs before a new core

## What it is
Three jobs that need no new core: the 14 live tests that stop in setup on GitHub, the texts about slow saves on a USB disk (laz-1904), and the measurement
that shapes the lighter states. It also remakes the 1.8.0 Windows state fixture.

## Exit gate
The test plan of section 3.6 passes, and the four decisions of section 3.4 are written into item 3000.

## Evidence
- 2026-12-25 17:17 lane T merged (4485bf33; tip e317d389): without the source-built app 8 skipped, 14 errors before, 22 skipped, 0 errors after; `skips_check` 0 problems for linuxlive and winlive; with the app 16 passed, 1 skipped (capstone missing in that Python); check 40's clearing step passes. GitHub confirms after the next push.
- 2026-12-25 17:54 lane M merged (a105ba3b; tip c87180f9): `tools/state_compare.py` with 5 tests passed; the shares and seconds are in `docs/research/phase-19-measurements.md`; decisions (a) to (d) are in item 3000.
  The 1.8.0 Windows fixture is made again: `runs/p29/fixture-win-v1.8.0`, copy on the PC in D:/lazpy/p29/fixture-v1.8.0, hashes equal, made with the public core.
- Not reached: a quiet Mac. The seconds were taken under load, so M1 of item 1900 stays open and moves to row O1 of phase 30.

## Pointers
- Plan section: `docs/plans/roadmap-3.md` section 3
- Review: `docs/reviews/roadmap-3-review.md` (of the plan)

## Lessons and notes
- 2026-12-25: the 1.8.0 Windows fixture was made in the PC's release clone and, as far as the records show, went with that clone when the main loop deleted the release copies.
  No loss: `tools/mkfixture.py` makes it again from the public release (lane M, done). Lesson: look for a fixture inside a clone before deleting it, and copy it out first.
- `docs/map/runners.md` gap found by lane T: the main checkout's `build-core/` dylib is older than lazpy.6 (no `lazpy_lid_set`); tests that need lazpy.6 use the core in `runs/release/v1.8.0/`.
