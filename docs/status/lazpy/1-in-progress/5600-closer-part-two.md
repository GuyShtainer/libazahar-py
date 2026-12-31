---
id: laz-5600
title: lazpy
order: 5600
kind: phase
page: Closer to a real 3DS, part two: time per drawn pixel, processor costs, hand-overs between threads
hours: phase-56
---
# Closer to a real console, part two

## What it is
What laz-5400 leaves out and a real console still does otherwise: full-screen layers take up to 16 times longer there, multiplications and float
arithmetic cost more, memory far from the cache is slower, and a hand-over between threads is quicker. Each as a setting that is off by default. Core lazpy.12, release 1.18.0.

## Exit gate
Set by the plan of phase 56, once it is reviewed.

## Evidence
- 2026-12-30 07:02 Guy: "you could have continued for the next stuff, you got a lot of work". The planner started (opus, a82eeb3f4b33e7adc) on `runs/p55/briefs/P.md`.
- 2026-12-30 07:14 Guy: "Cancel everything you start is like 1 minute before the slowstoo". Both agents of 07:02 stopped, the item is back to not started. The planner had finished a plan at 07:10 and was changing it
  for the drawing times (now part of this release) when it was stopped: `runs/p55/phase-55.md` is a draft, read it against `runs/p55/briefs/P.md` before use.
- The cleaning agent had removed five worktrees whose commits are all in 54-int (53-l3, 53-standin, 54-k, 54-l, 51-core, 0.24 GB; the branches stay). Nothing else was removed.

- 2026-12-30 12:58 Guy, on a question card: go on (finish the plan, one review, then build without asking). A planner (opus, af261fd0e6ccae773) finishes the draft.

## Pointers
- The numbers: `runs/p53/measured/FINDINGS.md`, `runs/p54/54-f/compare-new.txt`; the part before: `docs/plans/phase-54.md`

## Lessons and notes
- The plan must name the exact row a stop rule is judged by: phase 54's did not, and two rows disagreed.
- Records are committed with `runs/p55/save.sh "message"`: a check piped into `tail` and joined with `;` let a commit through although two checks failed (2026-12-30).
- Hours and plan of this phase are number 56; its briefs, plan draft and runs are in runs/p55.
- 2026-12-30 13:14 Plan draft whole (af261fd0e6ccae773), reviewed by af3e4b4114a5b6eed: runs/p55/review.md, 4 blockers. The planner is revising it into runs/p55/phase-56-final.md with briefs K.md and L.md.
- 2026-12-30 13:21 The revision is done: docs/plans/phase-56.md; all 4 blockers answered. Order: `calls` and `cpu` first, drawing last, each word can ship alone. Stop rule R0: over 18 ns per shader step, no drawing times. Lanes 56-k and 56-l start.
- 2026-12-30 14:24 Lane K (a455ff7dc4533d7fc) is done, report runs/p55/report-k.md, tip 0db2063c on 56-k: `calls` in (0067; 0068 dropped, R5 -47.0 %), `cpu` in (0069; R6 -10.9 %, R7 +0.5 %), R1 passed all four runs (worst +13.3 % of 15). `draw` was taken out because R2 failed; `git revert 0db2063c` brings 0070 to 0073 and T1 back.
- 2026-12-30 14:24 R2 measured again by main, because the lane's figures came from a Mac at load 44 to 68 and the plan wants it alone (runs/p55/r2-again/fair.py: 60-frame stretches in turn, the fastest of 100): bigdraw=1 0.120 -> 0.204 ms a frame (1.71 times), bigdraw=2 0.308 -> 0.478 (1.55). Limit 1.25: still over, both. In CPU cycles 1.52 and 1.56.
- 2026-12-30 14:24 In a large real app (real.py, the same way, 30 stretches each): fastest 2.00 -> 2.13 ms (1.06), 10th percentile 1.03; medians too noisy to use. The limit assumed scenes of about 1.8 ms a frame; they take 0.12 and 0.31. Keep or drop is Guy's choice; the limit is not changed without his word.
- A bug found by K: the count never wrote its step number, so a list's budget saw 10 steps a vertex; T2 to T4 passed with it, so no test catches it yet (needed if `draw` stays).
- 2026-12-30 14:25 Guy, on the question card about the drawing times: "Make them faster first". 1.18.0 ships `calls` and `cpu` without `draw`; the drawing times are laz-5800, their patches kept on branch p56-draw-times.
- 2026-12-30 14:31 Lane L (a72c884043a15e66a) is done; branch 56-l at 9f414a9f is the joined tree without 0068 and the drawing patches. On the dev core (lazpy.11, drawing patches still in): 72 passed, 1 error for a missing test app, passed after building it (runs/p55/report-l.md). Not run: T9, T12; T11 again on lazpy.12. The host-speed cost of calls and cpu is unmeasured. The as-built review runs.
- 2026-12-30 14:36 As-built review (aecc1c5db5752fe47, runs/p55/review-asbuilt.md): no blocker, 12 smaller points, no live run yet on a core that says lazpy.12. By its logs `cpu` alone makes the cross-core hand-over on a New 3DS at 268 MHz worse (4.2 times the console's, 2.4 with no word; all words 2.8): the guide must say so. Lane F (ac6f82ce40b56d0ca) fixes the points and freezes the core.
- 2026-12-30 15:25 Lane F (ac6f82ce40b56d0ca, runs/p55/report-f.md): review points fixed, lazpy.12 frozen on the Mac (sha256 aecbfc7a38d3...); T6 to T9, T11, T12 and the measuring program pass on it; calls and cpu cost no measurable host time (within 1 %, busy Mac). Full suite 2484 passed, 32 skipped, 1 failed: the golden log, off by 81 at frame 1 (bound 64), the same on lazpy.11, so it is the changed test app and not the core.
- Main cut the new rewind row (f8bc088f): it stayed green on the faults core. So a rewind with calls or cpu on is proven by reading only.
- 2026-12-30 15:25 Key scan and push check clean; f8bc088f is pushed as core-lazpy12-rc; core-win64 52759342293 and core-linux 52759348372 run. The commit says [skip ci], so test-windows did not start.
- 2026-12-30 15:36 The first trial builds of lazpy.12 were cancelled by main: the branch had not got the two-digit version fix (ea42eab3), found by a169e9bb2447f9246. release-1.16.0 is merged into 56-l (2992d14e, core/ unchanged) and the builds run again: core-win64 52761112318, core-linux 52761120647.
- 2026-12-30 15:55 GitHub's core-linux 52761120647 of lazpy.12 passed; core-win64 52761112318 still runs. A background job of main downloads both into runs/p55/rc/dl and then writes dl.done; a169e9bb2447f9246 waits for that file.
- 2026-12-30 17:57 Two Windows questions: the boot crash (vk_stream_buffer.cpp:262, 7 times in the full suite) was not reproduced, 0 of 90 boots each with lazpy.9 and lazpy.12, so its trigger is UNKNOWN; watch for it in the release suite. The reset test is fixed on 57-l1 (0614ea5e; red 3/3 before, green 6/6 after on the PC); a leak of about 5 to 6 MB a reset can pass on Windows.
- 2026-12-31 13:43 the join of 1.17.0 into 57-l1 starts (sonnet ad79212d644e4e884, branch release-1.18.0, worktree rel56, brief runs/p55/briefs/R.md).
- 2026-12-31 13:56 joined (ad79212d644e4e884, runs/p55/report-r.md): release-1.18.0 at b859bc3c. core/ and host/ equal 57-l1, so lazpy.12 stands. Mac: fast suite 2127 passed, 20 skipped; the named live tests 38 passed; golden log recorded, only its s= field moved; 0 private words in the new commits. Not run: the other 371 slow tests, the skip lists, Windows, Linux.
- 2026-12-31 14:46 a sonnet agent prepares the release scripts in runs/p56/rel (report runs/p56/report-rel.md): the Mac gates and the PC suite split into independent parts that run side by side, every test still once, time-measuring tests alone.
- 2026-12-31 15:07 the release scripts are in runs/p56/rel (a5e65f6d5d8714803, runs/p56/report-rel.md): Mac gates and PC suite in parallel parts, every one of 2554 PC test ids exactly once, timing and machine-wide tests alone (rel/alone.txt). Estimated, not yet run: PC 2055 -> about 1400 s, Mac about 1190 -> 845 s. The notes draft has 5 TODO( marks.
- Fixed by main, c4c58215 on release-1.18.0: test_p55_a_lazpy11_state_loads_on_lazpy12 failed in a clone without the state; it now skips where no folder is named (on three lists) and fails where a named one lacks it. Skip, fail and pass each seen.
- Lesson: the work folder runs/d-pytest is named after the test, so the same test never runs twice at once in one checkout; different tests may. An empty file list given to pytest runs the whole suite: check the list first.
- 2026-12-31 16:09 release-1.18.0 at 6cab7a9e: 1.17.0's published texts joined, version set (item laz-5600), Windows state fixture of 1.17.0 made on the PC (/d/lazpy/p56/fixture-v1.17.0), check.sh BAD=0. Two folders made by tests (runs/p9, runs/p30 in rel56) had hidden the links to the old cores: moved to runs/r/test-notes-1231. The Mac build and gates run, and the first legal audit.
- 2026-12-31 16:16 first legal audit (runs/p56/audit-1.md): PUSHABLE for 6cab7a9e, core-lazpy12-rc clean, no blocker. To do: the notes' five TODO marks from real results; README names 1.18.0 as the latest, so it stays off main until the release; every new commit is scanned again before the push. Its note on 1.17.0's PC count is answered: log runs/p54/rel/pc-suite-f46ddc01.txt.
- 16:13 the Mac core is built from 6cab7a9e (cfed7c02...); the Mac gates run.
- 2026-12-31 16:24 for the texts after publishing: `push.sh p3` also deletes the release branch on GitHub, which needs Guy's word. For 1.17.0 its checks ran with DRY=1 and only main was pushed. Put the branch question on 1.18.0's publish card, with release-1.17.0.
- 2026-12-31 16:35 all Mac gates of 6cab7a9e pass (core cfed7c02...): 16:13 to 16:31, runs/p56/rel/gates-mac.run: fast 2073 passed, 16 skipped, alone 54; states 26 + 3; phases alone 16; e2e 39 pass, 1 skip; f2, docs, parts proofs, fixture. Only pcgate's n1 was red: the split gates-mac.sh never set LAZ_REF_CORE. The line is fixed; n1 run by itself at 16:33 on the same core against the released lazpy.11 (96040a8a...): 60 samples over 3600 frames, no difference (runs/p56/rel/n1-mac.sh, gates/pcgate-n1.log). The 11 others had passed and were not repeated.
- 16:35 branch release-1.18.0 pushed at 6cab7a9e (key scan 0 hits, push check 0 FAIL, first audit PUSHABLE); GitHub runs 52982768424, 52982772833, 52982777153, 52982781854. Left: the five TODO marks in the notes, second audit, PC clone suite, installs.
- 2026-12-31 16:55 GitHub's Windows and Linux cores and host zips are built; its Mac host build was cancelled after 15 minutes (no runner acquired, no step ran). One retry of that job runs; if none comes again, after-push-local.sh builds the zip on this Mac and the notes say so.
- 2026-12-31 17:12 GitHub's Mac host build passed on the retry, so all three host zips are GitHub's. Pins commit 4705d372, notes with results f02b5c28 (a section name like "12x" reads as a speed figure in release_check: name the chapter by its title). 18 files staged (SHA256SUMS 370cceab...), pre.ok for f02b5c28: 25 PASS, one accepted line (108 history hits, all public already, 0 in 183 new blobs; hist-hits.py needs the real word-list path, an empty one prints 0 hits). Branch pushed at f02b5c28 (17:12). Second audit a0771706306677d81 runs (runs/p56/audit-2.md).
- 2026-12-31 17:13 auto mode refused chain.sh, because it ends by publishing. So only the checks run (ci-gate.sh and installs.sh, nothing published), word-publish is taken away, and Guy is asked on a card. After his yes: write word-publish, copy pre.ok to audit.ok when the audit says SHIPPABLE, then final.sh.
- 2026-12-31 17:18 Guy on a card: "Publish when passed" and "Delete both" (branches). word-publish holds his words. release-1.17.0 deleted on GitHub (f46ddc01, in main and the tag). release-1.18.0 goes after the release is public. Fresh install on the Mac: BAD=0.
- 2026-12-31 17:21 Guy: "i need to go so move all work to PC in 10 minutes tops". New launcher runs/p8/bin/pc-detach (WMI, outside ssh's session; tried: the job ended by itself after ssh was gone). The ssh-held PC run of 17:13 was stopped by main after 6 minutes and started again detached at 17:20:44 (D:/lazpy/p8/p56-det/detached.out). Result: `bash runs/p56/rel/collect-pc.sh` (writes install.ok; exit 9 = not finished). Not movable: the audit and the publishing (the GitHub login is on the Mac).
- 2026-12-31 17:22 second audit (a0771706306677d81, runs/p56/audit-2.md): SHIPPABLE for f02b5c28 and 370cceab..., no blocker; audit.ok written. S1: publish.sh itself never checks ci.ok, so publish only through final.sh or release-all.sh. After the release: STATUS.md and the notes title in the tag still say "in preparation"; p3 corrects main. One background job (b9icw2ytv) asks the PC every minute, then runs final.sh; it stops at any miss.
- 2026-12-31 17:47 the PC's fresh install, two runs in one clone. 17:20 to 17:41 (p56-det): 1077 + 1270 + 79 passed, none failed, but red: the new tests test_a3_changed_names_the_storing_instruction and test_a_users_watchpoint_and_a_step_over_the_store skipped, since clone_check's clean environment has no DEVKITARM; the skip is not on list w7, and the steps after it did not run. 17:44 to 17:46 (p56-rest, runs/p56/rel/clone-rest.sh, same clone and commit): both pass with DEVKITARM=C:/devkitPro-r67.1/devkitARM, the unchanged skips_check reads the joint file with 0 problems, then the state of v1.17.0, the core gates and the phase-53 core tests pass: PC-RC 0. Next release: give clone-pc.sh's pt that DEVKITARM from the start (the test_p22 rows then run too; not tried yet).
