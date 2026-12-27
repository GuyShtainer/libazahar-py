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

- 2026-12-26 20:39 lanes A, B, C and D are joined on `p36-plan` (ba8494a5): library L1 to L8, live V1 to V3, arguments A1 and A2 pass on the Mac, every planted fault red; the guide's commands ran on a real core on the Mac. Nothing ran on Windows yet. As-built review running (ac8510099af9869aa, brief `runs/p36/brief-R.md`, report `runs/p36/review-built.md`). After it: fixes, merge of main into the branch, fast tests of the phase, the PC job (L8, V3, A2 and the fast p36 files), the Windows lines in the guide.

- 2026-12-26 20:55 as-built review: SHIP WITH CHANGES, 0 blockers, 5 SHOULD, 13 NIT (`runs/p36/review-built.md`); about 3,800 simulated kills lost no state. Fix round from 20:55 by lane A's builder in the worktree p36-a (a1c47c89eb0cba5e9), all findings. Rulings: `left_out` only with the switch; a foreign folder is never replaced; the fields of `StateStatus` and `MadeState` are under the 1.x promise.
- 2026-12-26 21:03 Windows PC: live L8, V3 and A2 passed at 41456bb7 (3 passed). The fast p36 files had 2 failures there: `states make FILE --app APP NAME` was refused by Python 3.10 and 3.11 (a fault of the tool, fixed in 93ee0acd, reproduced on 3.11 on the Mac), and one test did not expect the quotes of a path with a space. Fast files again at 93ee0acd: 78 passed. The Windows lines are in the guide and README. The fix round of the as-built review was done at 20:59.
- Next: one merge to main after 1.11.0 is public, then phase 37, the release of 1.12.0.

## Pointers
- Plan: `docs/plans/roadmap-5.md`
- Review: `runs/p36/roadmap-5-review.md` in the worktree p36 (not in the repo); answers in section 10 of the plan

- 2026-12-27 13:21 merged into main (02a6ebb5). The tests of the built tip had passed on the Mac (77 passed, 1 skipped on Python 3.11) and the PC (78 fast, 3 live); the merge changed no program or test code, only texts and two skip lists, so nothing ran again. Next: the release of 1.12.0 (phase 37).

## Lessons and notes
- 2026-12-26 20:07 release 1.11.0 runs beside this; its resume notes are `runs/p35/notes.md` in the main folder. After the review (report `runs/p36/roadmap-5-review.md` in the worktree): revise the plan, push check, move it to `docs/plans/roadmap-5.md`, build the lanes from here.
- A new worktree or `runs/` folder needs its row in `docs/storage/in-use.tsv` before the next commit anywhere (the commit hook refuses).
- Built on the branch `p36-plan` until 1.11.0 is out: main must not move between staging and publishing.
