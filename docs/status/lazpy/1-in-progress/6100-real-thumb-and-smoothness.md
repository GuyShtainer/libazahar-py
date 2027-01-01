---
id: laz-6100
title: lazpy
order: 6100
kind: phase
page: a stick that moves like a real thumb, and a number for how smoothly the picture moves
hours: phase-61
---
# A stick path in live, a pad profile, and a measure of smooth motion

## What it is
Asked by one of our 3DS ports on 2026-12-31, for walking speed that follows how far the
Circle Pad is pushed and for a C-stick camera curve. Order they want: 1a and 2 first, then 1b and 1c. No hurry before
their plan is written.
- 1a. A live step that plays a path for the Circle Pad and the C-stick: from X0 Y0 to X1 Y1 over N frames, or a file with
  one value per frame.
- 1b. A pad profile over any input: rest offset, small jitter with a fixed seed, a largest reach below the full value, the
  console's own rounding and averaging. Named profiles ("new pad", "worn pad").
- 1c. Read a recording made on a real console into that path; the probe script format MCPT of 3DS-MCP is the likely input.
- 2. Smoothness of a recorded run or live: per shown frame how many pixels the background moved since the frame before
  (whole-picture shift, top screen, a chosen box), a small box (the player) apart from it. A list per frame and a summary:
  largest jump between neighbouring frames, repeated pictures, a pass limit the caller gives. New and Old 3DS.

## Exit gate
Set by the phase's plan (one opus plan, one review loop) before anything is built.

## Evidence
- 2026-12-31 23:47 1.19.0 is public, so this is the next phase. The planner started (opus, a82f9a9db760d54df) on `runs/p61/briefs/P.md`; it writes `runs/p61/phase-61.md`.
- 2026-12-31 23:58 The plan is written (23:47 to 23:54, 181 lines); its riskiest bet is that one shift number can be trusted on a real 3D scene, which step 0 measures first. One fresh opus review runs since 23:55 (a367f78cbc532a242) and writes `runs/p61/review-61.md`.
- 2027-01-01 00:03 Review (23:55 to 00:02): ACCEPT WITH CHANGES, runs/p61/review-61.md: 2 blockers (the pad profile only), 9 major, 14 minor. The stick path can start at once; the smoothness part waits for step 0's verdict; the pad profile and the console recordings are the second release. The planner revises (a82f9a9db760d54df) and writes the briefs K.md and S0.md. Three questions on pad scans, pictures a second and movement by time went to the asking project; nothing waits for them.

## Pointers
- Plan section: docs/plans/phase-61.md (revised after its review)
- Review: runs/p61/review-61.md

## Lessons and notes
- There already (docs/USING.md): `run(inputs=[(frame, Circle(x, y)), ...])` and `CStick` per frame, section 4; one record
  per frame from a file with `azhost --inputs FILE` or `python -m libazahar run`, 7, 9 or 15 fields, section 4a; the live
  steps `circle X Y N` and `cstick X Y N`; `emu.record`, section 12j. Section 21 `compare` finds a shift in time between
  two builds, not a shift of the picture.
- Averaging (USING section 4): with `exact_inputs=False` the stock path rounds the Circle Pad and averages its last 3 polls;
  with exact inputs on (what a live session uses) that history is flushed and a value arrives at once, which a real pad never
  does. So the profile of 1b has to do the rounding and averaging itself there, and must not do it twice with exact inputs
  off. The C-stick is not averaged in either mode; whether a real console averages it is not checked.
- Starts after 1.18.0 is public and lazpy.15 is joined and released.
- 2027-01-01 00:06 The asker's answers (from their code, not measured): the pad is read once per screen frame, the game logic runs at 30 a second; the top screen shows up to 60 pictures a second on a New 3DS, 30 real scenes with one halfway picture between two; movement is a fixed step per game tick, so a late tick slows the character and does not make it jump. An even run of repeats is no fault, an uneven one (1, 1, 3, 1) is. Judge only while the map scrolls, on what the app handed to the screen. No recordings judged jerky or smooth exist.
- 2027-01-01 00:15 The plan was revised by its review (00:02 to 00:13, finding table in its section 11) and is in docs/plans/phase-61.md. Started: lane K (part 1a) and step 0 of part 2. Part 2 is built only if step 0 allows it.
- 2027-01-01 00:23 Step 0 is done (00:16 to 00:22, runs/p61/s0/report-s0.md): no row of the stop rule triggers, part 2 is built for flat scrolling and 3D scenes. Figures, constants and what stays unproven: docs/plans/phase-61.md section 6. A late picture is found by `holds` only, never by the jump. Lane S started.
- 2027-01-01 00:29 Lane K (part 1a) is built and merged at fee41f88: 593 tests of the step, library, live and hunt files passed; the one failure, a pin on the old protocol number, was repaired and its file passed (14); on the emulator 6 passed, and 2 more after the probe app was built. All five red proofs red. Report runs/p61/k/report-k.md. Guide: docs/USING.md 2b.
- Open points of lane K, for lane W or the review: a `# do` comment in a live recipe has no length limit while a replay refuses a line over 511 bytes, so a long `live do` may make its recipe unplayable (seen once with a planted long text; not yet shown on the code from before); the C-stick path and both sticks together on the real app; a library state made from a path file on the real core; the library file moved to another drive on Windows.
- 2027-01-01 00:40 Lane S (part 2, the matcher, the file reader and the test app's scrolling picture) is built and merged at 0f6fdcb2: 12 own tests, 605 not slow, 27 slow (after the tone app was built; the first run had 1 failure, 3 skips and 2 errors for want of it), host test ok, gate C 28; all four red proofs red. Report runs/p61/s/report-s.md. Nothing has run on the joined code yet: once, after lane W.
- 2027-01-01 00:40 Two decisions for lane W: a `cut` made by our own load, back or reset does not count towards the one row in ten that makes `check` say "cannot tell"; a shift of exactly max_shift stays `cut`, and the guide says so. Lane W started, brief runs/p61/briefs/W.md; it also takes lane K's long recipe comment.
- 2027-01-01 00:41 1.20.0 needs no new core: core, host and the released test app are 1.19.0's, so it is staged in the carry mode of tools/mkrelease.sh. A lane prepares its scripts with dry runs only (runs/p61/briefs/REL.md); the review brief is written (runs/p61/briefs/R.md).
- 2027-01-01 00:52 Lane W stopped after steps 1 to 5 (61-w at faf82409; 889 not slow tests passed, 9 Windows-only skips) because tests/testapp_log.py did not know the start-line names `scroll` and `irrst`. Allowed that one line. Decided too: a gap in frame numbers is our own doing, so it does not count towards the one row in ten either.
- 2027-01-01 00:56 Lane REL is finished: runs/p61/rel/REPORT.md, branch 61-r at b23f420d (carry mode takes all 18 files of 1.19.0; self-test 111 of 111, test_mkrelease 4 passed, docs_check PASS). Dry runs passed up to pre.sh: 23 PASS and 1 FAIL, the history check: line 12 of this file held a private word in the unpublished commits 117ed8a9..b182a493. The tips are clean and GitHub never had it. Those commits are rewritten once lane W is joined, before the first push. Open: three CHECK-W and two TODO places in the notes, skip lists for the new tests, how the Mac host zip is made.
- 2027-01-01 00:56 61-r is merged at be585fdf: its change to the release check was read, no check is weaker, five planted faults for the Linux files are new, and the pinned digest equals GitHub's file and our copy.
- 2027-01-01 01:06 Lane W is finished and merged at 9fe9680f (runs/p61/w/report-w.md): not slow 889 passed at faf82409, then 357 passed, 8 skipped (Windows only) for what changed after it; slow 12 passed, 2 failed; docs_check PASS; six planted faults red. The long recipe comment is cured (a fault from before phase 61).
- 2027-01-01 01:06 The two red tests, judged by the main loop in 16fb909b: T10 asked for a jump of exactly 0, while a shift is told to a quarter pixel, so 0.25 is allowed. T7's small box had 1 wrong number (7 px down; the background moved 7 there). Redrawing the app's pictures without an emulator, 27 of about 11,000 small-box numbers were wrong, up to 1 in 180 where the block fills 42 % of the box, and they did not follow the background. A stricter fit limit (0.2 for 0.5) removes most of them and up to half of the right ones, so the matcher stays; the guide says how far a small box can be trusted, `jump` and `check` never use it. T7 allows one wrong number; both pass, a planted fault gave 18 and red.
- 2027-01-01 01:06 Still unproven: smoothness on other content than the scroll app and the one real scene of step 0, on Windows, the cuts of --rewind and save-extra-frames on the real core (unit test only), a library state made from a path file on the real core.
- 2027-01-01 01:07 No separate joined run: 61-w held lanes K and S, and 54-int adds only the release tools (own tests passed in lane REL), so 889 and 357 passed without the emulator are the joined result. Not yet run on the joined code: the emulator tests of the other live files (some 35 files reach the changed live and record code); the release gates run them once, after the review's fixes.
- 2027-01-01 01:13 As-built review (opus, runs/p61/review-asbuilt.md): GO AFTER FIXES, 1 blocker, 9 shoulds, 13 notes. Blocker: one step of 18 to 40 px in a slow walk was a cut and passed. All ten are accepted (brief runs/p61/briefs/F.md). Corrected: the "up to 1 in 180" of the small box, noted here at 01:06, came from a plain block only; a patterned block is wrong up to 1 in 4 with the old fit limit, so the small box gets its own limit of 0.2 after all, and T7 must have no wrong number.
- 2027-01-01 01:19 Lane F is finished (61-w, tip d402ccae, runs/p61/f/report-f.md), diff read by the main loop: not slow 28 passed, slow test_p61_live 5 passed, docs_check PASS; the new tests on the old code 9 failed, 9 passed. Not cured, with reasons in the report: notes 2, 4, 9, 12, 13; the cure of note 8 (a look is forgotten at a reboot) was not exercised. The second look at the blocker runs.
- 2027-01-01 01:26 Second look (opus, runs/p61/review-b1.md): NO GO. A jerk of the whole box is cured; a jerk of 8 of 12 tiles still passed, and one still tile turned a jerk into a held picture. Accepted, with its three shoulds; the main loop builds the cure on 61-w.
- 2027-01-01 01:31 The cure is a214fc6b on 61-w: a row is a cut when at least 4 tiles are lost and at least as many as are told (exactly half counts too), decided before "is it still held"; our own cuts are named in every answer; the step size is told as a bound; the guide gives the passes of even walks for each box size (78, 50 and 34 of 80 for 400 x 160, 200 x 100 and 128 x 96). Test file 21 passed, slow test_p61_live 5 passed, docs_check rc 0; the three new cases fail on the old code. The reviewer's sweep: 8 of 1936 jerks pass, none in a full-size box. The last look runs.
- 2027-01-01 01:34 Third look (opus, runs/p61/review-b1.md): the cure is built as meant, nothing newly broken; one narrow case left at 200 x 100 (13 of 900 jerks of the near ground alone unseen, none of 700 at 280 x 140, 400 x 100 and 400 x 160). Cured by the guide's advice (280 x 140 or more, or the full width and at least 100 high), which the reviewer calls a GO with no further review. Stricter rules were tried and cost even walks at full size. Merged at 6ac76407 (61-w at 3768df4d); the joined files are the same as on 61-w, so its tests count.
- 2027-01-01 01:39 The unpublished commits of 54-int are rewritten by clean-history.sh: 182 commits, same tip tree, tip an older commit (old tip in refs/backup/61-before-clean). Scanned after it: none of the 20 versions of this item and no commit message holds a private word. Hashes after 117ed8a9 noted here before 01:36 are the old ones.
- 2027-01-01 01:39 Correction: the emulator tests of the other live files run in the full suite on the PC (clone-pc.sh), not in gates-mac.sh, which runs the fast suite and the slow tests of phase 61.
- 2027-01-01 01:41 Release tree an older commit (version 1.20.0): check.sh BAD=0; the clone with only what GitHub's live Windows job has: 1 passed, 4 skipped as allowed; the 1.19.0 state fixture is made on the PC (/d/lazpy/p61/fixture-v1.19.0). The push of the branch was refused by the automatic check; nothing is on GitHub.
- 2027-01-01 01:43 Guy allowed the push command: branch release-1.20.0 is on GitHub at an older commit (key scan 11048 blobs, 0 hits; push check 0 FAIL); host build 53057164503 and Linux test 53057167003 started.
- 2027-01-01 01:51 Night: his standing word (12-26, 12-29) covers publishing 1.20.0 after green gates, not deleting the release branch. Lessons of the release's first hour: headless-host-run-lessons.md, "A release that carries its core".
- 2027-01-01 01:52 Second release: lane K2 (sonnet) started on 61-k2, new files only, beside the release of 1.20.0.
- 2027-01-01 01:59 Mac gates of an older commit (01:53): BAD=0; docs PASS, fast 2198 passed and 20 skipped, slow tests of phase 61 5 passed; the 1.20.0 state fixture is made. GitHub host build 53057164503 success; the files staged twice came out equal.
- 2027-01-01 01:59 The file check stopped at one line: the release notes wrote box sizes as "280 x 140", which it reads as a speed. Reworded to "280 by 140" (release commit an older commit); check.sh now runs that word check before the push. Check 12 (131 old hits, all public already) is accepted as listed in check12.accepted.
- 2027-01-01 01:59 Lane K2 is done (01:52 to 01:57, runs/p61/k2/report-k2.md): 61-k2 f659c4f9, 24 passed, docs 8 PASS, 5 red proofs RED. Accepted by reading both modules against the plan: the C-stick is never averaged (4.1 and decision 3 over the wording of 5.2), each read is rounded and then the mean cut, a path file over 36,000 frames is refused. Nothing ran in a core yet. Lane W2 started on top of it, branch 61-w2.
- 2027-01-01 02:00 Lessons of this block: headless-host-run-lessons.md, "A release that carries its core" (text checks before the push) and "A stick like a real pad".
- 2027-01-01 02:03 The result lines of the notes (an older commit) and of STATUS.md (an older commit) are filled before the installs, because install.ok proves one commit only: open lines would have cost a second full round on the PC. Two started installs were stopped for it. pre.sh now refuses an open TODO(result) or CHECK-W line. bump.py held the old line and made check.sh fail on its own copy: fixed, BAD=0.
- 2027-01-01 02:44 Fresh installs of an older commit passed on both computers (02:43). Mac: clone-mac BAD=0, a state of 1.19.0 loads. PC: shards 1173 and 1305 passed, runs-alone 82 passed, extra 39 passed, clone_check rc 0. Final commits pushed to release-1.20.0 after the key scan (0 hits) and the push check (0 FAIL); GitHub's tests run on them.
- 2027-01-01 02:51 The history was tidied before the release. Nothing is published.
- 2027-01-01 02:56 The history was tidied before the release.
- 2027-01-01 02:56 NIGHT DECISION (the main loop's, not Guy's): the clean history should go out under the new branch name release-1.20.0-2, with no forced push and nothing deleted, then host build, staging, installs, GitHub's tests and a new audit. The automatic check refused the command that sets the old release state aside and pushes that branch. Nothing was moved or pushed. It waits for Guy.
- 2027-01-01 02:56 ci-gate.sh on an older commit was stopped, because that commit will not be published. GitHub's own runs of it go on.
- 2027-01-01 03:08 Lane W2 (the pad wired in, `stick`, live protocol 19) handed back at 03:06: runs/p61/w2/report-w2.md. Not-slow suite 2221 passed and 1 failed (the help pin, corrected, its file 14 passed); slow: all failures were test apps and an old core missing in that worktree, passed once present.
- 2027-01-01 03:08 The main loop closed its open point 1: a copy with a thumb is now refused when it joins Wireless (c04b5b1a, with a test). 54-int joined into 61-w2 (5444ed1c): 90 touched tests passed. The whole suite on the joined tree runs once, after the review.
- 2027-01-01 03:08 Open for the review (runs/p61/briefs/R2.md): with exact inputs a full step arrives over about three frames (74, 93, 98 %).
- 2027-01-01 03:21 As-built review of the pad: GO AFTER FIXES, 1 blocker, 5 shoulds (runs/p61/review-pad.md). Blocker: with exact inputs each mean started from the already averaged position, so a full push stayed at 153 of 154 for good. Ruling: the mean starts from the previous frame's wanted position, so a step is whole on the second frame.
- 2027-01-01 03:29 Fixes in on 61-w2 (8db2bac1, db79b75b, 6d634530): findings 1-5 cured, the missing tests of 6 added, each red on the old code; 89 stand-in tests and 6 live ones passed (runs/p61/w2/report-f2.md). The reviewer's patch had a fault of its own (the frame after back(1) was not bent), cured. Left open: another input changed at an open frame can bend that frame to another stick value.
