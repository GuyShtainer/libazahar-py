---
id: laz-2700
title: lazpy
order: 2700
kind: phase
page: Release 1.8.0
hours: phase-27
---
# Phase 27: release 1.8.0

## What it is
A new core and host for both systems, by the route of `docs/plans/phase-14.md` with phase 17's changes.

## Exit gate
Those plans' gates.

## Evidence
- 2026-12-24 23:32 brief of the plan written (`docs/briefs/p27-plan.md`); the plan is being written beside phases 25 and 26. The release itself waits for both and for 1.7.0.
- 2026-12-24 23:43: plan rev 1 written (docs/plans/phase-27.md, report docs/reviews/p27-plan-report.md), its review started. Choices Guy could flip: the push goes to a branch `release-1.8.0` first; the Windows core comes only from GitHub's build; the Mac core of phase 25 is carried over; one full suite per machine; 1.7.0 goes out first.
- 2026-12-24 23:51 the review is in (`docs/reviews/p27-review.md`, opus a70b699dcf3290333): go with changes, 1 blocker, 14 SHOULD, 8 NIT, all accepted. The planner makes the one revision and the lane briefs.
- 2026-12-25 00:00 the revision is in (`docs/plans/phase-27.md` rev 1, report `docs/reviews/p27-rev1-report.md`): all 23 findings checked and taken, four came out different from the review. Green light. Licence sweep of the 36 patches by the planner: 0 gaps. Lanes N, T1, S and T2 started (`docs/briefs/p27-lanes.md`); T1 and T2 from `p25` 38e936fd. D waits for phase 26's texts. Hours not measured: 6 to 8, plus 1 to 1.5 for the lanes (estimate).
- 2026-12-25 00:03 lane N is done (sonnet aab03ace1e035aae1, `docs/reviews/p27-n-report.md`): "36 patches, 23 files made, 65 changed, 0 gaps" at `p25` 38e936fd; the planted gap was found. One wrong notice, no licence gap: patch 0026 (the base patch, on `p25`) writes "patch 0040 (sleep messages)" into `applet_manager.h`, which patch 0040 never changes. Run the sweep again on the commit the release core is built from.
- 2026-12-25 00:03 lane T2 is read and merged into `p25` (1b244357; sonnet a71fe1bffe45dc111, `docs/reviews/p27-t2-report.md`): the clone check knows the kept lazpy.5 core, ten app files, three workflows and the skip lists. After the merge: 43 passed in 3.47s, skip check 30 of 30; the lane's planted fault was red. Not run: a real clone, the live workflows, Windows, Linux.
- 2026-12-25 00:05 lane T1 is read and merged into `p25` (80bb2434; sonnet a497ce0be59f2c93c, `docs/reviews/p27-t1-report.md`): `mkrelease.sh --host-mac-local` in inherit mode, and the release check compares the "no attestation" words of SOURCE.md and the notes. Self-test 91 of 91, planted fault red. It also repaired a case that was red on `p25` before (87 of 88). No staging was run.
- 2026-12-25 00:09 lane S is in (sonnet ad4648515f8e2eb85, `docs/reviews/p27-s-report.md`): release scripts in runs/p27, "test-dry: 18 cases, BAD=0", one planted fault red; nothing reached GitHub. Not run: the full gates, staging, both clones, the real upload. After 1.7.0: read p3.py, vars.sh and pins.py again beside runs/p24; take p24's per-hit history list and the digest in the ok files. Decision by main: the notes lose "(not yet released)" before the public step, not after it, as in the 1.7.0 scripts.
- 2026-12-25 00:39 lane D (release notes of 1.8.0, sonnet acb4134ea8986dcdf) started from `p26` f32b4e0e, worktree `p27-d`.
- 2026-12-25 00:41 lane D is read and merged into `p26` (1a1e3337, `docs/reviews/p27-d-report.md`): the notes pass the wording check, one planted fault red. Gaps: Mac core and gates and old states (step 4), Linux and attestations (7), Windows core (8), fresh installs (11). Writes to code ARE in 1.8.0 (the host does them, USING 12a); only the core patch for them was cut, so line 165 of the plan means that patch. STATUS.md on `p26` lacks "No Windows speed figures except the cost of pictures."; main has it and it must survive the merge.
- 2026-12-25 08:21 clean-up with Guy's word "Move to Trash (Recommended)": of the 52 waiting rows, 15 are still used by gates, tests or releases and stay with a new owner; the rest and five old parts of runs/p9 go to the Trash.
- 2026-12-25 10:09 1.7.0 is public and its last texts are pushed (b8d94afd), so step 1 is open. Checked: `p26` 15f870d3 holds `p25` and `p26-v` and not 986afbdd; a trial merge into `main` (nothing written) conflicts only in README.md and docs/storage/in-use.tsv. From the merge until step 14 nobody pushes `main`. runs/p27 against runs/p24: the ok files of p27 hold only HEAD, not the digest of SHA256SUMS; p3.py there must be checked against the texts after the merge.
- 2026-12-25 10:13 step 1 done: `p26` is merged (c9116b04). Against 15f870d3 the code differs only in tools/fetch.sh (1.7.0's pins), so the core and its gates are carried: `runs/p27/source-check.sh` on `core-180`'s build.inputs is all PASS (head an ancestor, clean, 37 of 37 patches, same source file). Deviation from the plan: 2500 is still open, for quiet-Mac timings only.
- 2026-12-25 10:13 step 2: version 1.8.0 in the two files; README, STATUS, USING and the notes say "from 1.8.0", the wording gate finds nothing. Host build, `make check`, test-version and test-host pass on the merged tree. All eight app targets build; the apps are in runs/p27/apps with sums.txt. Four of the seven `.3dsx` equal `core-180`'s, the other three differ in the folder path compiled into them.
- 2026-12-25 10:15 the checks around fetch.sh: 63 Python tests passed; `tests/fetch_fallback.sh` had 7 of 15 cases red, for two reasons. The test still named lazpy.3's zips. And macOS's own curl 8.14.1 exits 0 after a failed download when `--retry` is given (measured: rc 0 with it, 22 or 37 without, no file written), so fetch.sh said "SHA256 MISMATCH" in place of "download failed" and never fell back for the test app. v1.7.0 has this fault; the sha256 check still stops every wrong file. fetch.sh now looks at the file too, and the test reads the zip names from fetch.sh: 15 of 15.
- 2026-12-25 10:16 step 2's commit is 71e08cd0 (the release candidate C; not pushed). Step 5, the source audit of v1.7.0..71e08cd0, runs (opus a1cbaf00facfc1486, brief `docs/briefs/p27-audit-source.md`, report `runs/p27/audit-source.md`). The quiet-Mac script runs beside it (log `runs/p25/quiet/out.log`, ends by itself after 8 hours); its host is `main`'s new build (ABI 12).
- 2026-12-25 10:22 step 5: the source audit says SHIPPABLE for 71e08cd0 (0 blockers, 8 notes; report `runs/p27/audit-source.md`). N1 to N6 and the texts of N7 are fixed in words only (no core, host, Python or tool file changed); the title and the figure gaps wait for step 9, NOTICES.md for step 4.
- 2026-12-25 10:41 step 6: Guy, question box: "Push the branch (Recommended)". `push.sh p1`: key scan 0 hits, push check 0 FAIL; origin's `release-1.8.0` is a58a940f (P1), `main` there unmoved. Both builds started.
- 2026-12-25 10:43 steps 3 and 4: the Mac core e0cce535… is carried. Between its head 15f870d3 and P1 only the version line, tools/fetch.sh and tests/fetch_fallback.sh differ in the code, so its full suite and end-to-end check count. NOTICES.md is made again from its build: all 37 patches named. Its fixture v1.8.0 is in runs/release-fixtures ("fixture ok: 2126.2-lazpy.6"). Open from step 4: gate_f2's two time bounds, on a quiet Mac.
- 2026-12-25 10:43 step 8's job is ready: runs/p27/pc/job.sh (live files of 25 and 26, connect, end-to-end, fixture), payload by runs/p27/after-ci.sh, which also checks where GitHub's files come from.
- 2026-12-25 11:06 step 7: core-win64 (51757018200), host-bin (51757021316) and test-windows (51757030154: 1686 passed, 89 skipped on Python 3.10 and 3.14) are green at a58a940f. runs/p27/after-ci.sh: the DLL and both host zips are attested for that commit; source-check 13 PASS for both cores, 0 other. The PC job of step 8 started.
- 2026-12-25 11:07 step 9a: first staging, 14 files, from f0150ca1; `pins.py --check`: all edits match.
- 2026-12-25 11:12 step 8, the Windows PC with GitHub's DLL (6df1bca3…) and host (abi=12), log runs/p27/pc.out: test_p25_live 17 passed, test_p26_live 14 passed, test_p25_connect_live 2 passed (186.67 s), end to end 39 of 40 with 1 skip and the golden record equal, fixture v1.8.0 made (win32, 2126.2-lazpy.6), test_release_fixture 2 passed (v1.6.0 and v1.8.0); guard quiet, BAD=0.
- 2026-12-25 11:13 step 9b: pins written from the first staging's sums; tests/fetch_fallback.sh 15 passed; notes and STATUS carry the figures. Open: the Linux line (run 51760247654). Licence credits since 1.7.0: no new third party (diff of both NOTICES files: patch lines, our own files, one sentence).
- 2026-12-25 11:16 step 7, Linux: run 51760247654 failed at a58a940f in one step only, "only the allowed skips": the host builds, C tests 308477 checks 0 failed, fast Python 1736 passed, 39 skipped; 16 of those skips were not in linux.txt (phases 20 and 22: no devkitARM, no ffmpeg, one Windows-only). So its second job (builds lazpy.6 on Linux and runs it) never started. Added: the 16 to linux.txt; the camera test of phase 21 and the files-app test of phase 23 to linuxlive.txt and winlive.txt, found by reading the tests, not yet seen in a run. Only these three lists change, no test and no code, so the proofs of steps 3 to 8 stand. The one retry the plan allows starts from the commit with this line; runs/p27/p1.sha stays a58a940f.

## Pointers
- Plan section: `docs/plans/roadmap-2.md:327`
- Review: none yet (the roadmap's: `docs/reviews/roadmap-2-review.md`)

## Lessons and notes
- From Guy: the word to push and the word to publish.
- 2026-12-25 01:21 what worktree `core-180` needed for the gates: links to `vendor`, `dl/azahar` and the other `dl` folders (its `dl/azahar-src` is its own), to runs/p9, p16, p17, release, p25/core-lazpy5 and the older fixtures; real folders runs/p27 (scripts copied, `BUILD_DIR=build-core`, `PY` = the venv in runs/p22, because the system Python has no capstone) and runs/release-fixtures; all seven test apps built there (`LAZ_MAKEROM` = the toolkit's makerom for `testapp-files`).
- The lists in tests/data/allowed-skips for GitHub's optional jobs (linux, linuxlive, winlive) are only read there: a phase that adds a test with a skip adds its row in the same commit.
- `tests/fetch_fallback.sh` is in no suite and no GitHub job, so it stayed red unseen since lazpy.4: run it by hand whenever fetch.sh changes, and again after step 9b's pins.
- `tools/build-core.sh` has the same curl line; it stays as it is until the next core, because a change there voids the core. The missing file stops it at the next command.
