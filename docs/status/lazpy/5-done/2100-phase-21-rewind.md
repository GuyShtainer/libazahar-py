---
id: laz-2100
title: lazpy
order: 2100
kind: phase
page: Rewind to an earlier frame
hours: phase-21
---
# Phase 21: rewind

## What it is
Go back to an earlier frame: states kept in a ring, inputs recorded and replayed. States carry the SD folder by default. Python only.

## Exit gate
The tests of the phase 21 entry pass on both machines; USING has the measured cost per setting and the limits.

## Evidence
- 2026-12-24 21:25 the planner started (opus, a46b48468e87360c4) on `docs/briefs/p21-plan.md`.
- 2026-12-24 21:45 the plan was written (`docs/plans/phase-21.md` rev 1, `docs/reviews/p21-plan-report.md`) and reviewed: go with changes, 4 blockers, 15 smaller findings, 6 nits, all accepted (`docs/reviews/p21-review.md`). The one revision is running, with the lane briefs; a memory measurement (step 0, `docs/briefs/p21-memory.md`) runs beside it.
- 2026-12-24 21:53 the revision is done: `docs/plans/phase-21.md` rev 2 and `docs/briefs/p21-lanes.md` (lanes J, R, W, L; 3.5 to 5.8 h), every finding in. Branch `p21` made from `p20`; lane J (journal and ring) started. R waits for J and the memory answer.
- 2026-12-24 21:58 lane J (journal and ring, no emulator) is read and merged into `p21` (af446faf): "2 passed", eight planted faults red (`docs/reviews/p21-j-report.md`). Not proven: a replay on a real core. Lane R (the engine) starts from there; the memory answer changes one line of it and is sent to it later.
- 2026-12-24 22:11 lane R (the rewind engine) is read and merged into `p21` (3fe92734): "6 passed" with the journal rows (`docs/reviews/p21-r-report.md`). Lane W (wiring) started. For it: a refused run must still tell the picture table about the camera events that acted.
- 2026-12-24 22:11 step 0, the memory answer (`docs/reviews/p21-memory-report.md`, Mac): after a load and the same 60 frames every byte of 11 memory domains (136,404,992) is equal, two replays each, plain, stopped at a breakpoint inside a frame, and cut into 7-frame runs; a planted byte was found. So `STOP_IS_BREAK` stays False and V1a compares every block with no exclusions. Not checked: over 60 frames, writes, camera, NFC, a stop after the input starts, a real game, Windows.
- 2026-12-24 22:13: lane W merged into `p21` (c846cc9b): `Emulator(rewind=Rewind())`, `back()`, `rewind_range`, `recorded_inputs()`. "86 passed, 1 skipped, 13 deselected", five planted faults red, no emulator booted. Report: `docs/reviews/p21-w-report.md`. The guide's rewind section is also called 12k: renumber it (12n) when `p21` meets `p22` and `p23`.
- 2026-12-24 22:36 lane L merged into `p21` (9d2b2d69): V1 to V3 green on the real core, Mac "3 passed in 78.10s", PC "7 passed in 36.95s" and "5 passed in 6.30s". Faults V1a, V1b, V2, V3 red; V1d's own compare never saw its fault (red at V1b's). V3's row was strengthened. Cost not measured (`docs/reviews/p21-l-report.md`).
- 2026-12-24 22:48 the as-built review started (brief `docs/briefs/p21-asbuilt.md`).
- 2026-12-24 22:59 the as-built review is in (`docs/reviews/p21-asbuilt-review.md`): merge with fixes, no blocker, 7 findings, 10 nits, all accepted. The worst: a `back()` left by an exception kept the forgotten future. The fix round, with `main` merged into `p21`, started (`docs/briefs/p21-fixes.md`).
- 2026-12-24 23:06 the fix round is built and read (`p21` 8d08995c, `main` merged in): all review findings fixed, 59 passed, 7 skipped, live rows not rerun (`docs/reviews/p21-fix-report.md`). Open: a listener that raises on "load" in `back()` still skips putting breakpoints back.
- 2026-12-24 23:14 rewind is on `main` (fc16d45b). Live rows on the released core, Mac, after the fix round: "9 passed, 1 skipped in 36.16s" (skip: capstone not installed there); after the merge "152 passed, 3 skipped, 19 deselected". Left: the joined run on the PC and the cost on a quiet machine. The open point (a listener that raises on "load") is point 6 of `docs/briefs/p25-p3.md`.
- 2026-12-24 23:44 joined run done: the rewind live tests pass on the released core on the Mac and the PC. Left: the cost on a quiet machine, then its figures in USING.
- 2026-12-25 08:14 Rewind's cost on the PC, loaded: testapp-3d 4110 to 729 frames/s, a large scene 263 to 185; 0.48 and 0.67 s a point (docs/research/phase-19-measurements.md). The Mac figure is open.
- 2026-12-25 13:40 the cost on the Mac is measured (0.39 to 0.54 s a point, 1.23 s to go back 300 frames) and is in USING, section 12n, for one setting (`every=600`). Done. (`docs/research/phase-19-measurements.md`, last section)

## Pointers
- Plan section: `docs/plans/roadmap-2.md:184`
- Review: `docs/reviews/p21-review.md`

## Lessons and notes
- Needs phase 19's state times and phase 20's batch splitter.
