---
id: laz-6300
title: lazpy
order: 6300
kind: phase
page: The next new features, chosen and planned on your word of New Year's night
hours: phase-63
---
# The next features: choose, plan, build

## What it is
Guy on 2027-01-01, about 02:25: "preplan the next features you can add. i approve right away. good night!"
One opus plan: a short roadmap of the features most worth adding, in order, and the full plan of the first phase. One opus
review, the revision, then it is built without asking again. It comes after 1.20.0 and the pad release (laz-6100).

## Exit gate
The roadmap and the first phase's plan are reviewed and revised; the phase then sets its own gate for the build.

## Evidence
- 2027-01-01 02:25 Guy's word written down; planner brief `runs/p63/briefs/P.md` (writes `runs/p63/roadmap-7.md` and `runs/p63/phase-63.md`).
- 2027-01-01 02:34 Plan written (opus, 02:25 to 02:33): phase 63 library only (variables by C name, `wait_until` for a variable or a stored picture, a pytest helper); 64 new core with laz-6200 first, then stop at a chosen service or system call; 65 sound check and free-memory watch; 66 several consoles from the command line. Riskiest: reading the debug information in plain Python; step 0 compares it with GDB. The review (opus) started 02:34.
- 2027-01-01 02:38 Review (opus, 02:34 to 02:38): ACCEPT WITH CHANGES, no blockers, 8 majors, 14 minors, runs/p63/review-63.md. The planner revises and writes the lane briefs.
- 2027-01-01 02:45 Lessons of this block: headless-host-run-lessons.md, "The last texts before a release's installs, and planning a variable reader".
- 2027-01-01 02:46 Revision done (opus, 02:38 to 02:45): all 22 findings taken, 7 tests. Lanes V and PX (sonnet) started.

## Pointers
- Plan section: `docs/plans/phase-63.md`, `docs/plans/roadmap-7.md` (the briefs cite the copies in runs/p63 by line)
- Review: `runs/p63/review-63.md`; the answers are section 10 of the plan

## Lessons and notes
- His approval covers planning and building these features. It does not cover deletes, legal decisions, accounts or steps on
  the consoles; publishing a release follows his standing word once every gate passes.
