---
id: laz-4100
title: lazpy
order: 4100
kind: phase
page: The explorer: finds new screens by itself, saves a state at each, and leaves a picture map of the app
hours: phase-41
---
# The explorer, and the list of all ideas after 1.13.0

## What it is
The three ideas of 2026-12-28 that were not built (text in laz-3900) and three of 2026-12-29. Guy, 2026-12-29: "i wanted you buuld them all. Yes to all 5 ideas, plan all of them out"; six were listed, so all six.
1. **What changed between two builds.** Stopped at a gate: 1 of 12 sessions walked apart between two builds that look the same. What to try next is in `docs/research/hunt-trial.md`, last section.
2. **Easier install.** A plain `pip install`: publishing on PyPI under Guy's name needs his word first, then the legal audit.
3. **Finish Linux.** 105 emulator tests pass on GitHub's machine, 14 need a test app it does not have; never run on a real graphics card.
4. **Explorer.** The hunter with a memory: saves a state at each screen it has not seen and goes on from there; leaves a picture map of the screens.
5. **Which code ran.** The app's functions a test reached, and which tests reach a function.
6. **Speed watch.** The same steps on every build, a warning when a scene got slower.
7. **Both consoles.** Guy, 2026-12-29: "Another idea to.work on: libazahar for o3ds and n3ds, so we can emulate on both machines, as the o3ds is kich less capable". Its own item: laz-4900.

This item builds number 4, the explorer (`docs/plans/phase-41.md`). The others have their own items: 4200, 4300, 4500, 4600, 4700, 4900. Order and versions: `docs/plans/roadmap-6.md`.

## Exit gate
Gate G1 of `docs/plans/phase-41.md`, then the command, its tests and the review; if G1 fails, the picture map from plain play. For the list as a whole: A roadmap (number 6, in docs/plans) and one plan per idea or pair, each with a short test plan; one opus review; the revision. Then each idea gets its own item.

## Evidence
- 2026-12-29 06:47 one opus planner started on all six; drafts, now in docs/plans.
- 2026-12-29 07:03 opus review (docs/reviews/p41-47-review.md): the comparison BLOCK, the rest GO WITH CHANGES, 7 blockers in all. The planner revises to Rev 1; the speed watch without the core's counters, and Linux if its jobs are green, move to 1.14.0.
- 2026-12-29 07:17 Rev 1 takes every blocker and should-fix. 07:18 round 1 starts: the trial for G1 (this item), laz-4300 and laz-4700.
- 2026-12-29 07:51 trial, gate G1, seed 1: the explorer found 64 screens against 61 of plain play on the first app (1.05 times) and 32 against 30 on the port (1.07). The bar is 1.5. An earlier run of the same seed, with a fault in the script that favoured the explorer, gave 1.12 and 1.10. Report: runs/p41/41-a-report.md.
- 2026-12-29 07:53 the main loop judged 20 pairs of "new" screens: 11 really different, the bar is 16. The count takes a few steps in the same room for a new screen. One last try with the plan's second candidate (what the app draws), rules written before it runs: runs/p41/trial/LAST-TRY.md.
- 2026-12-29 08:08 the last try stopped too: the draw list agreed on 12 of 20 pairs (bar 16). No explorer; `docs/research/explore-trial.md`. `hunt --map` is built instead, leaner than planned (plan section 9); lane 41-b starts.
- 2026-12-29 08:14 41-b part 1 merged (ef06c365): `_screens.py` gives the trial's own answer on 40 random pairs, 7 tests, the planted fault red; testapp keys `rooms`, `load`, `fast`, variants `shift` and `changed`, probe key `thread_core` (built, never run). `fast=1` shows no speed-up on today's core, as expected (laz-4900 part 2).
- 2026-12-29 08:24 41-b part 2 handed back (15ce716d), read by the main loop, not merged yet: 87 tests passed, three planted faults red; a hunt without `--map` gives the same output, findings and pictures as before; 1 and 3 copies give the same map byte for byte. A `--map` hunt plays the same moves at other times (a look is 120 frames). Left: a try on two real apps (runs/p41/map-hand.sh).
- 2026-12-29 08:37 hand run on two real apps, rc 0: 21 screens on the first app, 14 on the port (and its known fault as a finding). The last screen of each, made again from `map.ini`, equals its map picture pixel for pixel. 41-b part 2 merged (e91d96e8); 246 passed on the joined tree. Not tried: `--map` on the Old 3DS model, Windows or Linux.
- 2026-12-29 11:59 public in v1.14.0 (tag on 30c81f78). The explorer itself was dropped at its gate; `hunt --map` is what came of it. The other ideas have their own items.

## Pointers
- `docs/status/lazpy/5-done/3900-ideas-for-the-next-version.md`, `docs/plans/roadmap-5.md` sections 1 and 7

## Lessons and notes
- Guy's "doesnt matter" to "which one first" was read as "only one"; he expected all. Say plainly what a version leaves out.
