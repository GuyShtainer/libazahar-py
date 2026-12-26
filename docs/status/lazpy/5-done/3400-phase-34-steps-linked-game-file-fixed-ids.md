---
id: laz-3400
title: lazpy
order: 3400
kind: phase
page: Next version, 1.11.0: button steps in one line, one shared game file, runs that repeat
hours: phase-34
---
# Phase 34: steps, linked game file, fixed console ids

## What it is
The building phase of 1.11.0, no new core. Lane A: the live step language for plain scripts. Lane B: big files linked in and left out of states, and
fixed console ids. Lane D: the guide. The lanes run one after another, then one as-built review, then one merge into `main`.

## Exit gate
The test plan of phase 34 passes on the joined branch, the as-built review has no open blocker, and the branch is merged (`docs/plans/roadmap-4.md`, section 4).

## Evidence
- 2026-12-26 18:42 started on Guy's "keep building next" (2026-12-26). Lane A starts on branch `p34-a`.
- 2026-12-26 18:51 lane A built, tip da0d9135, core lazpy.8 (694e04be): 61 tests without an emulator, A1 and A1b live, all passed on the Mac. A release sent at once turns A1b red ({0: 3 frames, 8: 2, 15: 2}); A1 alone let it through.
- 2026-12-26 18:51 lane B started on branch `p34-b`, from lane A's tip.
- 2026-12-26 19:04 lane B built, tip e8e3df71, core lazpy.8 (694e04be): 83 tests without an emulator, 8 live (B1, B2, B3 twice, B5, the state tests), all passed on the Mac; the planted faults of B2 to B5 went red. Its first live run found a normal boot forgetting its linked files; fixed. Lane D (the guide) started on `p34-d`.
- Correction: step 0 ran on the main folder's old `build-core` (lazpy.5), not on 1.10.0's lazpy.8. Row B6 repeats it on the released core with two fixed and two random runs (`runs/p34/live2.sh`, results in `runs/p34/out/go-released.log`).

- 2026-12-26 19:06 B6 on the released core (Mac): two boots with `fixed_ids=True` met the same Patrat, male, level 2, at frame 725, both screens byte-identical to step 0's fixed runs. Two random boots: Patrat male level 2 at frame 755, Purrloin female level 2 at frame 875. So random ids can meet the same Pokemon by chance, on another frame.
- 2026-12-26 19:06 B7 (tip b3998a13 on `p34-b`): 1 passed, on the released core. `press Y 5` is 6 frames (5 held, 1 for the release).
- 2026-12-26 19:12 lane D built (the guide, tip edf0310d), joined into `p34-b`. `Wireless(...)` now refuses two copies made with `fixed_ids=True` (f3f83e36; its test was red without the check). The new example ran on the released core on the Mac: ok.
- 2026-12-26 19:12 Windows, tip 28d90e84: B1, B2, B3 passed (3 passed, 1 skipped, 1 deselected); B7 passed three times of three; the planted fault of B2 went red on the state's own `log.txt`. The first tries failed for faults of the test, not of the library: a payload without `host/options-default.txt`, no `USERNAME`, the planted file left in the PC's tree, and fixed waits.
- Measured: on the PC the test app's file calls take real time while the emulator runs on at about 700 frames a second, so 30 to 100 frames and more pass and a short press is missed, with or without linked files. On the Mac no frame passes. The tests now follow the app's loop counter or its log; the guide has a warning (10a).
- 2026-12-26 19:15 as-built review: BLOCK, 4 blockers (breakpoints lost after a plain load; a linked source deleted by a boot on its own SD folder, or by a save over the state that holds it; a user's files in `<workdir>/links/` deleted), 3 should-fix, 3 notes. Report `runs/p34/review.md`.
- 2026-12-26 19:24 all ten answered in 0e4c0b98 on `p34-b`. The private folder is now `<workdir>/libazahar-links/`. The new tests: 9 red on the old code, green on the new. Fast tier 1827 passed, 2 failed (a test's stand-in for `_boot` with too few arguments, fixed since: 6 passed); live on the Mac 6 passed. Windows was not run again after the fixes; the full suite of phase 35 covers it.
- 2026-12-26 19:28 re-check: SHIP WITH CHANGES, nine of ten closed. Open: `run --leave-links-out` without `--state` wrote the seed over a source on its own SD card before it refused; two Linux faults in the tests; a parent folder that may not be read. Report `runs/p34/review2.md`.
- 2026-12-26 19:30 all fixed in caac18f9 on `p34-b`: 2 new tests red on the old code, 146 passed on the new (links, steps, command line, debug files); docs_check clean.
- 2026-12-26 19:33 merged to main in 3492ef72. The fast tier on caac18f9: 1831 passed, 23 skipped, 0 failed (four parts at once, 4 minutes instead of 6); the skip check named one test, skipped because the run was at low priority; run again at normal priority: passed. Windows runs the final code in the full suite of phase 35.

## Pointers
- Plan section: `docs/plans/roadmap-4.md`, section 4
- Review: `runs/p34/review.md` (BLOCK, answered); re-check brief `runs/p34/brief-R2.md`, report to `runs/p34/review2.md`
- Briefs: `runs/p34/brief-A.md`, `brief-B.md`, `brief-D.md`

## Lessons and notes
- Main's row B7, `test_p34_cli_live.py` in the tests of `p34-b`: `run --steps --leave-links-out`, then `run --state` and a live session from that state, on the real core (the lanes had only fakes for these).
- PC job: pytest on `test_p34_links_live.py` of `p34-b` with `-k "b1 or b2 or b3"`: 3 passed, 1 skipped, 1 deselected expected; then the plant of B2 (`_links.Store._copy_tree`, `os.link` for `shutil.copyfile`: red). Files and memory: lane B's report, "For main".
- For the review: `rewind=` with linked files is refused on Linux too, where files are plain copies; an older `.links` comes back after a refused save; the changed-source line of `run --sd-link`, the rewind refusal of `load_state` and the path in error texts have no test.
- Not proven yet, for the review and phase 35: a live run of the `run --steps` command, `do` with until, home, motion or shot on an emulator, Windows, the full suite.
- Emulator tests in a worktree: `/usr/local/bin/python3` (the shell's first python3 has no pytest) and the released core from `dl/lazpy-core`.
- Main's own rows: B6 (step 0's recipe once more through the new option), the PC job, the join.
- The old `--sd-link` on Windows still hard-links the owner's own file. It is documented 1.x behaviour; it stays in 1.11.0 with a plain warning unless Guy says otherwise.
- A lane's gate must hold the tests of every function it edits, not only its own new file: the lost breakpoint line and the `_boot` stand-in were red in older test files that neither lane ran. One fast tier (6 minutes) belongs before the review.
