---
id: laz-6300
title: lazpy
order: 6300
kind: phase
page: The next new features, chosen and planned on your word of New Year's night
hours: phase-63
---
# The next features: choose, plan, build

## What it is
Guy on 2027-01-01, about 02:25: "preplan the next features you can add. i approve right away. good night!"
One opus plan: a short roadmap of the features most worth adding, in order, and the full plan of the first phase. One opus
review, the revision, then it is built without asking again. It comes after 1.20.0 and the pad release (laz-6100).

## Exit gate
The roadmap and the first phase's plan are reviewed and revised; the phase then sets its own gate for the build.

## Evidence
- 2027-01-01 02:25 Guy's word written down; planner brief `runs/p63/briefs/P.md` (writes `runs/p63/roadmap-7.md` and `runs/p63/phase-63.md`).
- 2027-01-01 02:34 Plan written (opus, 02:25 to 02:33): phase 63 library only (variables by C name, `wait_until` for a variable or a stored picture, a pytest helper); 64 new core with laz-6200 first, then stop at a chosen service or system call; 65 sound check and free-memory watch; 66 several consoles from the command line. Riskiest: reading the debug information in plain Python; step 0 compares it with GDB. The review (opus) started 02:34.
- 2027-01-01 02:38 Review (opus, 02:34 to 02:38): ACCEPT WITH CHANGES, no blockers, 8 majors, 14 minors, runs/p63/review-63.md. The planner revises and writes the lane briefs.
- 2027-01-01 02:45 Lessons of this block: headless-host-run-lessons.md, "The last texts before a release's installs, and planning a variable reader".
- 2027-01-01 02:46 Revision done (opus, 02:38 to 02:45): all 22 findings taken, 7 tests. Lanes V and PX (sonnet) started.
- 2027-01-01 18:31 Done: 1.21.0 is public (v1.21.0 and its 18 files at ac05598a). It installs from GitHub on the Mac and the PC up to the quickstart (runs/p63/rel/gh-install.run, rc 0), GitHub's live test and its Linux test of the published files passed (run 53164593061), the closing texts are on main (a12ca598) and release-1.21.0 is deleted on GitHub.

## Pointers
- Plan section: `docs/plans/phase-63.md`, `docs/plans/roadmap-7.md` (the briefs cite the copies in runs/p63 by line)
- Review: `runs/p63/review-63.md`; the answers are section 10 of the plan

## Lessons and notes
- His approval covers planning and building these features. It does not cover deletes, legal decisions, accounts or steps on
  the consoles; publishing a release follows his standing word once every gate passes.
- 2027-01-01 02:57 Lane V is done and merged (an earlier commit; an earlier commit, an earlier commit). Step 0 passed: on testapp.elf 294 variables (250 needed) and 1227 paths equal to GDB, 0 different, 14 refused with a reason; C++ as DWARF 4 and 5 85 equal, with -flto 81 equal; 0.06 to 0.3 s, 3.7 MB. 4 tests passed in the lane, three red proofs. Not proven yet: nothing ran against a real Emulator (lane W's T5 does); structs only declared and split or zstd debug data have no test. The joint run comes once, after PX is merged. Report with the guide's text: runs/p63/V/report-V.md.
- 2027-01-01 03:02 Lane PX is done and merged (an earlier commit; an earlier commit, an earlier commit): stored pictures (ScreenIs) and the pytest helper. 3 tests passed without an emulator and one on the real core (5.5 s), two red proofs. Differs from the plan: the live test also asserts that the app's frame number is over 300, so that a boot in place of the state is seen. Not run on Python 3.10 (none on this Mac): the PC's install does that. Report with the guide's text: runs/p63/PX/report-PX.md.
- 2027-01-01 04:08 Lane W started in worktree 63-w from an earlier commit (V, PX and the worn pad are in it), protocol 20.
- 2027-01-01 04:30 Lane W handed back at 04:30: `emu.vars`, `wait_until`, `live var`, `live wait-until` (protocol 20), names and guide; commits an earlier commit, an earlier commit, an earlier commit; T4, T5 and T6 passed, each with its red proof; 611 not-slow and 18 live tests of the touched code passed after one text over 8 KB was cut and one old core copied in. Measured: one look at a picture costs 0.64 ms; a picture wait that looks at every frame 1.65 ms a frame against 0.27 for a plain run.
- 2027-01-01 04:30 As-built review of V, PX and W together started (opus, runs/p63/briefs/R3.md).
- 2027-01-01 04:48 As-built review (opus, runs/p63/review-built.md): GO AFTER FIXES, no blocker, four shoulds, all in its patch: a null pointer with a large index gave a value; a bare name took another file's static when its namesake was compiled away; a wait for a C `float` == 0.2 was never met; a value the variable cannot hold ran every frame instead of being refused. Ruling: the patch is taken whole, the lost words in AGENTS.md come back, two fast tests are added (`live var` and `live wait-until` in a working session; the pytest helper closes its emulators). Not checked by the review: a real core, Python 3.10, Windows, pytest-xdist.
- 2027-01-01 04:48 Fix round and the full run started (runs/p63/briefs/F3.md).
- 2027-01-01 05:20 Fix round done (an earlier commit, an earlier commit, an earlier commit, an earlier commit): the review's patch whole, two fast tests with red proofs. Full run on an earlier commit: 2250 not-slow (22 skipped) and 102 live tests (7 skipped) passed, 0 failed. Merged into 54-int as an earlier commit, code identical to the tested tip. Skipped: 6 GDB tests (the program was not on the path, they run now) and 1 comparison with an older core. Open: the push check against the private word list, and the release (with the worn pad, after 1.20.0).
- 2027-01-01 05:22 The GDB tests the full run skipped, run with the program on the path: gdb.log 4 passed; gdb2.log 2 passed, 29 deselected in 6.57s. Push check with the private word list over phase 63's commits (an earlier commit..an earlier commit): 0 FAIL (runs/p63/push/check.txt). Draft notes of the next release: runs/p63/rel/v1.21.0.md.
- 2027-01-01 15:45 1.21.0 is being prepared: a branch release-1.21.0 on public main 2edbfde0, and the scripts in runs/p63/rel (brief runs/p63/briefs/REL.md). Nothing is pushed by that lane.
- 2027-01-01 16:09 Guy's yes in a card: push release-1.21.0 and publish it once every check has passed. The branch is prepared in rel63.
- 2027-01-01 16:11 Lessons of this block are in the toolkit's run lessons, "Publishing after a cleaned history, and the version after it" (stage after the last text commit).
- 2027-01-01 16:35 Pushed for GitHub's tests: ff0c448a (host builds of Mac, Windows and Linux green, run 53151126139), then d5807238. test-linux on ff0c448a was red with 2,228 passed and 0 failed: three skips of test_addresses_and_sizes_are_gdbs were refused, because the list row ended in a star the checker never matches. Cured in d5807238; the checker now stops on such a row. The 1.20.0 state for the older-state check is made on the PC.
- 2027-01-01 16:53 At d4a575e0 on the Mac: build-mac rc 0; fast 2,252 passed, 20 skipped; p6-slow 9 passed. test-linux on d5807238: 2,228 passed, 44 skipped, 0 problems (its live part was cancelled by the next push).
- 2027-01-01 16:53 test-windows was red on ff0c448a and d5807238 with the same single failure, test_t3_update_and_a_library: the message prints paths with repr, so a Windows path has doubled backslashes, and the test looked for single ones. The test is corrected (ac05598a), the product is unchanged. Lesson: a test that looks for a path in a message printed with repr compares with repr(str(path)); read both GitHub runs of a push, not only the first red one. Installs, GitHub's tests and the audit started again on ac05598a.
- 2027-01-01 16:57 Legal audit of 1.21.0: SHIPPABLE for ac05598a and its 18 files (runs/p63/audit-1.md), no blocker; audit.ok written. Its two record findings are corrected in this commit: records name only commits of the branches in use. STATUS.md says "in preparation" until the release is public: push.sh p3 corrects it.
- 2027-01-01 17:33 Fresh installs of 1.21.0 at ac05598a: Mac rc 0 (16:58); PC rc 0 (17:32), 2,803 tests, 148 skipped, 0 problems, extra tests 39 passed and 4 skipped. GitHub's test-windows is green (run 53154699754).
- 2027-01-01 18:16 1.21.0 is public (18:15, latest, 18 files equal to the staged ones; tag v1.21.0 and main at ac05598a). GitHub's Linux run 53154718829: 2,228 passed and 44 skipped, live part 465 passed and 64 skipped (46:46); Windows 2,156 passed and 116 skipped on both Python versions.
