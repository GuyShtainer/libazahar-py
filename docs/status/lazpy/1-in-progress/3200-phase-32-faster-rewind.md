---
id: laz-3200
title: lazpy
order: 3200
kind: phase
page: Next version, 1.10.0: faster rewind
hours: phase-32
---
# Phase 32: faster rewind, and its release

## What it is
One new core, lazpy.8: 1.9.0's plus patch 0037 (lighter in-memory states), which is built, tested and legally looked at on branch `p30-states` (35279b2a).
Then the release route of phase 31. The push and the publishing need Guy's own word each.

## Exit gate
1.10.0 is public, and it installs from GitHub on the Mac and the PC.

## Evidence
- 2026-12-26 14:37 opened. Guy, 2026-12-26: "Than why did you stop?", and earlier the same day: keep working until the backlog is done. Row S1 passed (laz-2590). `p30-states` joins `main` without a conflict (trial merge).
- 2026-12-26 14:37 the planner runs (opus, brief `runs/p32/brief-plan.md`); it writes phase 32's plan file.
- 2026-12-26 14:42 the plan is written, Rev 0 (`docs/plans/phase-32.md`): packing level 1, core lazpy.8, ABI 13 and protocol 10 stay. Its one review runs (opus, result `runs/p32/plan-review.md`).
- 2026-12-26 14:42 step 0a done: the PC fixture v1.9.0 is copied to D:/lazpy/p32/fixture-v1.9.0, 6 files with equal sums.
- 2026-12-26 14:48 the review came back GO WITH CHANGES (0 blockers, 7 SHOULD, 7 NIT; `docs/reviews/phase-32-review.md`); all worked in as Rev 1. Step 0b (release scripts, draft texts) runs: sonnet, brief `runs/p32/brief-0b.md`. Step 1, the merge of `p30-states`, starts on `main`.
- 2026-12-26 14:51 step 0b done (report `runs/p32/report-0b.md`: scripts parse, 20 dry cases right, the planted fault refuses). Step 1: `p30-states` merged with lazpy.8 and 1.10.0; make, check, test-version, test-host, mic-gate pass; fast tests 1765 passed, 0 failed, 30 skipped.
- 2026-12-26 15:01 step 2 done: source audit of v1.9.0..f734cf75: may become public, 0 BLOCKER, 2 SHOULD (two texts, fixed), 4 NIT (`runs/p32/audit-source.md`). Left for the next core change: the notice in 0000 that still says "appends -lazpy.3". Step 3: the Mac release core builds in `rel32` from f734cf75.
- 2026-12-26 15:15 step 3 done: the Mac release core (694e04be, built from f734cf75, no fault switches). End to end 39 PASS, 1 SKIP, 0 FAIL, golden equal; seven state files 21 passed, 0 skipped (old fixtures, crossing with lazpy.6, rewind, memory); fixture v1.10.0 made. `gate_f2`: the first run had one red, saving a state took 2.58 s against a limit of 2.5 s at load 28; run again at load 13: 0 FAIL (1.57 and 1.98 s). NOTICES.md made from this build: 40 patches. Logs: `runs/p32/gates/`.
- 2026-12-26 15:35 step 4: Guy, question box: "Push the branch (Recommended)" (13 commits to `release-1.10.0`, GitHub's builds, later fixes to that branch before the release; nothing published). Pushed: P1 = 6194d663, key scan 0 hits, pushcheck 0 FAIL. GitHub's runs: core-win64 51955161994, host-bin 51955165125, test-windows 51955146634.
- 2026-12-26 15:36 Guy: "Stop asking. Push always". Pushes in this project need no question any more, after clean checks. Making a release public is still his word.
- 2026-12-26 15:59 step 5: GitHub built P1 6194d663: core-win64 51955161994, host-bin 51955165125, test-windows 51955146634 all success; the three files attested, source-check 13 PASS, 0 other.
- 2026-12-26 15:59 step 7, first half: first staging rc 0, 14 files (runs/p32/stage1/v1.10.0); pins.py set tools/fetch.sh to v1.10.0 and lazpy.8; fetch_fallback 15 passed, 0 failed; the fetch tests 44 passed. Not committed yet: it goes into P2.
- 2026-12-26 15:59 step 6: PC first look on GitHub's DLL and host, BAD=0: end to end 39 PASS, 1 SKIP, 0 FAIL, golden equal; fixture tests 3 passed, state tests 3 passed; the v1.10.0 fixture made (runs/p32/pc-look.run).
- 2026-12-26 15:59 step 7: "Tested" texts and pins = P2; the text gate leaves history lines only.
- 2026-12-26 16:02 pre.sh refused P2: release_check's fixed sentence on Windows speed figures (WIN_PIECES) was no longer true with 1.10.0's figures. Sentence corrected in the check, the notes and STATUS; P2 is the commit with this line. History needles: 37 hits, the same as accepted for 1.9.0.

## Pointers
- Plan section: `docs/plans/phase-32.md`; what 0037 is: `docs/plans/roadmap-3.md` section 4.2
- Review: `docs/reviews/phase-32-review.md`

## Lessons and notes
- Lessons of the last release: laz-3100.
