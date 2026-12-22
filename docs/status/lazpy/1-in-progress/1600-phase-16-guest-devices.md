---
id: laz-1600
title: lazpy
order: 1600
kind: phase
page: Phase 16: fix files after a saved state, audio on the Mac, wireless between copies, camera, NFC tags, Linux
hours: phase-16
---
# Phase 16: saved-state file fix, Mac audio, wireless, camera, NFC tags, Linux

## What it is
Guy asked for all of it on 2026-12-22. Facts first, then one plan, one Opus review, a revision, then the build. Steps: laz-530 (new SD file
after a restore), 1610 audio on macOS, 1620 local wireless, 1630 camera, 1640 NFC tags, 1650 Linux,
1660 a missing licence notice.

## Exit gate
Section 1 of `docs/plans/phase-16-a.md` and of `docs/plans/phase-16-b.md`.

## Evidence
- 2026-12-22 11:30 the one plan review: GO AFTER FIXES, 2 blockers, 10 should fix, 13 small (`docs/reviews/p16-review.md`). All accepted; rulings in `docs/briefs/p16-rev.md`.
  Both parts are being revised. Prep done: `gate_f2.py --extra-names` (checked with the spike's four names, red without them and red when a named one is missing),
  `*.bin` and `*.nfc` ignored, the lazpy.4 Mac core kept in `runs/p16/core-lazpy4`.
- 2026-12-22 11:44 both plan parts revised, no finding refused (`docs/reviews/p16-ra-report.md`, `p16-rb-report.md`). The two agree on patch slots, the 21 core
  exports, ABI 11, live protocol 8 and file order. This is the green light: wave 1 (C1, N, G, H, SD, W1, L1) starts from this commit.
- 2026-12-22 11:49 lane G merged: `_picture_in.py` reads a user's PNG, array or tuple for the camera (26 tests, a planted wrong filter turns 5 red), and a live session start now counts 0.9 GB of RAM per copy, not 0.6. A 2048x2048 PNG in the slowest filter takes 15 s on the busy Mac, so USING (lane QL) says: resize a big photo first. The Windows-only exit 13 test still has to run on the PC.
- 2026-12-22 11:59 H merged: host ABI 11, five camera and NFC calls and azh_events, frame_open, AZH_MAX_FIELDS 256. On main: make check, test-host 308378 checks, savedrain and guestbind 0 failed, five pytest files 65 passed 7 skipped. Fake cores only: no real core has run the calls, and make win64 has not run. Lane C2 and P bind to its choices (docs/reviews/p16-h-report.md).
- 2026-12-22 11:59 briefs C2, P, QL, W2, W3, L4, W5a, W5b written, 15 plan holes fixed in the two parts (docs/reviews/p16-ra2-report.md, p16-rb2-report.md).
- 2026-12-22 12:14 the last five briefs are written: step B with the rehearsal, E, W6, L3, R (report docs/reviews/p16-plan-c-report.md, with the gaps it ruled on). Main loop: one wrong name in p16-w5a.md corrected.
- 2026-12-22 13:08 Host code review (a4d0897eb12b2a322, opus): no blocker; report docs/reviews/p16-hrev-report.md; fixes briefed in docs/briefs/p16-hf.md. Brief check (a30a16b0b30d12d59, opus, by reading only): nine later briefs updated, report docs/reviews/p16-brf-report.md; row N10 is now a positive live row because the host empties the outbox after each frame.
- 2026-12-22 13:36 Host review fixes merged (lane HF, docs/reviews/p16-hf-report.md): sized layout call (40 host exports), a refused reset or load changes nothing, a load that worked switches wireless off, a core byte count above the buffer is refused. Four plants red. On the lane: pytest not slow 1212 passed, 23 skipped. On merged main: test-host 309651 checks 0 failed, savedrain, guestbind, netbind, netrun 0 failed, 52 touched Python tests passed. Not run: Windows, Linux, a real core.
- 2026-12-22 13:43 Merged main c5718e3 built and tested on the PC in its own job folder (runs/p16/pchost/out.txt): make check rc 0, test-host 308441 checks 0 failed, 52 ABI, layout and memory tests passed, and the Windows-only exit 13 test passed (1 passed). This closes the two Windows runs owed since lanes G and H.
- 2026-12-22 13:45 C1 had stopped, not waited: its fifth planted fault crashed on a search string that matches three times, before any build. Woken with the cause; four of five faults are red.
- 2026-12-22 15:07 Full suite on merged main 77e8c33 (14:08-14:46, runs/p16/main-suite.log): 1395 passed, 4 failed, 42 skipped. Rerun of the two files after `make build/mic-gate`: 5 passed, 1 failed.
  The three microphone failures were my script: the helper `build/mic-gate` was older than the host library. The one left is `test_state.py::test_state_boot`, red twice on its time limit only
  (7.88 s, then 13.43 s; limit 2.5 s). Inferred, not proven: machine load. In the same test the plain boot, which uses none of the new code, took 14.27 s and 38.27 s instead of about 5 s, and
  the Mac had no idle CPU and 143 MB of unused memory. Owed: one run of `tests/python/test_state.py` on a quiet Mac.
- 2026-12-22 15:44 lane P (Python camera and tag calls) is building from 87e9d67. The core part of the final review is taken forward (`docs/briefs/p16-rcore.md`), because a core fault found after step B would cost a second rebuild on two machines.
- 2026-12-22 15:56 core patches reviewed before the rebuild: GO AFTER FIXES. One blocker in 0023 (two networks in one group mix; with other sizes a write past a heap buffer), three should-fixes there, one in 0021; 0022 and 0025 sound; wireless opens no internet socket (read, not traced). Lane fix does the fixes (docs/reviews/p16-rcore-report.md)
- 2026-12-22 16:14 core review findings closed: B1, S1, S2, S3 and nit 1 fixed in patch 0023 (branch p16-w2, tip 72e22c5), S4 in patch 0021 (on main; compiled, not proven live); three related faults found and fixed. Four copies in two networks each hear only their partner, missing 0, bad 0; the old core mixed them or died. Report: docs/reviews/p16-fix-report.md. A short re-check runs (docs/briefs/p16-recheck.md).
- 2026-12-22 16:20 Re-check of the wireless fixes (opus, docs/reviews/p16-recheck-report.md): GO AFTER FIXES. The blocker and the other old findings are closed; three small new ones (a spectator does not hear clients, clients are not told that another left, two impossible sizes are accepted), shown in a model, not in a core. All three ruled in; lane fix2 builds them (docs/briefs/p16-fix2.md).
- 2026-12-22 17:09 First Windows run of the phase 16 fast tests, on the PC at branch tip f6942fa (camera and tag commands, protocol 8): make check and test-host green (308441 checks, 0 failed), 1316 passed, 6 failed, 30 skipped (runs/p16/pcfast/out.log). One failure was the PC's free memory (3.9 GB, the test needs 4.7 GB; passed alone later). Five were tests of the Linux folders and the notices script that assumed a Mac: fixed on main, 40 passed, 1 skipped on the Mac and on the PC. `tools/mknotices.py` now reads a path with a space in a dependency file; its new test fails on the old script.
- 2026-12-22 17:11 All phase 16 core patches (0021, 0022, 0023, 0025) apply together with no fuzz and build as lazpy.5 on the Mac (27 min). Proven on that rehearsal core, runs/p16/reh/azahar_lazpy_libretro.dylib: 25 + 21 exported names, 20 camera and tag live tests, 4 old-state tests (a lazpy.4 state loads), phase 13 end to end 31/32 PASS, 1 SKIP, 0 FAIL, golden equal. Not proven: the wireless calls on this core (W5b), a link-time optimised build, Windows. Report: docs/reviews/p16-reh-report.md.
- 2026-12-22 17:21 Camera pictures and tags work in the run command, in live sessions and in recipe replays (live protocol 8), with the docs. Lane gate: 1333 fast passed, 10 live passed, plants RED. The legal review's sentence is in USING word for word; docs_check excuses only that sentence. Found, not fixed: after start --no-wait against an older holder, the command-line live do does not check start flags (Python does). If the PC runs emulator tests before step B, w7.txt needs the test_p16_live_live line in the report. Nothing ran on the PC. Report: docs/reviews/p16-ql-report.md.
- 2026-12-22 17:47 full suite on main e0b6ae9 (camera and tags merged in run, live sessions and recipes): 1515 passed, 64 skipped, 1 failed (test_state_boot, also red at 15:07; to be run alone on a quiet Mac). Log runs/p16/main-suite.log.
- 2026-12-22 18:17 `live do` and `live shot` on the command line now give an old holder's session the restart message, as Python's do() and shot() do. Red without the fix (2 failed), green with it; every fast test file that names live: 860 passed, 1 failed. That one, test_a_do_longer_than_the_idle_limit_is_not_cut_off, also fails on the unchanged code (1 of 3): its idle limit of 1 s was shorter than the start of the next command under load. Limit now 4 s, step 6 s: 3 of 3 at load 45.
- 2026-12-22 18:20 lane e part one merged (abc1f49): end-to-end checks 33 to 38 on the rehearsal core, Mac. 6/6; two full --phase 16 runs 37/38 PASS, 1 SKIP, with an equal golden; --phase 13 equal, 31/32, 1 SKIP. Both must-fail runs fail as wanted (old core 0/6; planted file name in the state found). Not covered: the PC, the final core, checks 39 and 40. Report: docs/reviews/p16-e-report.md
- 2026-12-22 18:27 step B steps 6 and 7 are ready on branch p16-freeze (8ba9c0c lazpy.5 in the pins, the version patch and the release check, self-test 66 of 66; 39ce476 a core without the new calls now fails the live tests under LAZ_REQUIRE_EMULATOR=1, skips with p16_core named optional; both seen on the lazpy.4 core). Not merged, fast suite and host build not run on it. Until the next release a fresh clone with the published core and self-built apps fails the phase 16 live files under that variable; that is expected.
- 2026-12-22 18:42 step B step 8: the Mac's lazpy.4 core is the same file in build-core and runs/p16/core-lazpy4 (sha256 5575281920d6...), and the published Windows lazpy.4 core lies beside it (sha256 e0b8d4f5f01cfa89a9d6c986fe553071a517abf1ddaca8941de2bc57104dc7d3, from fetch.sh, zip verified); it is also on the PC in D:/lazpy/p16/core-lazpy4 with the same sha256, so step 8 is done. p16-freeze: make check, make, test-version and test-host all exit 0; its fast suite is open.
- 2026-12-22 19:35 p16-freeze merged (tip b572ebc): core lazpy.5 in the pins, the version patch and the release check. Full suite on that tip with the rehearsal core, load 50 to 77: fast 1400 passed, 19 skipped, 0 failed; slow 215 passed, 21 skipped, 5 failed. Four of the five were the many-copy wireless rows, red on every run because `build/testapp-uds` in the main checkout was built at 12:55 and its source got `id=`, `seats=`, `spec=`, `to=` at 16:10 and 16:30; with the app rebuilt all 16 wireless rows and the 3 tone rows (skipped before: no tone app) pass. The fifth is `test_state_boot` (18.5 s, limit 2.5 s, load over 60), still owed a quiet Mac, with the two memory rows that skip above load 10. Logs runs/p16/stepb/sf-*.log, uds-*.log.
- 2026-12-22 19:46 step B steps 9 and 10, the Mac: core lazpy.5 built from 87cd326 in 10 minutes (19:35 to 19:45). build.exit 0, clean=yes, 25 patches, 21 `lazpy_` names, the core itself answers `2126.2-lazpy.5`, sha256 35053e45168a4019409a7bd33262cf119b7e295a7a53c9b47e66341cc2d09297. NOTICES.md made from this build: patches 0021, 0022, 0023 and 0025 and their six new files are in it; amiitool, bimg and the glslang C interface are still credited. (The version text is in the file as two strings, `2126.2` and `-lazpy.5`: `strings` never shows it whole.)
- 2026-12-22 20:00 step B part 3 on the Mac's core lazpy.5, 19:46 to 20:00, load 26 to 47: G2 28 passed, 0 failed. G3 old states: v1.0.0, v1.4.0 and v1.5.0 load (3 passed), state paths 4 passed; no state was refused. G4 6 passed, E2E 10/10 PASS, phase 13 golden equal, 31/32 PASS, 1 SKIP, 0 FAIL. G5 camera and tags 20 passed, live 3 passed, wireless 16 passed, gate_p16_c 13 passed, nothing skipped. G1: all rows pass but `r2 t_state` (3.50 and 2.74 s, limit 2.5, at load 32); owed: one rerun at a load under 10, beside the old core. G6 (the whole suite) waits for the merge of lanes e2 and w6, so that it runs once, on the final tree.
- 2026-12-22 20:30 Lane e part two, Mac half, merged: checks 33 to 40 on core lazpy.5, twice "E2E: 39/40 PASS, 1 SKIP, 0 FAIL", golden equal; phase 13 "31/32 PASS, 1 SKIP, 0 FAIL"; red seen (dropped packets: missing 8); fast 1400 passed, 0 failed. Report docs/reviews/p16-e2-report.md. Open: the PC run (brief step 5).

## Pointers
- Plan: part A `docs/plans/phase-16-a.md` and part B `docs/plans/phase-16-b.md`
- Brief: `docs/briefs/p16-facts.md`
- Review: `docs/reviews/p16-review.md`; the as-built review comes after step B

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 10:58 Guy: "Id like it if you fix the bug and work on audio capture on mac, along with the bigger features. Ill give you 1 more expensive
  agent along with 6 cheap ones". Taken as 2 expensive and 6 cheap agents at a time.
- 2026-12-22 10:59 Guy: "12 cheap ones". So 2 expensive and 12 cheap at a time.
- No push and no release is granted with this.
- 2026-12-22 the first commit of the wave 1 briefs failed the privacy check (home path in four, a six-group address in one). It was not pushed, and was amended
  before any lane started from it. Cause: planners wrote the main checkout's full path. Cure: briefs say `<MAIN>` = the first path `git worktree list` prints, and
  `tools/pushcheck.py` runs before worktrees are made from a commit. The first cure script used `sys.argv[0]`, which is "-" under `python3 -`, and so removed
  every hyphen; the texts were restored from the old commit. After a scripted text edit, count the changed lines per file before committing.
- 2026-12-22 19:35 a test app in `build/` is only as new as the last `make testapp-...` there, and pytest does not notice. Sign: the same rows red on every run, and the guest's log (`sys/Azahar/sdmc/uds/log.txt`)
  shows role=0 with a role.txt that has a newer option. Before a full suite in any checkout run every `make testapp*` target there (not `testapp` itself when a golden is tied to its bytes: compare its source's last commit first).
