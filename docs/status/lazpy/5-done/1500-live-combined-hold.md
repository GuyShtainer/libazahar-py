---
id: laz-1500
title: lazpy
order: 1500
kind: phase
page: One live step that holds touch, C-stick and buttons together for N frames (asked by a peer session's camera tests)
hours: phase-15
---
# Live step that holds touch, C-stick and keys at once

## What it is
A peer session's camera rows need a finger held on the bottom screen while the C-stick turns the camera. Today a live
`do` runs its steps one after another; `touch` and `cstick` (python/libazahar/_live_steps.py:174, :213) each go through
`build.touch` for their own frames, and the C-stick has no key bit, so the two cannot be held together. Asked shape:
one step taking {touch x,y | none, cstick dx,dy | none, keys mask, frames}, holding all of them each frame, then
releasing. A stick-only version that leaves a held touch in place also covers it.

## Exit gate
To set in its phase plan (after v1.5.0): the step's JSON/text shape, a live test that holds touch + C-stick for N
frames and reads both back in the guest (the test app), and the install sha it ships in, told to the asking session.

## Evidence
- 2026-12-21 23:18 planning started (opus), brief docs/briefs/p15-plan.md; builds and merges wait for the v1.5.0 release.
- 2026-12-21 23:29 plan written (opus adf95da77341b0e6d, 199 lines): step `combo [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N`, host ABI stays 10, live protocol 7; about 2.9 h. Opus review a97656f50f36562a8: GO AFTER FIXES, 1 blocker (the recipe flush before the guarded one), 15 findings; 2026-12-21 23:29 revision with the planner.
- 2026-12-21 23:35 revised plan in docs/plans/phase-15.md (all 15 findings taken, answers in its section 7). Next: lane briefs; no lane starts before v1.5.0 is out.
- 2026-12-22 01:24 v1.5.0 is out; lane combo15 started from d9fd2c4 (sonnet a2debe095590df945).
- 2026-12-22 01:34 combo15 merged as 18a858b (sonnet a2debe095590df945; report docs/reviews/p15-combo15-report.md: 144 passed, 1 skipped; two planted faults RED).
- 2026-12-22 01:35 test 7 on the Mac core: 7a passes (30 whole frames, touch 160,120, circle 113,-75, C-stick steady, A, ZR all together, all let go together); 7b FAILS: 9 whole frames, not 10. Cause measured, and older than this step (v1.5.0 has it): a release that falls after the last frame of a `do` goes through `set_input`, outside exact mode, so the guest sees it from about 5 ms into the last held frame. It hits hold, circle, cstick, motion and combo when they end a `do`; `press` and `touch` carry their own release frame and are fine; an app that reads right after the VBlank never sees it. The recipe has the release one frame edge later, so live and replay differ.
- 2026-12-22 01:39 the fix (hold the release back and give it to the next batch as a frame 1 input) is with lane end15 (a32692ba5759a8053), which owns the holder file. Test 7 runs again after that merge.
- 2026-12-22 01:59 end15 merged as 37ef250 after its tree (cf5f09a) was tested whole: fast suite "1113 passed, 19 skipped" (18 Windows-only, 1 priority check);
  test 7 on the Mac core passes, 7a and 7b (10 whole frames when the combo ends its `do`). Not run on the PC, not hardware.
- 2026-12-22 02:06 as-built review (opus adb0a87d0460b66be, docs/reviews/p15-asbuilt.md): SHIP WITH CHANGES. High: a release waiting for frame 1 is forgotten when a
  breakpoint stops in frame 1 (from the release fix 562cf8e). All 8 findings taken; lane fix15 (docs/briefs/p15-fix15.md) builds them.
- 2026-12-22 02:16 older live-session tests on the Mac emulator, merged tree before the review fixes (same tree as 37ef250; runs/p15/livereg.sh in
  worktree end15): "335 passed, 12 skipped, 2 errors"; the skips are Windows-only, the 2 errors were LAZ_CORE_OLD not set. Those
  tests with runs/p9/core-lazpy2 as the old core: "3 passed".
- 2026-12-22 02:28 the review's fixes merged (f7017ad; lane fix15, report docs/reviews/p15-fix15-report.md): "1129 passed, 19 skipped, 194 deselected", 12
  planted faults RED. New test_p15_open_frame_live.py on the real core (Mac): "2 passed"; without the Emulator half "1 failed" (A went down again
  with the touch), without the holder half "1 failed" (the combo is not let go). `up all` lets go of keys only; touch and sticks need the 1-frame
  combo in USING.md, proven by the same test. Opus re-check and the live tests on f7017ad are running.
- 2026-12-22 02:36 opus re-check (docs/reviews/p15-recheck.md): SHIP WITH CHANGES, the first-frame rule is right. Its 4 small changes, and the older
  suspicion that a stop before the first frame with the automatic shot ends the session, are fixed in lane fix15b (tests, each RED without its fix
  on the fake); fast suite and the real-core test are running.
- 2026-12-22 02:44 all live tests on the Mac emulator, tree f7017ad: "340 passed, 12 skipped" (skips are Windows-only), old-core tests included.
- 2026-12-22 02:44 fix15b merged (14c62ca). Fast suite "1132 passed, 19 skipped, 197 deselected"; test_p15_open_frame_live.py on the real core "3 passed".
  The older suspicion was a real bug: with the no-frame guard out, a breakpoint on `main` before the first frame plus the automatic shot ended the
  session ("no frame has been delivered yet", reason crashed).
- 2026-12-22 02:59 all live tests on the Mac emulator again, on merged main 14c62ca: "341 passed, 12 skipped", log livereg.log in the end15 worktree.
- 2026-12-22 03:30 live tests on the PC emulator at 14c62ca (03:16-03:27, one lock, runs/p15/pc15/emu3.out): "34 passed, 319 deselected", rc 0, nothing
  skipped (test 7 and the open-frame tests are in it). Shared graphics memory (BAR1) 227 of 256 MiB before and after.
- 2026-12-22 04:26 exit gate of docs/plans/phase-15.md: lines 1 to 5 met on both machines (test 7 in runs/p15/pc15/emu3.out and meas4.out; tests 8 to 12b, 13, 14, 15, 16 in
  win2.out and win5.out; the same on the Mac), line 6 met but for its last part: the asking peer session gets the step's shape and the install sha once Guy
  lets phase 15 onto the PC's shared install. Waiting for that word, and for the push.
- 2026-12-22 07:10 Guy answered (07:10, asked directly): push phase 15 = "Yes, push it"; put it on the PC's shared install = "Yes, tell them first" (tell the
  users, wait until none has a live session open, then switch); delete the 14 old worktrees with their branches and loose files = "Yes, delete them";
  delete the 4 local backup branches = "Yes, delete them". No new release: v1.5.0 stays the published one.
- 2026-12-22 07:12 PUSHED d9fd2c4..a485474 (54 commits; runs/p14/push-8.txt no FAIL; key-bytes history scan "4778 blobs, 0 hits", runs/p14/check13-p15.txt).
  CI on a485474: test-windows 50978756211, test-windows-live 50978755907.
- 2026-12-22 07:14 found: the PC's LIVE install was never moved to v1.5.0. The 01:20 switch moved the native and py routes; D:\lazpy\live still runs code
  7d210438a0 (live protocol 6) with host fd283b9f and core 42cde0de (p13f). core/ patches and host/ sources are the same in all three (only
  core/README.md differs), so only the Python changes for its users. Both PC users were told before the switch; nothing is switched yet.
  Recipe: `tools/win/stage_live.py stage` on the Mac, tar to D:\lazpy\dl\p15up, clone D:\lazpy\src\lazpy-v150 moved to a485474 by bundle; live install
  with host and core DLL from C:\lazpy\deploy-win-76f6a295f3 (fb821034, e0b8d4f5); py route with deploy_py.py (BASE=a485474, CLONE=lazpy-v150,
  INPUTS=runs/p14/attested/build.inputs), DRY=1 first.
- 2026-12-22 07:14 PC's shared install switched after both users said ok. Live route: code D:\lazpy\live\code\a4854740b0, live protocol 7, host fb821034 and
  core e0b8d4f5 (the v1.5.0 files). Script route: C:\lazpy\deploy-py-4093d29601, fingerprint 033e2e5666f2, same on Mac and PC. Native route unchanged.
  Rollback: D:\lazpy\live\live.env.before-p15.json, live_pc.before-p15.py; C:\lazpy\STAMP.before-p15.json.
  Live smoke on the PC: `combo touch 160 120 circle 24000 -16000 cstick 20000 12000 keys A 10` held all four for exactly 10 whole frames (f=121 to 130), all
  let go at 131. Script route boot: "GATE lane-pc PC PASS". Both users were sent the ids and the step's shape. Not checked by us: a peer's own saved
  states on the new install (same core version; that peer will report).
- 2026-12-22 07:17 deleted, as approved at 07:10: 11 phase 9 worktrees, 3 phase 8 ones, their 14 branches, and the 4 main-before-* branches (list with old tips in
  ~/.claude/cleanup-logs/libazahar-py.md); on the PC, this phase's own upload folder and smoke session. Phase 15 closed.
- 2026-12-22 07:37 the asking peer session reports from the new PC install (its words, not run by us): one of its states saved before the switch loads, 60 frames, normal
  picture (the only old state tried); rows of short combos with a moving touch X give a smooth slider drag under a held C-stick, and lifting the finger
  while the stick stays held works; its finger-and-stick camera rows pass. It asks to be told before any further switch (live sessions still open).
- 2026-12-22 CI on a485474: no test failed (fast 1117 passed, live 110 passed), but skips_check refused 6 phase 15 tests missing from the allowed-skips
  lists. All 6 ran on the PC (win5.out "56 passed", emu3.out "34 passed", no skips). Lists fixed and pushed alone as e972b7d (CI-only grant).
  test-windows-live shows green on GitHub even when its RESULT line says NOT A PASS: read the RESULT line, not the colour.
- 2026-12-22 07:38 CI on e972b7d green: test-windows 50981026230 (1117 passed, 0 skip problems), test-windows-live 50981026232 (110 passed, "RESULT: PASS (lavapipe)").

## Pointers
- Plan section: docs/plans/phase-15.md (brief docs/briefs/p15-plan.md)
- Review: docs/reviews/p15-review.md (GO AFTER FIXES)

## Lessons and notes
- 2026-12-21: asked by a peer session for two of its camera rows (measured on the phase 13 PC install that day):
  "No rush. When you schedule it, a one-line reply with the step's JSON shape and the install sha it ships in is
  enough." They accept the PC session cap as it is (at most 3 live while 8 GB are free).
- 2026-12-22 follow-up, not in this phase: the host knows whether a debug stop left a frame open (`frame_done` in the core's record, host/dbg.c:124) but
  `azh_result` does not carry it. With it in the next ABI, inputs of an open later frame could be counted exactly instead of only documented.
