---
id: laz-6000
title: lazpy
order: 6000
kind: phase
page: Four new features Guy chose: both screens into your own buffer and a loop at real speed, typing on the software keyboard, time per function, and SD card failures
hours: phase-60
---
# Four features Guy chose on 2026-12-30

## What it is
Entries 1, 2, 3 and 5 of `runs/p58/after-1.18.md`: (1) `screens()` into the caller's own buffer and a loop at the console's real speed without a log line per frame, no new core; (2) scripted answers for the software keyboard, Cancel included; (3) which functions take the processor's time, and a comparison of two builds; (5) an SD card that is full, fails half way or is pulled out. 2, 3 and 5 need a new core.

## Exit gate
Each feature has its test plan met, on Mac, Windows and Linux, and is in a public release.

## Evidence
none yet

## Pointers
- The list with worth and size: `runs/p58/after-1.18.md`
- Plan: `runs/p60/phase-60.md`; review: `runs/p60/review.md`

## Lessons and notes
- 2026-12-30 17:57 Opened after Guy's card answer (all four picked). Next: an opus plan of the four in one, one review. Part 1 can be built on the PC while the Mac is Guy's.
- 2026-12-30 18:06 Planner started.
- 2026-12-30 18:22 Plan written: screens and pace without a core; keyboard, SD failures and time per function as lazpy.15 (patches 0076 to 0079). Decided by main: SD error codes ship as a stated best guess and are measured at a later console sitting.
- 2026-12-30 18:29 Review: feature 1 GO (lane A, six small changes in its brief), keyboard and SD GO after changes, time per function only by its trial. Decided by main: a keyboard fault ends the batch at that frame with its own stop reason and error class; SD codes must be felt by the app and are labelled cited or guess; time per function takes exact ticks per block unless the source speaks against it, and is dropped if the trial fails.
- 2026-12-30 18:37 Plan corrected, all findings taken (section 14); the trial T started on the PC.
- 2026-12-30 18:39 Guy, by card: the real SD error codes are measured at the "Next console session"; it ships with labelled guesses before that. A small test app and steps go to the console project first.
- 2026-12-30 20:17 Lane A (screens into the caller's buffer, real speed) handed back, branch 60-a at 3fcc244d, report runs/p60/report-a.md: A1 to A5 green on Windows and Linux, every planted fault red. Left for a free PC: the fast suite and deleting its two PC folders. All own PC jobs are withdrawn while 1.16.0 installs there; then tell a4cba39065f4a24e3, a8557fcb7c50c7b92 and abb89213e2cbed8d2 "PC is free again", and a user project's session too.
- 2026-12-31 00:24: lane A closed at 3fcc244d, report runs/p60/report-a.md, change read by main, no finding. Fast suite: Windows 2068 passed, 2 failed, 1 teardown error that did not come back alone; Linux 2130 passed, 1 failed. The known core pin fails on both; the second Windows failure is the four-copies test, refused three times by the memory guard on a busy PC: run it again at the join. Its PC folders are deleted.
- 2026-12-31 00:24: lane C, first half (0076, 0077, 0079), started on the PC, brief runs/p60/briefs/C.md.
- 2026-12-31 00:41: trial T's step 5 filled the PC's Linux (one worker 7.8 GB, about 128 MB a frame, in every mode, so not the draft): its script reads the guest's memory at each frame. T settles first whether our library keeps those bytes (worker, client or host); if so it is a fault to fix with its own item. Agreed with the other user of the PC's Linux: our runs there stay under 3 GB each, builds wait for their word that their suite is done.
- 2026-12-31 02:30: lane C first half is written (60-c: aa1bb748, b5f70d88, 498b7373, 2f3a2e27, and the kept-buffer fix 85e537c8), runs/p60/report-c.md: ABI 18, 6 new host calls, patches 0076, 0077, 0079 compile on Windows. No core was linked, no live test ran, no fault seen red. Second half, brief runs/p60/briefs/C2.md: arm64 on the Mac, then Windows. Linux is left out this round.
- 2026-12-31 02:32: trial T, time by function: GO, form a (hash table by block, thread and core), x64 only, runs/p60/report-t.md. Cost 1.01 (3D scene) and 2.62 (tiny blocks, limit 3.0); five functions equal the hand count to the tick; 300 frames equal in clock, registers and memory; four faults red. Open for the build: real calls in place of the draft's variables, arm64, load, reset, breakpoints and hooks together. The PC keeps the Linux build tree in /var/tmp/lazpy-p60t.
- 2026-12-31 03:30 lane C, 0076, 0077 and 0079 done (sonnet a172d62e0052dc17a, 60-c at 9f7206b2, runs/p60/report-c.md): live tests 14 of 14 on the Mac's core, 12 on Windows with 2 skipped for want of an older core, all 12 planted faults red on the Mac (none run on Windows). Linux not run. The tests found and fixed: a button's text went to the wrong slot, a full card still showed 8 GiB free in one call, two planted faults that stayed green. Mac fast suite 2121 passed, 1 known failure. The SD part was read by main.
- 2026-12-31 03:31 the last part of lane C starts: patch 0078, time by function, brief runs/p60/briefs/H.md.
- 2026-12-31 04:31 patch 0078 with a hash table per probe (form a) is exact but too slow on arm64 (sonnet a010fb9892ba60ce3, 60-c at 98f6f48e, runs/p60/report-h.md): all five functions equal the hand count on arm64 and x64, 7 planted faults red on arm64 and 6 on x64, but tiny blocks take 4.61 times as long (limit 3.0; 3D scene 1.20). Decision: one try of form b, the count inside the translated code (brief runs/p60/briefs/H2.md); a second miss drops time by function from this release. One saved state differed once in its hash with nothing planted; patch 0080, which 60-c lacks, is the likely cause (not proven): check again after the join. Lane B must call hold and resume around going back.
- 2026-12-31 05:26 patch 0078 in form b passes and is read by main (sonnet a010fb9892ba60ce3, 3ee0d96c, runs/p60/report-h.md top): the count is done inside the translated code. Tiny blocks 1.17 times slower on arm64 (was 4.61, limit 3.0), 3D scene 1.06; on x64 no cost visible (noisy). Hand counts exact on both; 7 faults red on arm64, 6 on x64. Found on the way: with exact watch on, arm64 read the 32-bit halt word as 64 bits, which crashes when a patch that grows A32::UserConfig moves it off a multiple of 8; now 32 bits. Not run: C7, Windows core, C6 on x64.
- 2026-12-31 05:26 60-a, 60-b (with 58-g) and 57-j are merged into 60-c (fc33481c). Lane B, the Python side of parts 2 to 4, starts there: brief runs/p60/briefs/B.md. 58-k comes in after lazpy.14 is final (12 files conflict: ABI numbers, 0026, lists). Then one as-built review of all of phase 60.
- 2026-12-31 06:01 lane B, the Python side of parts 2 to 4, is done (sonnet a257a9c6c95852be8, 60-c at befcff39, runs/p60/report-b.md): fast suite 2154 passed, 1 known failure after four old pins were corrected; 9 new unit tests and 7 new live tests pass; planted faults seen red. Not run: Windows, the rows that need the test app files, the rows with an older core.
- 2026-12-31 06:01 one red left, test_state_set_live[sound], 6 of 6: two places of 4 bytes, 0x20000 apart, hold a value that changes per run. Cause by reading (proof runs): the emulator's `Mixers::GetCurrentStatus` returns a status whose 28 bytes of padding were never set and copies it to memory the guest reads, so leftovers of the host's stack get there. Whether it shows depends on the build. Fixed in patch 0080, since the test that fills fresh memory does not fill the stack.
- 2026-12-31 06:07 proven: with the start value the sound scene is green 3 of 3, the core without it is still red (runs/p60/b/mix-ss1..3.log, mix-old.log). In patch 0080 on 60-c (0874bcb3), 57-j (c30e7801) and 58-k (f3b15733); the lazpy.14 cores are built again. Lesson: a cleaned worktree lacks the dl and vendor links, the host library and the test apps, and a missing test app only skips the sound scene, which looks like a pass.
- 2026-12-31 06:10 58-k (f3b15733) is merged into 60-c, not committed yet: 12 conflicts settled, the core is lazpy.15 (pins, patch 0005, host list), ABI 18, 77 exports, live protocol 17. make, make check, docs_check and map_check pass; the dev core and the live tests of phases 56, 57, 58 and 60 run (runs/p60/b/join.sh). The review brief is runs/p60/briefs/V.md.
- 2026-12-31 06:16 the merge of 58-k is committed (18c32dc5). Patch 0078 did not fit after 0070 and 0075 in two places (context lines only); it is refreshed, its change is the same, and all 74 patches apply with fuzz 0. The core links on the Mac. The live tests and the as-built review (opus a04c6cc92937772bb) run.
- 2026-12-31 06:24 as-built review of the whole phase (opus a04c6cc92937772bb, runs/p60/review-asbuilt.md): GO after changes, no blocker, six should-fix: time inside system calls is not in `hot`, shares too large with speedup, the keyboard list doubled after back(), an SD card that is out comes back alive in one order of steps, a failed write forgotten in a live recipe, tests that skip instead of fail. Decisions and fixes: brief runs/p60/briefs/F.md (sonnet a56f5255e107138c9, branch 60-f). Fast suite of the joined tree: 2162 passed, 22 skipped, 1 failed.
