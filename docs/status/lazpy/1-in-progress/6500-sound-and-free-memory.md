---
id: laz-6500
title: lazpy
order: 6500
kind: phase
page: A check of an app's sound (silence, clipping, gaps, clicks), and its free memory over time
hours: phase-65
---
# The sound check, and free memory over time

## What it is
Numbers with limits that say whether an app's sound is right, the sister of `smooth`, and figures that show a slow memory leak
within minutes. Third and fourth in docs/plans/roadmap-7.md. Guy on 2027-01-01, about 02:25: "preplan the next features you can add.
i approve right away."

## Exit gate
The plan docs/plans/phase-65.md, reviewed once, and its test plan passed on the Mac and the PC.

## Evidence
none yet

## Pointers
- Plan section: `docs/plans/roadmap-7.md`, "The choice, in order"
- Review: none yet

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2027-01-01 19:33 The plan is written (opus, 18:39 to 18:48, runs/p65/phase-65.md, 167 lines): sound check (silence, clipping, gaps; jumps as a list without a verdict), memory_use() and watch_memory(), three lanes, eight tests, no protocol change. Its riskiest bet, a click told from a drum, fails on made-up sounds. Next: one opus review.
- 2027-01-01 19:41 Review of the plan (opus, runs/p65/review-plan.md): READY AFTER REVISION, no blocker, seven majors. Rulings of the main loop: finding clicks is dropped whole; memory is built first; by default only an all-silent run fails; gaps and clipping are judged only with a number given. The revision is under way.
- 2027-01-01 19:48 Plan revised after its review (all 16 findings taken in) and moved to docs/plans/phase-65.md. Click detection is out; only an all-silent run fails by default. Lane B (test app keys, memory) started.
- 2027-01-01 20:01 Lane B handed back (3408549f, 3a3c7def): unit 36 passed, T7 1 passed, six planted reds red, a look costs 1.64 ms median and 2.06 ms at most, every=60 stays. Heard sample = logged sample + 483; the app uses three sound buffers, as two left gaps. Lane A (sound) started at 20:00.
- 2027-01-01 20:13 Lane A handed back (branch 65-a: dbc7bc3d, f219f2a6, ab448796): 2 unit tests and 1 live test passed, four planted reds red, 2.8 to 5.6 ms per second of sound. Samples are counted from the first one that is not quiet, not from logged + 483, as `short` starts at 322. Lane C must add: the parser and dispatch lines in `_cli.py` and a row in winlive.txt. `make testapp-tone` needs DEVKITPRO and DEVKITARM set. Report runs/p65/A/report-A.md.
