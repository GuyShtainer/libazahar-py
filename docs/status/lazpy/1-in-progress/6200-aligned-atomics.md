---
id: laz-6200
title: lazpy
order: 6200
kind: phase
page: Stop or warn when an app uses a 64-bit atomic at an address a real console refuses
hours: phase-64
---
# A fault for atomics at a badly aligned address

## What it is
A real ARM11 stops an app that runs `ldrexd` or `strexd` on an address that does not divide by 8. The emulator lets it
pass, so a build with no fault here can stop a console in its first second. Wanted: a switch for each session that raises
the guest's data abort with pc and address, and a count in the session's report; at the least a log line.

## Exit gate
A static 64-bit variable forced to an address ending in 4 and read with `__atomic_load_n`: with the switch on, the run ends
as a data abort whose pc is the `ldrexd` and whose address is the variable; with it off, the run is as before and the
report counts it. Plain `ldrd`/`strd` on a 4-byte address raise nothing. The speed with the switch off is unchanged.
The plan (phase 64) is written and being reviewed: runs/p64/phase-64.md.

## Evidence
none yet

## Pointers
- Plan section: none yet
- Review: none yet

## Lessons and notes
- 2027-01-01 01:07 Asked for by one of our 3DS ports. Seen once on a real Old 3DS (Luma v13.4) as they report it, not measured by us: a 64-bit atomic at 02750554, a data abort with fault status 1 (alignment), pc on the `ldrexd`; the same build ran here with no fault on the New and the Old model.
- The architecture asks the same of `ldrex`/`strex` (4 bytes) and `ldrexh`/`strexh` (2 bytes); nobody has seen those fail on a console yet. Plain `ldrd`/`strd` on 4-byte addresses do work there and must stay allowed.
- Not urgent for the asker, whose build now checks these addresses in the ELF. It needs a core change, so it cannot be in 1.20.0, which carries the unchanged core lazpy.15.
- To decide in the plan: off by default or on; whether the count alone is always on (its cost in speed); the other two sizes, which could be tried on a console together with laz-5600.
- 2027-01-01 02:56 Planning starts beside phase 63 (brief runs/p64/briefs/P.md), covered by the yes Guy gave in advance to the next features (laz-6300).
- 2027-01-01 03:05 Plan written from code only (runs/p64/phase-64.md, 163 lines): the count always on, the stop a boot option and off by default, a stop before a chosen call, a small lcov file as the first thing to drop; core lazpy.16, ABI 19, live protocol 21. Three lanes, 10 tests. Its review runs (brief runs/p64/briefs/R.md).
- 2027-01-01 03:13 Review of the plan (opus): ACCEPT WITH CHANGES, 0 blockers, 7 majors, 14 minors, runs/p64/review-64.md. The gravest: with the stop off, a paired 64-bit atomic at an address % 16 = 12 should crash the emulator itself on the Mac (the host instruction was run and faults; the way through the emulator is only read). The revision cures it in the core.
- 2027-01-01 03:32 Plan revised, all 21 findings taken: docs/plans/phase-64.md; briefs K, L, W in runs/p64/briefs. Found beyond the review: the host swap is in four places, and two more tests pin the old numbers. Lanes K and L start.
- 2027-01-01 03:34 Lane L is done on 64-l (an earlier commit, an earlier commit): the list of call stops, the record of bad atomics, the lcov text; 2 tests passed, both red proofs seen. Not tried on a real ELF or core; not joined before the release of phase 63.
- 2027-01-01 06:25 Lane K is done (03:32 to 06:23, runs/p64/K/report-K.md): an earlier commit, an earlier commit, an earlier commit, an earlier commit on 64-k. Step 0 passed, nothing dropped: counting costs 1.15 and 1.12 % in a loop of 40,000 atomics a frame (about 0.023 ms), and the test app's own scenes do none; the stop is exact on arm64 and x64. C1 to C5: 4 tests passed on the Mac, Windows and Linux; C6 (states of 1.19.0 and 1.20.0) 2 passed on the Mac; all seven reds seen. Open: no quiet run on the PC, no other real app counted.
- 2027-01-01 06:25 K and L joined on a branch of their own, 64-w (an earlier commit), not into 54-int, so that 54-int can still ship lazpy.15. One line of a host test outside the lane's list pinned 79 exports; now 83 (an earlier commit), `make test-host` passes. Lane W started.
- 2027-01-01 06:52 Lane W is done (06:25 to 06:52, runs/p64/W/report-W.md): an earlier commit, an earlier commit, an earlier commit, an earlier commit on 64-w; protocol 21. W1 and W2 passed on the Mac and on Windows, three reds seen; on the Mac 975 tests of 86 files passed, and the 34 that failed or could not start passed or skipped after one real fault was cured (`LiveSession.breakpoint`) and the missing files were there. On Windows no other test file ran; the whole suite has not run. As-built review started (opus, runs/p64/briefs/R4.md).
- 2027-01-01 06:52 Left for the release of lazpy.16: the three core zips, `tools/fetch.sh`, `data/pins.json`.
- 2027-01-01 07:03 As-built review: go after fixes, no blocker (runs/p64/review-built.md). Two faults cured with its patch, an earlier commit on 64-w: call stops were lost after going back, and an alignment stop that stays open showed "load at 0x00". The third is in the core: a read watchpoint on a command buffer together with a call-stop filter stops at the filter's own look and never gets on. lazpy.16 is not released, so it is cured now and not in the next core: brief runs/p64/briefs/K2.md. Then the whole suite once.
- 2027-01-01 07:46 The core fault is cured: an earlier commit on 64-w (patch 0082 reads the request's first word through the page pointer). test_p64_core_live and test_p64_live on the new cores: 7 passed and 1 skipped on the Mac, on Windows and on Linux; the new test C7 is red on the old core. Cores and sha256: runs/p64/K2/report-K2.md; runs/p64/K/cores is out of date now. The whole suite runs: runs/p64/joined.sh.
- 2027-01-01 08:04 The whole suite on 64-w, an earlier commit, with the new core (runs/p64/joined.run): 2252 not-slow and 116 live passed, 0 failed. Skipped: 20 that need Windows, capstone or a normal priority, and one that wanted LAZ_OLD_CORE named. The comparison with lazpy.15 (W2) ran and passed. Built and tested; left is only its release, after 1.21.0.
- 2027-01-01 16:35 Its commits are replayed on the cleaned history: branch 64-x, tip 00653782. The tree equals one merge of 64-w, so no test has to run again for it.
- 2027-01-01 18:17 64-x and 67-l joined into 63-int without conflicts (b2d15113); text, status and map checks pass. The joined tree gets its full test run with the release checks of 1.22.0.
- 2027-01-01 18:38 Lane REL handed back (18:18 to 18:37, runs/p64/rel/REPORT.md): branch release-1.22.0, tip 7f85d881, public main a12ca598 merged; kit in runs/p64/rel. Fast suite with no core 2,198 passed, 79 skipped. Two open lines in check.sh: the result line (written after the gates) and ten old versions of one harmless handoff line. The shipped cores are built by GitHub and build-mac.sh at the pushed commit, as for 1.19.0; runs/p64/K2/cores are only what the tests ran on. Not run yet: gates, pcgate.py and the core part of clone-pc.sh (unused since 1.19.0), the slow tests.
- 2027-01-01 18:40 The 13 old handoff lines in check.sh are harmless (one waiting line in old versions, no private word, no commit id) and accepted in runs/p64/rel/old-history.accepted; only the result line is open. The Mac core build and gates started at 6cfbb19f, before any push.
- 2027-01-01 19:33 Guy in a question card, asked whether to push release-1.22.0 for GitHub's tests and publish 1.22.0 if every check passes (tag v1.22.0, latest release with its files, main): "Publish when passed (Recommended)". His words are in runs/p64/rel/word-push and word-publish.
- 2027-01-01 19:33 Mac core built at 6cfbb19f (sha256 7de43f9466f1...), gates 18:47 to 19:05: 14 of 15 parts rc 0. Red: end-to-end check 8, the reference log, because the test app changed since 1.19.0. Proven: the old app on lazpy.16 gives the old reference; the new app gives the same log on lazpy.15 and lazpy.16; only the tick field differs, pictures equal. New reference committed on release-1.22.0 as af412d66. Left before the push: the core built again at that commit with the same sha256, and check 8 green.
- 2027-01-01 19:36 The core built again at af412d66 has other bytes (sha256 104b92f4819b..., it carries its build time), so the full Mac gates run again on it. Before that: check 8 and 51 reference tests green on it. release-1.22.0 pushed at af412d66 on Guy's word; GitHub's Windows core, Linux core, host and Linux test runs started 19:36 (runs/p64/rel/ci.ids).
- 2027-01-01 20:01 Second Mac gates on the release core (sha256 104b92f4...): 14 of 14 rows rc 0, 19:36 to 19:55. GitHub's builds fetched and staged (18 files), pins committed (c2143524). The saved-state test, which no gate row runs, was run by hand on that core: 4 passed, 1 skipped. The PC has the saved state of the published 1.21.0.
- 2027-01-01 20:13 1.22.0 staged at c01b0fa6 and pushed; GitHub's tests, both installs and the legal check run. Lesson: NOTICES.md must be made again whenever a patch is added, before the first staging. Done late it changes the Mac core zip, so the pins in fetch.sh and pins.json, and the comparison staging, all had to be made again (two more stagings). The core itself is the one the 14 Mac gates ran on (sha256 104b92f4).
- 2027-01-01 20:20 Legal check of 1.22.0 (opus, runs/p64/audit-1.md): shippable, no blocker, on c01b0fa6. After publishing: STATUS.md still says in preparation; correct it in the closing texts.
- 2027-01-01 20:29 Before publishing: the Mac checks, the fresh Mac install (BAD=0) and the legal check (runs/p64/audit-1.md, no blocker) have passed; GitHub's host and testapps jobs are green. Open: GitHub's core-live job and the install on the PC.
