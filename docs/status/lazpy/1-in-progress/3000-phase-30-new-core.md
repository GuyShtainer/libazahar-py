---
id: laz-3000
title: lazpy
order: 3000
kind: phase
page: New emulator core: a log of system calls and a list of draw calls (faster rewind waits for the next version)
hours: phase-30
---
# Phase 30: one new core with three parts

## What it is
Core lazpy.7, host ABI 13, live protocol 10: the call log (must), lighter states (Guy: "Build it anyway"), the draw list (Guy: "Yes, it may wait").

## Exit gate
The test plan of section 4.5 passes on the Mac release core and the PC dev core; one opus as-built review without an open blocker.

## Evidence
- 2026-12-25 17:17 lane A builds the base (brief `docs/briefs/p30-A.md`, branch and worktree `p30`, core tree `runs/p30/devcore-mac`). Order after it: main reads the base, writes the briefs p30-B and p30-C (lists B and C of plan 4.4), starts both from the base commit in worktrees p30-b and p30-c, and sends lane A part 2 with phase 29's decisions (a) to (c).
- 2026-12-25 17:35 the base is ready: 3d4d6c6d on branch `p30` (44 names, core says lazpy.7, all patches fuzz 0; host checks 0 failed; pytest 345 passed, 7 skipped; an old test app boots, new calls answer off or empty). The two layouts and hooks are described in `host/azhost.h`, block "ABI 13".
- 2026-12-25 17:35 lanes B (call log, `docs/briefs/p30-B.md`) and C (draw list, `docs/briefs/p30-C.md`) run from that base. Lane A's part 2 (kept core lazpy.6, curl line, lighter states) waits for phase 29's decisions (a) to (c): send it to agent a032771b9f363858c, or to a fresh sonnet with `docs/briefs/p30-A.md`.
- 2026-12-25 17:41 lane C merged into `p30` (6fba5f84; tip 70712a81): row D1 green 4 passed, red with `draw_drop` 2 failed. Not proven live, for the as-built review: vertices sent one by one, texture copies, more than 2048 rows, an empty frame. `docs/USING.md` still lacks the draw list (step 4).
- 2026-12-25 17:41 decisions of phase 29 (`runs/p29/shares.json`; shares hold on a busy Mac): (a) remove string growth (12.1 / 10.6 % of a save, small / large scene), string copy (6.5 / 3.8 %) and the clearing (6.7 / 5.2 %); packing itself 26 / 47 %; (b) level 1 or 3 by row S1; (c) system time 20.7 / 17.7 %, so the buffer is kept while rewind is on; (d) waits for a quiet run. Lane A part 2 started with them.
- 2026-12-25 17:54 phase 29 is closed and confirms decisions (a) to (c); (d): no speed number in the release text without a quiet run (row O1). Under load a raw save takes 0.27 s (small scene) and 0.51 s (large).
- 2026-12-25 17:54 limit of the lighter states: the largest part besides packing is the walk over the object tree (34.8 / 19.1 %), which plan 3.4 does not list and patch 0037 does not touch. Growth, copy and clearing together give at most about 25 / 20 %; more can come only from the packing level (row S1).
- 2026-12-25 18:01 lane A part 2 is back: `p30` tip 09428f64 (kept core lazpy.6 for row S3, curl line, README row). Patch 0037 (lighter states) is on its own branch `p30-0037` (88eb76c2) and NOT in `p30`: row S1 said EQUAL.
  S1 under load 20 to 42, raw save old → new: level 1 large 0.595 → 0.224 s (counts), small 0.358 → 0.136 s with a spread of 0.287 s (does not count); level 3 large 0.582 → 0.289, small 0.237 → 0.150 (spread 0.112). S2 2 passed; S3 and S4 2 passed, planted fault red.
- 2026-12-25 18:01 main's decision: a spread wider than the gain is a busy Mac, not "no gain", and Guy wants this part even for a small gain. S1 runs once more with `runs/p30/s1q.sh`, same rule and tool, only when the Mac is quiet; a loaded run is thrown away unread. PASS: `p30-0037` is merged. EQUAL or FAIL on the quiet run: it stays out, and Guy is told.
- 2026-12-25 18:01 keeping the buffers showed no gain (0.224 s both ways); the quiet run measures it once more, and without a gain that code (env LAZPY_STATE_KEEP, worker operation `state_keep`) is cut before the merge. The Windows line of 0037 was never compiled: the PC dev build must cover it.
- 2026-12-25 18:07 lane B merged into `p30` (18ebd9e5; lane tip 94aae10a; report /tmp/libazahar-py-p30-b-report.md): rows C1 to C5 green, each planted fault red once.
- 2026-12-25 18:07 step 3, Mac half (0083b8ff on `p30`): `Emulator(calls=)`, `emu.calls`, `calls_path` on GuestError, HostTimeout and HostCrashed, `calls.txt` after a fault. Joined dev core with faults on, without 0037: `runs/p30/core-join/azahar_lazpy_libretro.dylib` (made by `runs/p30/join-core.sh` in lane B's tree; 44 exports; both patches come off again without fuzz).
  On it: C1 to C4 4 passed, C5 and D1 passed, `draw_drop` turns D1 red; the 43 test files that touch the changed code 702 passed, 41 skipped, 3 failed, and those 3 (C1 to C3) passed after `make testapp`.
- 2026-12-25 18:24 step 3, PC half (ade74dab on `p30`), step 3 is done: joined dev core with faults on, without 0037, built on the PC by `runs/p30/pcdev/up/job.sh` (log `runs/p30/pcdev/job.log`; 39 patches, 0 rejects; 44 exports match core/EXPORTS; host builds, abi=13; one boot ok). C1 to C5 and D1: 10 passed on Windows.
  Core: `C:/lazpy/w/p30/build-dev/azahar_lazpy_dev.dll` (sha256 dd5991d8...), job files in D:/lazpy/p8/p30-dev and p30look; both PC folders go when 1.9.0 is public. S2 and S4 run there only if 0037 comes in, after a rebuild.
- 2026-12-25 21:12 row S1: three tries (19:08, 20:43, 21:12), all "loaded", so thrown away unread; `p30-0037` is still not judged. Each started just under the limit (load 5.6 to 6.0) and went over it once the run's own work was added. The Mac idles at 5 to 6 because the VS Code C++ helper (cpptools), a VS Code helper, suggestd and the macOS storage scan each hold about one core for hours. The limit stays 6. Waiting again is useless until those are gone: then run `runs/p30/s1q.sh` again, on an idle load of about 4 or less.
- 2026-12-25 23:56 Guy, in the question box before sleep: push of the branch `release-1.9.0` tonight, once review, full tests and legal check have passed: "Yes, if all passes (Recommended)" (public branch, later fixes to it included; `main` does not move; publishing is asked again). Close System Settings and end the storage scan and suggestd once: "Yes, stop them (Recommended)"; done 23:54, the scan is gone, macOS started suggestd again by itself.
- 2026-12-25 23:56 step 4 started (brief `runs/p30/brief-step4.md`, branch `p30`). Row S1 waits again with `runs/p30/s1q.sh`; it now starts only on a load under 4.5, the limit during the run stays 6.
- 2026-12-26 00:14 step 4 is done on `p30` (8b26289b..2690d90b, report /tmp/libazahar-py-p30-step4-report.md): live verbs `calls` and `draws`, `set calls=`/`draws=on|off`, protocol 10, `run --calls`, guide. Without an emulator 829 passed, 11 skipped (Windows only); real core 90 passed and 1 error (missing `build/testapp-probe.3dsx`; copied from runs/p9/905, then 1 passed); planted fault red. 2690d90b (guide text of the lighter states) is dropped if 0037 stays out.
- 2026-12-26 00:14 step 5 started: as-built review, brief `runs/p30/brief-review.md`, result /tmp/libazahar-py-p30-review.md. The Mac's load is over 250 from other work, so row S1 waits.
- 2026-12-26 00:21 step 5, as-built review (by reading, /tmp/libazahar-py-p30-review.md): `p30` SHIP WITH CHANGES, no blocker; 0037 SHIP WITH CHANGES and only after a quiet PASS of S1. Fix round started (`runs/p30/brief-fixes.md`): findings 1 to 4 and 9 to 17. Left: 5 to 8 belong to 0037 (its kept buffers are cut before a merge), 18 is only suspected. No blocker, so no second review.
- 2026-12-26 00:31 step 5 done: findings 1 to 4 and 9 to 17 fixed on `p30` (1519400b, 74fa4cdd, d4335733, 79e8e457; report /tmp/libazahar-py-p30-fix-report.md). New rows red on the old core (5 failed), then C1 to C5, D1, V1 green on the new one (one own row corrected and run again, 7 passed), `calls_private` red, host checks 309681 with 0 failed. Not proven by a test: 10 (close switches the log off), 12 (thread-table faults); 17 only simulated. The app's own start calls `ConfigureNew3DSCPU`, which Azahar does not have: the log says "not implemented".
- 2026-12-26 00:31 decided BEFORE any new number: row S1 may also be judged on the PC (same tool, scene, order and rule, quiet by the Windows limits; old = p30 without 0037, new = with it), because the Mac is loaded all night. If the Mac gets its quiet run before the release core is built, the Mac's verdict counts; else the PC's. Work: branch `p30-states` (0037 without the kept buffers), brief `runs/p30/brief-states-pc.md`; the same job builds the fixed `p30` on the PC and runs its rows.
- 2026-12-26 02:13 Lighter states on the fixed tree done on `p30-states` (3365ef89, 35279b2a; report /tmp/libazahar-py-p30-states-report.md): kept buffers cut, own notice and licence line, 40 patches with fuzz 0. PC: dev builds of plain `p30` and of the lighter one; C1 to C5, D1, V1 20 passed; S2 2 passed, its planted fault 2 failed as it must; S4 1 passed. Mac: 26 passed.
- 2026-12-26 02:13 Row S1 on the PC is NOT judged: three tries "loaded" (other CPU 14.1, 14.3, 13.9 %, limit 10), numbers not read. Cause: two PowerShell searches left by an earlier session of this project (PID 22344 since 2026-12-24 22:18, PID 23048 since 23:03), each a full core. Not stopped: this session did not start them. Row S1 on the Mac still waits for load under 4.5.
- 2026-12-26 02:13 Deadline set before any quiet number exists: if row S1 has no quiet run on the Mac by 04:00, the release core is built without 0037 and 0037 waits for the next version (a night decision, logged in the handoff then). A trial merge of `p30-states` into `p31` has no conflict.
- 2026-12-26 04:02 Row S1 found no quiet Mac by 04:00 (load 41 then, other work): the deadline rule applies, 0037 stays out of lazpy.7. `p31` 3706744d takes its texts back; `p31` is merged into `main` (2384c84a). The finished work waits on `p30-states` (35279b2a, tested, legally clean) with the PC builds of both forms for a later speed row.
- 2026-12-26 09:34 v1.9.0 is public with the call log and the draw list. Lighter states follow in the next version: Guy, 2026-12-26, "Publish (Recommended)", asked with faster rewind left out. Open here: row O1 (what the call log costs), on a quiet Mac.

## Pointers
- Plan section: `docs/plans/roadmap-3.md` section 4
- Review: `docs/reviews/roadmap-3-review.md` (of the plan)

## Lessons and notes
- Guy, 2026-12-25: the call log shows everything by default; lighter states are built even for a small gain; the draw list may wait. The search for the draw behind a point (`who_drew`) is cut; he was told.
- From lane A, for the as-built review and step 3: the core writes the "reset" and "loaded" marks, not the host; `lazpy_frame` also comes with an unchanged number (the draw list empties only on a new one); changed outside its list: tests/host/test_abi11.c, test_memory.py, test_raw_state.py, test_reset_probe.py;
  `release_check` stays red until the 1.9.0 zips and `fetch.sh` are set (RELEASE_REV 7). A core tree is cloned with `runs/p30/clone-tree.sh`, a plain copy does not build.
- C1 to C4 need a test app built from this tree (`make testapp`): with an older `build/testapp.3dsx` they fail with "NoneType has no attribute group" or "main thread is not among the waiting ones". The fixture now skips on such an app (ade74dab).
- For O1 (row speed): `busy`, `badcall` and `hang` act only while home, bp, watch or sys is set, so use `--control busy=1 --control sys=1000000 --calls`.
