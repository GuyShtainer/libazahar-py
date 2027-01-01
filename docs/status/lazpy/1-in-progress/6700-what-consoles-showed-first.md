---
id: laz-6700
title: lazpy
order: 6700
kind: phase
page: Catch the faults that real consoles showed and the emulator did not
hours: phase-67
---
# What real consoles showed and the emulator did not

## What it is
One of our 3DS ports compared its runs on a real New and a real Old 3DS with the emulator. Open here: the cost of each
small card read, the Old 3DS's real speed in a full scene, a warning for a thread that gets no time, and the number of
pictures really shown. Asked for, being planned; it goes before phases 65 (sound check, free memory) and 66 (several consoles from the command line).

## Exit gate
A plan with one opus review; then each part proven by a test app that shows the fault with the setting on and not
without it. Numbers of a console come from a console.

## Evidence
none yet

## Pointers
- Plan section: none yet
- Review: none yet
- The list with its numbers: runs/p67/gaps.md (main folder, not in the repository)

## Lessons and notes
- 2027-01-01 10:44 Card: `times="sd"` charges 50 ms per open and 100 ns per byte read, nothing per read call (docs/USING.md, `sd`). Reported: about 29 ms per small read on an Old 3DS, 8 ms on a New one. Writes of 64 KB and 1 MB on an Old 3DS are 79 and 72 % too short.
- 2027-01-01 10:44 Speed: a scene that ran at 17 pictures a second here ran at 7 to 10 on a real Old 3DS, as reported. Plain arithmetic agrees within 1 % (laz-5400). `citra_cpu_clock_percentage` below 100 was never tried by us.
- 2027-01-01 10:44 `speed` prints frames drawn per 60: frames with draws, not new pictures on the screen.
- 2027-01-01 10:44 Not known: whether the emulated HOME Menu can open the gift box of a newly installed title.
- 2027-01-01 15:39 Guy, asked whether 1.20.0 may be published: "Od course. Anytbing else to build?" The main loop chose this item first and started its plan (opus, brief runs/p67/briefs/P.md, plan runs/p67/phase-67.md).
- 2027-01-01 16:09 The plan is written (runs/p67/phase-67.md, opus, 15:39-15:46): new pictures per screen, a warning for a starved thread, counts of card work, a cost per read given by the caller. One opus review runs.
- 2027-01-01 16:14 Reviewed (runs/p67/review-plan.md): two blockers, both on the thread warning (false alarms on a polling worker; a test that passes on broken code). Ruling: new pictures per screen, the "not a console's speed" sentence and the guide text join the lazpy.16 release; the counts of card work and the warning go to lazpy.17; a cost per read is cut until console rows agree. The plan is being revised.
- 2027-01-01 16:23 Plan revised after its review (docs/plans/phase-67.md, table in section 11). Counting pictures is dropped only if it costs over 10 % and over 1 ms a frame: confirmed, since our test scenes are small. Lane L started.
- 2027-01-01 16:35 Lane L ended (runs/p67/L/report-L.md): the sentence and the guide text are built on branch 67-l, tip 3b45a77b, 5 new tests with 13 red proofs, 34 live and speed tests passed. Counting pictures cost 0.93 to 1.21 ms a frame, on the limit set before (1 ms and 10 %): the limit is kept, so it moves into the host and into lane K's release (lazpy.17). Measured: at 75, 50 and 25 % of the processor the app's busy ticks are x1.33, x2.00 and x4.00, twice equal; card waits stay.
- 2027-01-01 16:42 Plan revised a second time (docs/plans/phase-67.md): the slow part is the shot, which waits for an idle GPU (1.0 ms), not the compare (0.03 ms). So the host copies each finished picture without waiting and compares it before the core draws again. Two lanes one after the other: K (host and library, started on lazpy.16 with lane L on it; it needs no core change, so it does not wait for the release) and K2 (core). Found by reading, never seen: a shot may get the picture before the last frame, since nothing waits for the submitting thread; K2 tries to provoke it.
- 2027-01-01 17:34 Lane K, Mac part (tip 3771ae6a, runs/p67/K/report-K.md): `count_pictures()`, `run --count-pictures`, four new numbers in `speed`, host ABI 20. Counting in the host costs 0.049 ms a frame (median of pairs, 4.5 %; in Python it was 0.93 to 1.21 ms). 92 tests passed; exact counts in 20 of 20 loads. Not counted: the right eye, step() frames, frames drained while saving a state. Its PC part is still open.
- 2027-01-01 17:35 Lane K is done: Windows and Linux (make, test-host, the live count) green too. Its calls are not sent again by back() or replay, since that would clear the counts. Lane K2 (sonnet) started on its last commit.
- 2027-01-01 18:30 Lane K2 done: branch 67-k2, tip 6b9f0a98 (patches 0084 card work, 0085 starved thread; core lazpy.17, ABI 20). Mac 181 Python tests and 41 without numpy pass, Windows and Linux 53 each. Patch 0086 (wait for the picture) is left out: the shots were exact in 3 of 3 runs with both faults planted, so the gap was not real. The watch gave no alarm on the states tried; not tried on testapp-connect. 1,000 reads of 2 KB: 227 ms with card times, 922 ms without. The cached write count has no test.
- 2027-01-01 18:38 As-built review (opus, 18:31 to 18:37, runs/p67/review-built.md): READY AFTER FIXES, no blocker. Major: with two starved threads on one core the report names the other starved thread as the holder, never the looping one. Six minors (a count that stops on an error blocks the next one; texts). No new core needed. Lane F (sonnet, brief runs/p67/briefs/F.md) corrects them. The true reason patch 0086 is not needed: every SwapBuffers ends in TickFrame(), which waits for the submitting worker. Left untested: the cached write count, a lazpy.17 state in an older core.
- 2027-01-01 19:33 Lane F handed back (18:37 to 19:07, runs/p67/F/report-F.md): 67-k2 at 6fd3407f. The major and all six minors are corrected, with both missing tests: 7 red on the old code, 30 green on the new; 129 reaching tests and 5 live tests on the Mac pass. No second review needed. Joins 63-int once 1.22.0 is cut.
- 2027-01-01 20:01 Red on lazpy.17: test_a_state_holds_only_set_values gives 3859, 3860 and 3859 differing places on runs/p67/K2/cores/release.dylib (run by lane B of phase 65). Patch 0080 was applied in runs/p67/K2/base-build.log:79, and fault.dylib of the same tree passes (4 passed, 1 skipped), as does the release core of 1.22.0. Cause open; the count equals that of a core without patch 0080. The K2 build tree is gone, so the next step is a second run on release.dylib, then a fresh build. No release gate row runs this test file: add it to PHASE_FILES in the next gates-mac.sh.
- 2027-01-01 20:15 The state test again, 20:13 to 20:14, by runs/p67/S/run.sh: red on release.dylib, on fault.dylib and on release.dylib once more, each time 3859, 3860 and 3859 places (stretches of 4 bytes, 12 apart, 00 against aa). The note of 20:01 that fault.dylib passes was wrong. Patches 0081 to 0085 touch none of the files of patch 0080, and no line of them takes a start value away. Cause open; the next step is a fresh build from 67-k2.
- 2027-01-01 20:28 The red state test is explained: lazpy.17 is fine, the wrong core was tested. tests/python/conftest.py took a core for ours only when its FILE NAME held "lazpy"; with LAZ_CORE=.../release.dylib (or fault, or fresh) the lazpy_core fixture went on to dl/lazpy-core, a lazpy.8 from before patch 0080, without a word. The same two builds under a name with "lazpy" in it: 0 places differ, 4 passed, 1 skipped (runs/p67/S/named-*.log). Corrected on branch 65-b, dabf29cf: the exports decide (tests/python/core_kind.py, with its own test); release.dylib under its own name now passes (runs/p67/S/fixed.log). 50 test files use that fixture, so their earlier runs with LAZ_CORE=runs/p67/K2/cores/*.dylib count for nothing; the full gates of 1.23.0 run them on the real core.
