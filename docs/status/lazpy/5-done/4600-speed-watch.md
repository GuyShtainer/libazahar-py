---
id: laz-4600
title: lazpy
order: 4600
kind: phase
page: Speed watch: the same steps on every build, a warning when a scene got slower
hours: phase-46
---
# Speed watch

## What it is
Part 1 for 1.14.0 with today's core: draws, vertices, drawn frames, loading time. Part 2 for 1.15.0: busy ticks from the core. Never a statement about real 3DS speed.

## Exit gate
Gate G4 of the plan.

## Evidence
- 2026-12-29 08:14 part 1 is built in lane 42-a, after the compare command.
- 2026-12-29 10:06 part 1 merged (`speed`, guide section 22). Gate G4a met: 13 of 13 scenes without a warning, the same build twice spread 0; the port's draws differ up to 3 % between two builds (limit 5 %); loading time of the test app 90/90 and 92/92 frames; the loud case (draws 3 to 19 per frame) warned with exit 1. Planted faults S1, S2 red.
- 2026-12-29 10:11 by hand on the Mac, `speed --save` and `--against` on two builds of both real apps: equal numbers, exit 0; loading time 4603 and 6177 frames, the same in both builds. With this the loading time is measured on the real apps too.
- 2026-12-29 11:59 part 1 is public in v1.14.0 (tag on 30c81f78). Part 2 (busy ticks) waits for the new core of 1.15.0.
- 2026-12-29 12:54 part 2, patch 0044, G4b on the Mac: 5 runs equal (spread 0), 12 quiet scenes without a warning, twice the load adds 2.0000 times the ticks, 10 % more load is warned about (+9.59 %); the plain test app is 1.53 % busy (limit 2 %). Not shown: cores 1 to 3 under real work. Step 2C: lane 51-py.
- 2026-12-29 13:14 step 2C merged (69f29ac8): `emu.busy`, busy ticks in `speed` and `compare`; S1, S2 green, planted faults red.
- 2026-12-30 00:05 part 2 is public in v1.15.0 (tag on 4cb6d276, 2026-12-30 00:04); M5 passes on the PC with the release files.

## Pointers
- Plan: `docs/plans/phase-46.md`
- Review: `docs/reviews/p41-47-review.md`

## Lessons and notes
none yet
