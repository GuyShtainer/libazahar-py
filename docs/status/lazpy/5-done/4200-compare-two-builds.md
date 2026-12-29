---
id: laz-4200
title: lazpy
order: 4200
kind: phase
page: Compare two builds: the same steps on the old and the new app, the first picture that differs, side by side
hours: phase-42
---
# Compare two builds

## What it is
The same steps from saved places on two builds of an app; the first frame that differs, both pictures side by side. For 1.14.0. It also makes the scene player that the speed watch uses.

## Exit gate
Gate G2 of the plan (430 pieces, no false report, the planted change found), then the command; if G2 fails, the pictures side by side without a verdict.

## Evidence
- 2026-12-29 08:14 lane 42-a starts: the scene player, then gate G2 (brief runs/p41/briefs/42-46.md).
- 2026-12-29 09:31 gate G2, measured on core lazpy.8, limits not changed. Loud passed: `shift` 0 of 3 reported, `moved` 3 of 3, first differing frame 1. **Quiet missed**: 432 pieces, 18 differed, 2 came and went, 16 reported. First app 0 of 216; the port 16 of 216, which is 60 % per run of 12 pieces.
- 2026-12-29 09:36 decision: **the fallback of plan section 4**. `compare` gives no verdict and always exits 0; it plays each library state's own steps and `--steps` files on both builds and shows them side by side, most differing cells first, titled "look at these", with the counters.
- 2026-12-29 10:06 `compare` without a verdict merged (4143a3c8, 0c92b256). Lane gate on the joined code: 1965 passed, 23 skipped; live 63 passed; the planted faults C1 (three) and C2 all red. Not tried as a command on the two real apps, nor on Windows and Linux by hand. Report runs/p41/42-a-report.md.
- 2026-12-29 10:11 by hand on the Mac, `compare` as a command on two builds of both real apps, two places each: exit 0, every place fitted, 0 cells differ (runs/p41/hand-cs).
- 2026-12-29 11:59 public in v1.14.0 (tag on 30c81f78). `compare` shows pictures and gives no verdict (the plan's fallback).

## Pointers
- Plan: `docs/plans/phase-42.md`
- Review: `docs/reviews/p41-47-review.md`

## Lessons and notes
- The 16 reported pairs seen so far (7 looked at) show the bag open on different pockets. The cause is not known; it may be a real difference of the two builds, so the 7.4 % per piece is an upper bound of the false rate, not the rate itself.
- Places made by replaying steps do not survive a new build: at 8 of 13 port places the start check found no fit, while the same build twice gave identical pictures (inference: timing or hidden state). First app: 8 of 8 fit. The guide must say it.
- G2 ran with the draw watch off, so it holds no counters: gate G4a of phase 46 has to replay.
