---
id: laz-2600
title: lazpy
order: 2600
kind: phase
page: Graphics and sound viewers, and the new features in live sessions
hours: phase-26
---
# Phase 26: viewers and live sessions

## What it is
The textures a frame used as pictures, the depth image, sound per voice, and the features of 20 to 25 in live sessions and on the command line
(protocol 9).

## Exit gate
The tests of the phase 26 entry pass on both machines, and USING has one section per viewer.

## Evidence
- 2026-12-24 20:17 the legal consult covers this phase (`docs/research/legal-phase-23-26.md`, section 4): the texture viewer may be built; sample pictures only from our own test app; Azahar's texture dump and custom textures are described with our own art, no packs and no links.
- 2026-12-24 22:11 the planner started (opus, aa35369121092a621) on `docs/briefs/p26-plan.md`; it first says what phase 25 must still add for the viewers.
- 2026-12-24 22:23 the plan is written (`docs/plans/phase-26.md` rev 1, 4 to 6 h, report `docs/reviews/p26-plan-report.md`): Python only plus one test app key, no core or host change; lanes D, S and T can start right after the revision. The fresh review runs (opus, a7c2c808cff6e69fd, `docs/briefs/p26-review.md`). Its side remark about the linear heap at 0x30000000 is out of date: laz-1901 fixed that on main.
- 2026-12-24 22:32 the review is back: go with changes, 4 blockers, 10 smaller findings, 5 nits, all accepted (`docs/reviews/p26-review.md`); no second core rebuild is needed. The one revision runs (opus, aa35369121092a621), with the lane briefs. Cut: lane M, the live verbs `voices` and `disasm`.
- 2026-12-24 22:43 the plan is final (rev 2, green light): 19 findings checked, none refused, two changed (`docs/reviews/p26-rev2-report.md`). Lane briefs D, S, T, C1, C2 (two parts), C3, V: `docs/briefs/p26-lanes.md`. Worktrees of D, S and T are made.
- 2026-12-24 22:48 lanes D, S and T started.
- 2026-12-24 22:52 lanes S (stems), T (test app) and D (decoder, sheet) done and read, no fault seen, not merged: branch `p26` comes from `p25` b12c0f92
- 2026-12-24 22:56 branch `p26` made from `p25`; lanes T, S and D merged into it (53c370cf); reports docs/reviews/p26-{t,s,d}-report.md
- 2026-12-24 23:14 `p25` is merged into `p26` (f284d874): 165 passed, 15 skipped, no emulator. Lane C1 (settings and flags in live sessions) started.
- 2026-12-24 23:23 lane C1 is read and merged into `p26` (42a121f0), then `p25` with the core fixes and rewind of the controls (05dab897): 121 passed, 9 skipped, fake host only. Three planted faults red (`docs/reviews/p26-c1-report.md`). A new start flag on an old session exits 2, not 13: the plan is corrected. Unproven: any run on a core; `run --record`, the boot flags and the "already applied" text have no committed test. For C2: `session.json` holds the start flags, `patch.bin` and `mods_sha256`, the recipe writes none of them yet.
- 2026-12-24 23:26 lane C2 part 1 (live `set`, `record`, `backtrace`, recipe) runs from 05dab897. Step 9 (viewer calls) is main's, in worktree p26.
- 2026-12-24 23:30 step 9 is on `p26` (891524c5): `gpu.picture`, `gpu.save_textures`, `gpu.depth_image`, `voices.stems`, and the result classes in the package. With `test_p25_controls.py` and `test_api.py`: 33 passed, 7 deselected in 1.15 s. Not run on a real core.
- 2026-12-24 23:37 C2 part 1 is merged into `p26` (d65a8f90; lane acda0b8f, sonnet a4ebaefaaf7a8c419, `docs/reviews/p26-c2-report.md`): live `set`, `record`, `backtrace`, new `status` fields, recipe `set-at` lines and the four start flags. The lane's six files: 89 passed in 191.78 s; planted fault red. Fake emulator only. `run --record` and `save_dir` in `run --json` have no committed test: lane V covers them or main adds one.
- 2026-12-24 23:39 the joined `p26` d65a8f90, eleven files (live, recipe, settings, controls, viewers, rewind, API), Mac, fake emulator: 145 passed, 7 deselected in 127.23s (0:02:07)
- 2026-12-24 23:51 C2 part 2 is read and merged into `p26` (c6a7b419; sonnet ad11dd0494ff9690a, `docs/reviews/p26-c2b-report.md`): `live start --rewind`, `live back`; 116 passed on the fake host, two faults red. Main made `back` exit 2 on an older session, as every other command does (the plan had said 13), with one test row for each of the four new commands (15 passed). Unproven until the core runs it: real drains, a `back` that stops short, `back` at a debug stop.
- 2026-12-25 00:00 lane C3 is read and merged into `p26` (efe85f26; sonnet ab1b4548f1a96232c, `docs/reviews/p26-c3-report.md`): live `textures`, `depth`, `stems`, `status`; 79 passed on the fake host, planted fault red. Main added one refusal to `stems` (f10f0a47): armed breakpoints or watchpoints, because a pass would end at one; its fault was red. The joined branch, six files, fake host: 83 passed in 107.68s (0:01:47).
- 2026-12-25 00:00 lane V (live rows on the new core, five boots) started from efe85f26; brief `docs/briefs/p26-lanes.md`, last part.
- 2026-12-25 00:03 lane G (guide texts, sonnet a3a8551343b385a4f) started from efe85f26, worktree p26-g; brief `docs/briefs/p26-lanes.md` "G". Its claims about a real core wait for lane V and are marked `(p26: core run pending)`.
- 2026-12-25 00:09 `p25` (b6ef5ca5) and lane G (5cd45c3a; sonnet a3a8551343b385a4f, `docs/reviews/p26-g-report.md`) are merged into `p26`: guide sections 2a, 2b, 10a and 12q to 12t; "5 passed, 7 skipped", docs_check PASS. Its find, confirmed in the code: after `live reset` the new recipe segment carries `lid=closed`, but the real core opens the lid at a reset, so the replay differs. The plan's line on kept values was wrong too. Fix: `kept_values` never carries the lid; then the paragraph "The lid differs" in USING 10a changes. Lane V's third boot had one red row, the first frame that sees a `set` (V is on it).
- 2026-12-25 00:15 lane V is read and merged into `p26` (sonnet ad73dee80b2f8d4ed, `docs/reviews/p26-v-report.md`): 13 of 14 live rows green on the real core, four planted faults red. The red one was real: the 3D slider reached the app one frame after the battery. Fixed in core patch 0032 (`p25` cadfcbe7, it writes the shared page at once); on the rebuilt Mac core (4a9a8add) "14 passed in 19.76s". `p26` is now 659d4f2e.
- 2026-12-25 00:15 the replay after a reset no longer closes a lid the session had open (`p26` 14bea1cc): "43 passed in 70.11s"; with the old rule planted two rows are red.
- 2026-12-25 00:15 next: settle the lines marked `(p26: core run pending)`; the as-built review by brief `docs/briefs/p26-asbuilt.md` (opus).
- 2026-12-25 00:17 the marked lines are settled on `p26` (f4ea43e5): STATUS.md, README.md and USING 2a, 2b, 10a, 12q to 12t say what the 14 live rows proved on the Mac and what only a stand-in or made-up data has tested; docs_check passes, no mark is left.
- 2026-12-25 00:17 the as-built review (opus a5dc89341955369ef, brief `docs/briefs/p26-asbuilt.md`) is running on 659d4f2e.
- 2026-12-25 00:23 the as-built review is back (opus a5dc89341955369ef, `docs/reviews/p26-asbuilt-review.md`): ship with changes, 1 blocker (a freeze on an unmapped address ends a live session), 4 SHOULD, 5 NIT, all accepted. Brief of the one fix round: `docs/briefs/p26-fixes.md`; a re-check follows because of the blocker.
- 2026-12-25 00:28 the fix round of the as-built review runs on `p26-fix` (sonnet a88f4483e8e9a80a5, `docs/briefs/p26-fixes.md`); then one opus re-check of the blocker.
- 2026-12-25 00:38 the fix round is read and merged into `p26` (f32b4e0e, `docs/reviews/p26-fix-report.md`): "292 passed, 40 skipped in 176.63s", docs_check PASS, the live rows on the Mac's real core "14 passed in 11.48s" (runs/p26/v/fix-p26.log). The opus re-check runs (a0377baa2a42dea8d, `docs/briefs/p26-recheck.md`).
- 2026-12-25 00:44 Windows PC, tree c6f8436a (before the fix round): `test_p26_live.py` "14 passed in 16.72s". The changed Python runs there again after the re-check.
- 2026-12-25 00:49 Opus re-check of the fix round: ship with changes, B1 fixed, no blocker left (docs/reviews/p26-recheck-report.md). To fix now: a film that fails in the one frame of `load-state` or `reset --shot` ends the session; wrong frame count and replay lines when a rewind point drains at the last cut and the film then fails; any host error taken for the film's. May wait: MINOR 4, a sound failure at the end of a run hides a breakpoint stop, a fault or an app exit.
- 2026-12-25 00:57 the re-check's SHOULD 1 to 3 and NIT 5, 6 are fixed on `p26` (437e177e before the history clean-up, 5656aa20 after it): five new rows red first, then test_p26_live_verbs.py "32 passed", the wider set "339 passed, 16 skipped"; the live file on the Mac "14 passed in 13.91s" (runs/p26/v/live-mac-2.log). MINOR 4 waits. The PC repeats both live files on the same code (runs/p26/pcdev/job.log).
- 2026-12-25 01:11 Windows PC, final code (tree 437e177e): `test_p26_live.py` "14 passed in 15.78s"; Mac "14 passed in 13.91s" (runs/p26/v/live-mac-2.log).
- 2026-12-25 01:11 `main` with the 1.7.0 texts is merged into `p26` (e055ea26). Quick tests on it: 1697 passed, 358 skipped, 3 failed: two need a built host and pass in `p26-v`, the third was the ABI pin above, fixed.
- 2026-12-25 01:16 the PC pass on the final host code started (runs/p26/pcdev/job.log). It keeps the DLL add80ded4289f349…: since tree 437e177e only comment lines changed in the patches.
- 2026-12-25 01:20 the PC pass on the final host code is green: `test_p26_live.py` "14 passed in 15.74s", tree a87705bf, guard quiet, lock released (runs/p26/pcdev/job.log).
- 2026-12-25 01:21 a check of what no real core has run yet has started: `run --patch --mods --record --username --birthday` and live `backtrace`, `stems`, `--patch`, `--mods`, `--username`; one script, four short boots (runs/p26/cli/prove.py, log prove.log beside it). It lives outside the tree, so the full suite still counts for the release.
- 2026-12-25 01:29 the untried options ran on the Mac's real core at 01:26, all right ("bad []", runs/p26/cli/prove-3.log; the first two logs hold faults of the script itself).
- 2026-12-25 01:29 that check found one bug: `stems` in an app that switches its sound on during the run wrote 22 silent files, because setting a voice up moves its `sync_count`. Fixed on `p26` (96400f4e): such a voice no longer counts as sounding. The new row was red before ("1 failed, 4 passed") and green after ("5 passed"); on the real core `stems` now writes mix, voice-00 and voice-01.
- 2026-12-25 01:29 the same check on the Windows PC, tree a39fb3cf, DLL add80ded4289f349…: "bad []", rc 0, guard quiet (runs/p26/cli/prove-pc.log). Texts on `p26` (4f2eb3c0) say both machines.
- 2026-12-25 10:13 closed: merged into `main` with c9116b04; both reviews' findings are fixed, the live file passed 14 of 14 on the Mac and on the PC, and USING has sections 12q to 12t. It ships with 1.8.0 (laz-2700).

## Pointers
- Plan section: `docs/plans/roadmap-2.md:310`
- Review: `docs/reviews/p26-review.md`

## Lessons and notes
- Wish of an app project, 2026-12-25, no hurry: live sessions have no setting for the 3D slider; batch runs reach it through the core option citra_factor_3d. Not planned yet.
- Needs phase 25's core and phase 23's legal consult.
