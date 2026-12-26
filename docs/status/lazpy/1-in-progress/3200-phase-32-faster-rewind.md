---
id: laz-3200
title: lazpy
order: 3200
kind: phase
page: Next version, 1.10.0: faster rewind
hours: phase-32
---
# Phase 32: faster rewind, and its release

## What it is
One new core, lazpy.8: 1.9.0's plus patch 0037 (lighter in-memory states), which is built, tested and legally looked at on branch `p30-states` (35279b2a).
Then the release route of phase 31. The push and the publishing need Guy's own word each.

## Exit gate
1.10.0 is public, and it installs from GitHub on the Mac and the PC.

## Evidence
- 2026-12-26 14:37 opened. Guy, 2026-12-26: "Than why did you stop?", and earlier the same day: keep working until the backlog is done. Row S1 passed (laz-2590). `p30-states` joins `main` without a conflict (trial merge).
- 2026-12-26 14:37 the planner runs (opus, brief `runs/p32/brief-plan.md`); it writes phase 32's plan file.
- 2026-12-26 14:42 the plan is written, Rev 0 (`docs/plans/phase-32.md`): packing level 1, core lazpy.8, ABI 13 and protocol 10 stay. Its one review runs (opus, result `runs/p32/plan-review.md`).
- 2026-12-26 14:42 step 0a done: the PC fixture v1.9.0 is copied to D:/lazpy/p32/fixture-v1.9.0, 6 files with equal sums.
- 2026-12-26 14:48 the review came back GO WITH CHANGES (0 blockers, 7 SHOULD, 7 NIT; `docs/reviews/phase-32-review.md`); all worked in as Rev 1. Step 0b (release scripts, draft texts) runs: sonnet, brief `runs/p32/brief-0b.md`. Step 1, the merge of `p30-states`, starts on `main`.
- 2026-12-26 14:51 step 0b done (report `runs/p32/report-0b.md`: scripts parse, 20 dry cases right, the planted fault refuses). Step 1: `p30-states` merged with lazpy.8 and 1.10.0; make, check, test-version, test-host, mic-gate pass; fast tests 1765 passed, 0 failed, 30 skipped.
- 2026-12-26 15:01 step 2 done: source audit of v1.9.0..f734cf75: may become public, 0 BLOCKER, 2 SHOULD (two texts, fixed), 4 NIT (`runs/p32/audit-source.md`). Left for the next core change: the notice in 0000 that still says "appends -lazpy.3". Step 3: the Mac release core builds in `rel32` from f734cf75.

## Pointers
- Plan section: `docs/plans/phase-32.md`; what 0037 is: `docs/plans/roadmap-3.md` section 4.2
- Review: `docs/reviews/phase-32-review.md`

## Lessons and notes
- Lessons of the last release: laz-3100.
