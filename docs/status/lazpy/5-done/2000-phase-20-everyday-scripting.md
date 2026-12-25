---
id: laz-2000
title: lazpy
order: 2000
kind: phase
page: Callbacks per frame and event, freezing a value, simpler key presses, video recording
hours: phase-20
---
# Phase 20: everyday scripting

## What it is
Callbacks per frame and per event, a frozen memory value, press and release, video through the user's own ffmpeg (animated PNG and WAV without it),
and small signals. Builds the batch splitter that phases 21 and 22 reuse. Python only.

## Exit gate
The tests of the phase 20 entry pass on the Mac and on Windows; a run with no callback costs the same as in 1.6.0.

## Evidence
- 2026-12-24 19:46 the planner started (opus, a73e41b59305411a7) on `docs/briefs/p20-plan.md`, side by side with phase 19.
- 2026-12-24 20:00 the plan is written (`docs/plans/phase-20.md` rev 1, 12 to 16 h, six lanes after one shared step); the fresh review started (opus, a32fd8bb0887626e5).
- 2026-12-24 20:08 the review is back: go with changes, 4 blockers, 17 smaller findings, 7 nits, all accepted (`docs/reviews/p20-review.md`); the one revision started, with Guy's rule that every test is necessary, minimal and starts from the quickest state.
- 2026-12-24 20:17 the plan is final (rev 2, green light): all 28 findings taken, live boots on the Mac cut from 24 to 7. Build briefs: `docs/briefs/p20-lanes.md`.
- 2026-12-24 20:17 step S0, the shared base, started on branch `p20` (sonnet, af07b66cfe41a3e31).
- 2026-12-24 20:26 step S0 is committed on branch `p20` (6e00766c, marked WIP): the splitter, the hooks and the thin methods; the gate test U5 passed on the unchanged code before any edit. Its fast test run is still open.
- 2026-12-24 20:31 step S0 is done on `p20` (6e00766c, `docs/reviews/p20-s0-report.md`): fast tests 1369 passed, 39 skipped, 0 failed. Not proven: no emulator boot, the gate test U5 was never seen red, and some tests skipped because the worktree has no `build/`. Its diff is not read yet by the main session.
- 2026-12-24 20:32 S0's diff read by the main session: it follows section 2 of the plan, nothing to change. U5 seen red with a planted `stop_every`, green again after the undo. Lanes can start from 6e00766c after main is merged into `p20`.
- 2026-12-24 20:59 lanes L1 to L6 started from p20 at 9e7bafaf (sonnet; ids in the handoff).
- 2026-12-24 21:02 lanes L3 (freeze, press, release, keys) and L6 (callbacks) are merged into `p20` (8fb6a357), diffs read, the five phase 20 tests pass there. Not proven: a run with either on a real core (L1, then V2), the Windows branch of the save check, and `on_stop`/`stop_run` have no test row. Reports `docs/reviews/p20-l3-report.md`, `p20-l6-report.md`; their USING texts are in them.
- 2026-12-24 21:12 lane L2 (recording) merged into `p20`: Mac "8 passed in 6.51s", PC "7 passed, 1 skipped in 6.10s" (no ffmpeg there); four planted faults red. Not run with the real splitter or a core yet. Report: `docs/reviews/p20-l2-report.md`.
- 2026-12-24 21:13 lane L4 (username, birthday, state thumbnail) merged into `p20`: "6 passed in 0.40s", three planted faults red; old fast tests "1277 passed", 1 failed (`run --json` had a new key), fixed at the merge in b80d8905. No core booted yet. Report: `docs/reviews/p20-l4-report.md`.
- 2026-12-24 21:20 lanes L5 (live hang, doctor) and L1 (splitter) merged into `p20`, both read in full; `Hook` and `Recording` exported (e869fd4a). L1: rows U1 to U4 and V1 (real core, Mac) green, all planted faults red, old fast tests "846 passed, 4 skipped". L5: PC "7 passed", Mac "533 passed, 10 skipped". Reports: `docs/reviews/p20-l1-report.md`, `docs/reviews/p20-l5-report.md`.
- 2026-12-24 21:20 started: LV (live rows V2 to V4, sonnet), the docs step (sonnet), the as-built review (opus). The first whole fast run on `p20` shows 3 failures in its first 348 tests: the frozen name list (fixed) and two that need a built host library, which that worktree lacks.
- 2026-12-24 21:22 LV: rows V2 (log and save callbacks, freeze, recording, birthday) and V3 (picture and sound together) green on the real core on the Mac, "5 passed", all 5 planted faults red, no product defect; merged into `p20` (`docs/reviews/p20-lv-report.md`). V4 (cost) not run: load 45, needs under 10; script `runs/p20/lv/v4_cost.py`. Not proven: `on_stop`/`stop_run` live, freeze across a load or reset, all of it on Windows.
- 2026-12-24 21:25 the docs step is merged into `p20` (62bd80b9): USING 12h to 12j, STATUS, the draft of the 1.7.0 notes, with LV's live results filled in (`docs/reviews/p20-docs-report.md`). Its examples ran against stand-ins, not a core. V4 (cost) has not run: the Mac is too busy. Open: `on_stop` and `stop_run` have no test row.
- 2026-12-24 21:32 the as-built review (opus, `docs/reviews/p20-asbuilt-review.md`): no blocker, 5 SHOULD, 11 NIT, all accepted. 12,000 random scripts in a model of the host gave the same result split and unsplit. Two fix lanes started, F1 (recorder) and F2 (splitter), brief `docs/briefs/p20-fixes.md`. For the main session after them: `record()` refuses a resolution factor it cannot film (one line in `emulator.py`), V1's run also compares `audio` and `debug_text`, docstrings of `on_log`, `freeze`, `press`, `record` (NIT 10).
- 2026-12-24 21:32 whole fast suite on `p20` at 62bd80b9 without a host library: "3 failed, 1484 passed, 59 skipped, 243 deselected, 40 warnings in 649.85s"; the 3 are explained: `test_all_snapshot` is fixed since (9c552821), two need `build/libazhost.dylib`.
- 2026-12-24 21:45 the review's fixes are merged into `p20` (0b2f8fb8): F1 recorder "20 passed" (`docs/reviews/p20-f1-report.md`), F2 splitter "29 passed, 1 skipped" (`docs/reviews/p20-f2-report.md`), the rest by the main session. The whole Mac suite and the PC gate (`runs/p20/pcgate/`) run now. The first PC start failed before any test: a pytest plugin of the PC's own Python is broken, so the gate makes its own environment.
- 2026-12-24 21:52 the PC gate ended: emulator tests "8 passed, 1 deselected in 16.46s"; fast tests "3 failed, 1509 passed, 52 skipped, 248 deselected in 474.21s". The three are one test fault in `test_p13_debug.py` (a call without an object), the same three on the Mac; fixed on `p20` (15100b26, "27 passed" on the Mac) with the one skip that was not on the list. The two trims the review asked for were already in.
- 2026-12-24 22:11 the whole Mac suite ended (21:38 to 22:07): "5 failed, 1779 passed, 31 skipped". Three failures are the test fault already fixed in 15100b26; `test_state_boot` missed its 2.5 s bound by 2 ms at load 40; `test_other_app` compared a path through a linked build folder (test fixed, a9d95c22). The rerun of `test_state.py` and `test_p13_debug.py` waits for the Mac lock; green means the merge into main.
- 2026-12-24 22:36 rerun of the two files with a full log: "1 failed, 18 passed". The failure is `test_state_boot`, at its time limit only: state boot 7.11 s against 2.5 s at load 44; every content check before it passed. Next: the old code at the same load as a control.
- 2026-12-24 22:43 control run at load 68 to 87: `test_state_boot` failed with main's old code too (6.54 and 8.47 s) as with `p20` (7.45 and 9.40 s), limit 2.5 s: the busy Mac is the cause; a small slowdown is not ruled out. `p20` is merged into main (acaf7732). Open, so the item stays here: V4, the cost of a run without a callback, and the 2.5 s limit, both in the quiet Mac window.
- 2026-12-24 23:44 joined suite on the Mac: `test_state_boot` passed there, inside its 2.5 s limit. Left: V4, the cost of a run without a callback, in the quiet Mac window.
- 2026-12-25 13:40 V4, the last open row: `run(1)` without a callback takes 0.2383 ms (v1.6.0) and 0.2279 ms (today), medians on the Mac; the difference is inside the spread. Done. (`docs/research/phase-19-measurements.md`, last section)

## Pointers
- Plan: `docs/plans/phase-20.md`; its report `docs/reviews/p20-plan-report.md`; roadmap section `docs/plans/roadmap-2.md:163`
- Review: `docs/reviews/p20-review.md`, brief `docs/briefs/p20-review.md`

## Lessons and notes
- Planned beside phase 19 since Guy raised the agent limits (2026-12-24 19:45). Phase 19 decides only whether video takes every frame.
- For the lanes (from S0's report): a guest exit calls `self.close()` inside `_run_reply`, also under `run_quietly`, so L1's deferred close must cover it; `_split._stop_request` is "" while a part loop runs and None otherwise;
  `nfc_wait_searching` in a callback returns 0 when the guest already searches (a gap in the plan). For phase 21: `changed("reg")` carries a stopped-thread id that `set_reg` refuses.
