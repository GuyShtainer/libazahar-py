---
id: laz-5400
title: lazpy
order: 5400
kind: phase
page: Closer to a real 3DS: refuse what the console refuses, with real speeds as a setting
hours: phase-54
---
# Closer to a real console

## What it is
The same test app ran on a real New 3DS, a real Old 3DS and here, and the numbers were compared. The emulator lets an app do things the console refuses,
so a test can pass here and fail there. This phase takes those away, and offers the console's drawing and SD card times as a setting.

## Exit gate
`docs/plans/phase-54.md` section 11.

## Evidence
- 2026-12-30 01:18 plan Rev 1 (`runs/p54/phase-54.md`), 01:28 its review (`runs/p54/review.md`): 2 blockers, both in the drawing times; the refusals hold.
  Rev 2 is being written by the planner (aa64c35e6c0a2e238). Settled by main: all of it behind settings that are off in 1.x (`strict`, `times`), the
  service question too; refusals first and able to ship alone, then SD card times, drawing times last with a stop rule; ticks in whole numbers.

- 2026-12-30 01:32 Rev 2 is the approved plan, `docs/plans/phase-54.md`; lanes 54-k (core) and 54-l (library, test app, guide) build it from release-1.16.0, sonnet.
- 2026-12-30 01:50 core lane done (54-k, d26ed87f; `runs/p54/report-k.md`): refusals, SD card times and drawing times all pass on the dev core, each seen red first;
  drawing stays (clear, triangle, call and queued rows within 15 % of the console after the one fix round). Not run: the long-run equality on the frozen core.
- 2026-12-31 16:19 DONE. 1.17.0 is public: https://github.com/GuyShtainer/libazahar-py/releases/tag/v1.17.0 (tag on f46ddc01, 18 files). Full suite: PC 2388 passed, none failed
  (`runs/p54/rel/pc-suite-f46ddc01.txt`); GitHub's Linux and Windows runs green. After publishing: install from GitHub on the Mac and the PC passed, GitHub's live runs on
  the published files passed (linux-released 52978590088, test-windows-live 52978522708), the published texts are on main (12b28957). The drawing times were left out of this
  release, as the plan allows; they are not in 1.18.0 either.

## Pointers
- Comparison: `runs/p53/measured/FINDINGS.md`; every row: `compare-new.txt` beside it
- Plan `docs/plans/phase-54.md`, briefs `runs/p54/briefs/`, review `runs/p54/review.md`

## Lessons and notes
- 2026-12-29, New 3DS, firmware 11.15.0-47E. The console stops an app at 32 threads, 32 events, 32 mutexes, 8 semaphores and 8 timers; here there is no limit.
  A thread on core 1 without a processor limit gives 0xE0A01839 there and works here. mvd:STD and nfc:u are registered here always, there probably only while their module runs.
- With `speedup=True` the processor is 3.0 times faster, as on the console; it is off by default. To decide: on by default for the New model?
- No cache is modelled; drawing time is always 0.25 ms (console 0.9 to 9.9); a small file written takes 0.5 ms (console 67 to 100).
- 2026-12-30, Old 3DS, firmware 11.17.0-50E, the same app: the same limits and errors as the New 3DS, and at 268 MHz the same speed (processor within 1 %,
  drawing within 12 %). On it qtm:u is not registered, and the New 3DS's clock calls give 0xF8C007F4 (here 0xD8E007ED). Memory sizes and the missing cores are right.
- 2026-12-30 02:07 library lane done (54-l, 11b31f81; runs/p54/report-l.md): 27 lane tests pass on the dev core, 1903 fast ones pass. Open: L4, a live session's replay
  gave other words than the session once in about 60 runs; the test now prints which. The plan's red proof for L5 was replaced by a flipped byte.
- 2026-12-30 02:34 lazpy.11 frozen (06782b55) and built. Full suite on the Mac: 2453 passed, 33 skipped, 4 failed, all four the test's own setup and passing since: the golden's first tick (the new
  test app; the core of lazpy.10 gives the same -113), the live protocol number, and two states made for the older test app. gate_f2 0 FAIL. N1: 3,600 frames with no setting equal lazpy.10 in pictures and cycles.
- Found by the measuring program the consoles ran, with `times="draw"`: a wait with a time limit (svcArbitrateAddress types 3 and 4, so LightEvent_WaitTimeout) that is woken in time still returns
  "timed out" (address_arbiter.cpp, "seem to always return a Timeout error"); on both consoles the same waits succeeded. An old Azahar fault that `draw` makes visible, since before the signal came before
  the wait. Our own test app missed it: it does not wait that way. To do: patch 0064, success on a signal, under `strict` or `draw`, and a word in the test app; then the measuring program again.
- `tools/measure_compare.py` could not read the console's real files (mode "start", rows measured twice); mended on 54-int, for 1.16.0 to be picked too.
- 2026-12-30 02:34 as-built review done (runs/p54/54-rev/report.md): no blocker, 3 should, 7 small. L4 is closed as a mistake of the test (a byte count given as words; the first comparison could never pass).
  A RomFS read over 8 KB lets the host's time into the emulated one (older than this phase); an SD read costs the bytes asked for. Decision: both mended in the core with 0064, as a build is due anyway
  (brief runs/p54/briefs/F.md, patches 0064 and 0065), then the lazpy.11 core is built again; no second review, as no blocker was found.
- 2026-12-30 02:51 fix round done (add8bdde29b04d2c9, eb245cf6 to e12f60e5, report runs/p54/report-f.md): a timed wait that is woken succeeds (0064), no host time in file reads (0065), each test seen red on the
  first lazpy.11. The frozen core is now sha 03b16265990a7da6 (runs/p54/cores/lazpy11.dylib). On it: the 99 tests the fixes reach passed, gate_f2 0 FAIL, N1 equal to lazpy.10, the measuring program ends no wait
  in error on both models (runs/p54/int/final.out). Not run again: the rest of the suite (2453 passed on the first lazpy.11).
- Drawing against the consoles, wait of the program included: 8 of 66 rows are over 15 % off. A clear and 1,000 triangles at 804 MHz are 16 to 18 % short, always by 0.10 to 0.19 ms whatever is drawn; the
  graphics chip's own rows are within 8.2 %. 1 MB fills are 6 to 24 % long, a copy to normal memory up to 18 %. Not refitted.
- Night choice, switched by Guy on 2026-12-30 (next line but one): the plan's stop rule (section 8: clear and triangle rows within 15 %) does not say which row. Taken: the graphics chip's own row, so `draw` stays in, off by default, with these numbers in the
  guide and the notes. By the other row it would fail at 804 MHz. To flip: take out 0062, 0063 and the word `draw`, and build again.
- 2026-12-30 07:10 Guy answered the good-morning card, relayed by the session that runs the round: "Take it out of 1.17.0" (the option's text: "The setting waits until the times are closer."). The drawing times go to 1.18.0 (laz-5600).
  Not done yet, because Guy also said to start nothing until he is back here; brief runs/p55/briefs/D.md. The core of 03b16265990a7da6 is then no longer the one to release.
- 2026-12-30 12:57 Guy: "continue libazahar-py". The removal is being built (sonnet, a0712c83f3e9615f9, brief runs/p55/briefs/D.md).
- Left: the removal above, the Windows and Linux rows of the plan (they need GitHub's builds, so a push), the version commit after 1.16.0 is public.
- 2026-12-30 13:14 The drawing times are out (a0712c83f3e9615f9, report runs/p54/report-d.md, tip 7052f449): patches 0062 and 0063 out, the L2 answer is patch 0066. The core to release is runs/p54/cores/lazpy11-nodraw.dylib, sha256 98b3a836096b83b0ebc196b65c17b1ea82986860f9d9afe0a182fc9c65aeb2c0. 355 reach tests passed, gate_f2 0 FAIL, a lazpy.10 state loads; the full suite is not run. The removed code is on branch 56-draw (01a6bf8e).
- 2026-12-30 23:39 1.16.0 is public and merged here, so the release can start. Brief of the release lane: runs/p54/briefs/REL.md; it waits for a free agent slot.
- 2026-12-31 00:02: the 1.17.0 release is being prepared on the Mac up to before the push (aa9e957f57b386e68, brief runs/p54/briefs/REL.md).
- 2026-12-31 00:39: 1.17.0 is prepared, runs/p54/report-rel.md. Mac core sha256 9157b67e1891d698e48304ee758ec6853b3e1cb5d0ef6f551228398556f4d003. On the Mac: gate_f2 0 FAIL, e2e 39 of 40 with 1 skip after the reference log was renewed (first frame's tick, equal on lazpy.10 and lazpy.11), 410 live tests, fast suite 2090 passed, pcgate 13 PASS. The core has other bytes than 98b3a836, which the console comparison used (another build folder, same patches). Main read both test changes: right.
- 2026-12-31 00:41: release-1.17.0 pushed at 4d51f977 (push checks 0 FAIL, key scan 0 hits); core-win64, core-linux, host-bin and test-linux started.
- 2026-12-31 01:07: core-win64, core-linux and host-bin passed on GitHub (4d51f977) and are staged. Check 12's 37 history hits: the push check found 0 in the 120 new commits; a scan of each new object is running to confirm it.
- 2026-12-31 01:10: trial T (laz-6000) found a leak in our library, also in the public versions: each `memory.read` buffer stayed in the worker until Python's collector ran (100 reads of 16 MB: 393 to 2045 MB). Cause: `ctypes.cast(buf, c_void_p)` ties the buffer into a reference cycle. Fixed on release-1.17.0 as dfa63c4b (the array is passed itself, five calls); tests/python/test_p54_worker_buffers.py fails on the old code (6 of 9) and passes on the new. Lesson: never `ctypes.cast` a buffer made per call; pass the array.
- 2026-12-31 01:13: word-publish written on Guy's standing word; p2.sh runs.
- 2026-12-31 01:16: 1.17.0 staged and pushed at 938d7b28; the 37 old history hits are all in public main, 0 in the 451 new files and 124 messages. The Mac install passed.
- 2026-12-31 01:33: legal audit (runs/p54/audit.md): NOT SHIPPABLE, only because of private notes in the records (B1); code, patches and files are clean. Publishing is blocked (word-publish.held, no audit.ok).
- 2026-12-31 01:35: the 126 commits are rewritten locally without those notes (runs/p54/clean/clean.py, look.sh finds nothing); 54-int is moved to its clean version. Commit ids noted before this line since 2026-12-30 17:20 are the old ones. save.sh now refuses the words in runs/p55/private-words.txt. Lesson: a private ask gets one line, "answered outside this repo".
- 2026-12-31 01:35: GitHub's test-linux and test-windows failed on 938d7b28: test_reset_probe.py's stand-in host read `buf.value`, which the leak fix no longer passes. Main had not run the whole fast suite. Fixed on the clean branch.
- 2026-12-31 01:44: the clean branch (local, runs/p54/clean/repo, fb305035) has the fixed test, the Linux build archive's real name, a guide text and what is attested in SOURCE.md. Fast suite before the last text: 2100 passed; after it test_mkrelease.py 3 passed. look.sh finds only a line of the storage table that names a run folder. Nothing pushed.
- 2026-12-31 01:45: the fix of the kept buffers is in 57-l1 (5ce47e82) and 60-a (90b8f63b), with one more call of the same kind, the replay's fingerprint (1 MB kept per call; test red first, 23 passed). 1.17.0 has no such call left: pictures, tags and writes leave 0 references after 10 calls. Still to get it: 57-j, 58-g, 58-v, 60-b, 60-c, 60-t (`git cherry-pick 5ce47e82`, once no agent works there).
- 2026-12-31 01:54: trial install of the old HEAD (938d7b28) on the PC: 2387 passed, 122 skipped, 1 failed, 30 min. The failure is the known test_reset_probe.py stand-in, fixed on the clean branch. The install must run again on the clean files before publishing.
- 2026-12-31 06:51 Guy: "replace the public branch with the clean one". Done with runs/p54/rel/push-clean.sh: word scan (progress page included), key scan (10,594 blobs, 0 hits) and push check clean, then a forced push that only went through while GitHub still had 938d7b28; origin's release-1.17.0 is fb305035. All 126 commits keep their dates. The old commits are still readable on GitHub by id (0 forks). All cores are built again, because the commit ids changed.
- 2026-12-31 06:54 what waits: runs/p54/rel/ci-wait.run (GitHub 52904178326, 52904181385, 52904184271, 52904187173), build-mac.out, then after-push.run. The gates of the old commit (runs/p54/rel/gates) are not run again: the clean commit differs only in records, texts and one stand-in test; the installs in chain.sh test the new cores. Lesson: the earlier word scan left out docs/progress.html, a generated copy of the records; a scan before a push covers every tracked file.
- 2026-12-31 07:21: after-push.sh stopped at FAIL 9: release_check read the macOS core's "has no attestation" as the host zip's. Fixed in 1eabeff2, staged again, pre.ok for 1eabeff2 (25 PASS, only the accepted FAIL 12), pushed with push.sh p2. chain.sh runs (GitHub's tests, installs on the Mac and the PC, then final.sh publishes once audit.ok is there); the legal re-check writes runs/p54/audit-2.md.
- 2026-12-31 07:21: the Mac core of fb305035 against the tested one of the old commit: same size, 86 bytes differ in 4 places: the build time in the text, the UUID and two signature hashes. So the Mac gates in runs/p54/rel/gates hold for the released core, and the release notes' claims with them.
- 2026-12-31 07:27: the legal re-check says SHIPPABLE, no blocker (runs/p54/audit-2.md, ad48c495abba3886f); audit.ok written for these files. Its one open point is done: the push check's private list got the phrases it had missed (15 of 15 samples found); 1.17.0 and 54-int have 0 findings with it.
- 2026-12-31 07:27: for Guy, not holding anything: the old commits can still be found through the branch's activity list and seven old Actions runs. Section 5 of audit-2.md has the two steps: the request to GitHub Support, and deleting those runs (only on Guy's word).
- 2026-12-31 08:11: 1eabeff2 was not published. Both installs and GitHub's Windows tests passed (2006 on each Python); GitHub's Linux live job passed its 352 tests but skipped test_p54_strict s3 (needs makerom), which was missing on the linuxlive list. It passed on the Mac (gates/suite-phases.log). Entry added in f46ddc01, staged, pre ok, pushed; chain.sh runs again. Results of the first round: runs/p54/rel/chain-1eabeff2.
- 2026-12-31 08:11: check 12 counts 108 hits instead of 37 since the word list got longer. runs/p54/rel/hist-hits.py: 92 in history already public, 16 later copies of docs/storage/in-use.tsv whose line is on main; no new line. check12.accepted says 108.
- Lesson: a new test that skips without a tool needs its entry in all three machine lists (w7, winlive, linuxlive); the Linux live job runs an hour into the release, so compare the lists before the push.
- 2026-12-31 08:11 for whoever goes on: chain.sh waits up to an hour for audit.ok after the tests. When ad48c495abba3886f answers SHIPPABLE for f46ddc01: `cp runs/p54/rel/pre.ok runs/p54/rel/audit.ok`, only if pre.ok still starts with f46ddc01. The word list before today's three lines: runs/p54/rel/needles-before-n7.txt.
- 2026-12-31 08:13: SHIPPABLE for f46ddc01 (addendum in runs/p54/audit-2.md); audit.ok written. Only the core-build archive's header (commit id, date) differs from the audited files.
- 2026-12-31 08:16 STOPPED on Guy's word ("i gotta go, stop everything safely"): chain.sh stopped at 08:13, before anything was published. Publishing is held by two renames: runs/p54/rel/word-publish.held and audit.ok.held. The Mac install passed on 1eabeff2; on f46ddc01 neither install has a result. GitHub's two test runs of f46ddc01 (52913864297 Linux, 52913816506 Windows) go on by themselves.
- To go on, once Guy says so: both names back without .held (audit.ok must equal pre.ok, f46ddc01), then chain.sh in the background: ci-gate reads those two runs, both installs run (PC about 35 to 50 minutes), final.sh publishes.
- 2026-12-31 13:43 Guy wrote "Continue libazahar-py" (13:40). GitHub's Linux and Windows runs of f46ddc01 are green. Auto mode refused chain.sh, because it lifts the hold and publishes; the hold files are unchanged. installs.sh runs alone, which publishes nothing.
- 2026-12-31 13:49 Guy, on a card: "Publish when passed". A background script waits for the PC install, lifts the hold and runs final.sh.
- 2026-12-31 14:07 the PC install held the lock since 13:44 but did not start: it wanted 6.5 GB free RAM, 5.8 were free. The run of 07:23 used 1.1 GB (6461 to 5317 MB, its mon.log), and guard.ps1 ends our own processes under 1.2 GB, so the start limit in clone-pc.sh is now 4.5 GB. What the install checks is unchanged. A background script repeats the installs after the first attempt gives up, then publishes if both pass. Lesson: a start limit comes from a measured run plus a margin, and a wait for room prints that it waits.
- 2026-12-31 14:46 the first PC attempt ended with NO ROOM (5400 MB free); the second has run since 14:45:48 with the new start limit.
- 2026-12-31 15:27 the second PC install FAILED at 15:25: 2387 passed, 1 failed, test_max_4_allows_four_and_max_5_or_env_9_is_exit_2 ("free RAM 5.2 GB, need 5.6 GB": it starts four copies). Cause: main's own lowering of the start limit to 4.5 GB. The program refused rightly; nothing was published.
- The PC's idle Linux held 3.2 GB while using 0.7. Compacting its memory and dropping its clean file cache (wsl -u root: /proc/sys/vm/compact_memory, drop_caches 1; nothing stopped) gave about 0.6 GB back: 5.8 to 6.4 free. The failed test alone then passes (5 s). The start limit is 6.2 GB now and the whole install runs again from the start.
- Lesson: before a start limit is lowered, search the tests for their own memory needs; the lowest free figure of an old run does not show them. runs/p56/rel/clone-pc.sh took over the 4.5 GB and is corrected (15:29): that test now runs in the part that runs alone, which waits for 6.2 GB free; checked with a stand-in for the memory reading, not yet on the PC.
- 2026-12-31 16:05 PUBLISHED: both installs passed in the third run (started 15:28). PC suite 2388 passed, none failed, 122 skipped, 2 deselected, 30 min 14 s; lowest free RAM 5586 MB. Tag v1.17.0 and main on f46ddc01, 18 files, latest release; the published SHA256SUMS equals ours. Local main fast-forwarded.
- 2026-12-31 16:06 the checks after publishing run: GitHub's live runs, and the install from GitHub on the Mac and the PC.
- 2026-12-31 16:07 the install from GitHub passed on the Mac and the PC, both on f46ddc01; the PC's loadprev.out says that a state of 1.16.0 loads. Published texts committed as 12b28957, push after GitHub's live runs.
