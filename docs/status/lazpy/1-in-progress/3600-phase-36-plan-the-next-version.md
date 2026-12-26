---
id: laz-3600
title: lazpy
order: 3600
kind: phase
page: Plan the version after 1.11.0: a library of saved states that can be remade, fixed ids in live sessions, and the other set-aside ideas
hours: phase-36
---
# Plan the version after 1.11.0

## What it is
The plan for the ideas set aside in `docs/plans/roadmap-4.md` section 7. The state library is first, then fixed ids and left-out files in live sessions; each other idea gets a place or a reason to wait.

## Exit gate
A plan with its test plan, one adversarial review, the revision. Then the first part is built without asking.

## Evidence
- 2026-12-26 Guy, after the list of ideas with the state library recommended first and live-session ids second: "perfect. plan these out and go".

- 2026-12-26 20:00 plan written by reading only (`runs/p36/roadmap-5.md` in the worktree p36, 291 lines): phase 36 builds the state library, the live-session options and start-up arguments (three lanes, separate files), phase 37 releases 1.12.0 with the carried cores; review running (a535ffecf972c9853).

- 2026-12-26 20:11 review of the plan: BUILD AFTER CHANGES, 4 blockers, 16 SHOULD, 10 NIT. 20:16 rev 1 by its author: all four blockers fixed, no finding rejected, `--jobs` and `env=` cut; the answers are section 10 of the plan.
- 2026-12-26 20:17 first check of plan 4.4 passed on the Mac: `testapp.3dsx` read `3 [b'sdmc:/testapp.3dsx', b'--level', b'3']`, and `0 []` without the option. So start-up arguments need no new core, and lane C is built.
- 2026-12-26 20:18 building starts: lanes A (library), B (live sessions) and C (arguments), three worktrees, no shared file.

## Pointers
- Plan: `docs/plans/roadmap-5.md`
- Review: `runs/p36/roadmap-5-review.md` in the worktree p36 (not in the repo); answers in section 10 of the plan

## Lessons and notes
- 2026-12-26 20:07 release 1.11.0 runs beside this; its resume notes are `runs/p35/notes.md` in the main folder. After the review (report `runs/p36/roadmap-5-review.md` in the worktree): revise the plan, push check, move it to `docs/plans/roadmap-5.md`, build the lanes from here.
- A new worktree or `runs/` folder needs its row in `docs/storage/in-use.tsv` before the next commit anywhere (the commit hook refuses).
- Built on the branch `p36-plan` until 1.11.0 is out: main must not move between staging and publishing.
