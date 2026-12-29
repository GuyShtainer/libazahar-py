---
id: laz-4100
title: lazpy
order: 4100
kind: phase
page: Six ideas, all to be built: an explorer, which code ran, a speed watch, a comparison of two builds, pip install, Linux finished
hours: phase-41
---
# The six ideas after 1.13.0

## What it is
The three ideas of 2026-12-28 that were not built (text in laz-3900) and three of 2026-12-29. Guy, 2026-12-29: "i wanted you buuld them all. Yes to all 5 ideas, plan all of them out"; six were listed, so all six.
1. **What changed between two builds.** Stopped at a gate: 1 of 12 sessions walked apart between two builds that look the same. What to try next is in `docs/research/hunt-trial.md`, last section.
2. **Easier install.** A plain `pip install`: publishing on PyPI under Guy's name needs his word first, then the legal audit.
3. **Finish Linux.** 105 emulator tests pass on GitHub's machine, 14 need a test app it does not have; never run on a real graphics card.
4. **Explorer.** The hunter with a memory: saves a state at each screen it has not seen and goes on from there; leaves a picture map of the screens.
5. **Which code ran.** The app's functions a test reached, and which tests reach a function.
6. **Speed watch.** The same steps on every build, a warning when a scene got slower.

## Exit gate
A roadmap (number 6, in docs/plans) and one plan per idea or pair, each with a short test plan; one opus review; the revision. Then each idea gets its own item.

## Evidence
- 2026-12-29 06:47 one opus planner started on all six; drafts in runs/p41/plans.
- 2026-12-29 07:03 opus review (runs/p41/review.md): the comparison BLOCK, the rest GO WITH CHANGES, 7 blockers in all. The planner revises to Rev 1; the speed watch without the core's counters, and Linux if its jobs are green, move to 1.14.0.

## Pointers
- `docs/status/lazpy/5-done/3900-ideas-for-the-next-version.md`, `docs/plans/roadmap-5.md` sections 1 and 7

## Lessons and notes
- Guy's "doesnt matter" to "which one first" was read as "only one"; he expected all. Say plainly what a version leaves out.
