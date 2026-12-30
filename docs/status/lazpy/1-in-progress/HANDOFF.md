<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 18:40 (main loop; v1.15.0 is public, cores lazpy.9). Guy is here; the Mac is free for all work again since 18:39 (his card), the PC too.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on branch release-1.16.0 in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: release 1.16.0 (core lazpy.10): ea42eab3 is pushed, both cores passed; since 18:39 one last try of the macOS host build at GitHub (run 52743134704, runs/p53/rel/mac-wait4.sh, log mac-wait.run), then after-push.sh by itself. Dropped again (mac-wait.run says STOP): `bash runs/p53/rel/after-push-local.sh > runs/p53/rel/after-push.run`, with the zip already built on this Mac (runs/p53/host-mac-local/zip, from worktree host-mac) | GitHub, then Mac | main | after-push.run ends with "all done" |
| laz-5700 lane K, STOPPED 16:42 (Guy left: no work on the Mac): core patch 0074; at b1dad84a plus an uncommitted edit of tests/python/test_p57_core_live.py; it was at B7/R10 (off means off). Go on by a message to the same agent; brief runs/p57/briefs/K.md | branch 57-k | ac11e3b27ed2fdc6d | the Mac is free since 18:39 (Guy); goes on as soon as one of the three sonnet slots is free, K first |
| laz-5700 lane L2, STOPPED 16:42 (same reason), only just begun: an uncommitted edit of python/libazahar/_worker.py; core runs/p57/57-l2/lazpy13-frozen-interface.dylib; brief runs/p57/briefs/L2.md | branch 57-l2 | af8616c0e66dcd7f5 | the Mac is free since 18:39 (Guy); goes on as soon as one of the three sonnet slots is free, K first |
| laz-5800: the first trial of the faster drawing count, branch 58-v, brief runs/p58/briefs/V.md, plan runs/p58/phase-58.md | PC, D:/lazpy/p8/p58-v | a4cba39065f4a24e3 | runs/p58/report-v.md says go or no; a cap of 128 or 100 triangles is mine to judge, below that Guy is asked |
| laz-6000 lane A: both screens into the caller's buffer and a loop at real speed, branch 60-a from 57-l1 (0614ea5e), brief runs/p60/briefs/A.md with the review's changes at its end | PC, D:/lazpy/p8/p60-a | abb89213e2cbed8d2 | runs/p60/report-a.md is whole; then a look at the change by main; it joins after 1.18.0, with 58-g |
| laz-6000 trial T: time per function with exact ticks per block, can it be cheap and exact? From b1dad84a, brief runs/p60/briefs/T.md | PC | a8557fcb7c50c7b92 | its report says yes, no or not answered; no = the feature leaves this release. Core lanes for keyboard and SD start after it shows that a core builds on the PC (plan runs/p60/phase-60.md) |

## Next steps, in order
1. laz-5500, after again.sh (background job of main; log runs/p53/rel/after-push.run; it makes the pins commit): fill nothing by hand, `push.sh p2`, test-linux and test-windows green on HEAD, installs.sh (Mac and PC), part 2 of the legal audit (runs/p53/audit.md, "Still to audit"), ci-gate.sh, final.sh.
   Guy's word is given for both the push and the publishing. HEAD stands still from staging to the push. Then tell the console-side session. Worktrees rel53 and 53-guide stay until it is public.
2. laz-5400: after 1.16.0 is public: join it into 54-int, version 1.17.0, notes from runs/p54/notes-new.md, notices by runs/p54/notices.sh, GitHub's builds with the rows of section 10 of docs/plans/phase-54.md.
3. laz-5600: plan docs/plans/phase-56.md. 1.18.0 = branch 57-l1 (56-l plus backwards debugging part 1), kept out of 54-int until 1.17.0 is out. At the release: AGENTS.md and examples/README.md name past.changed and past.py, the golden log is recorded from the merged tree's test app (LAZ_P11_GOLDEN_RECORD=1), release-legal-audit.
4. laz-5700: plan docs/plans/phase-57.md; part 1 has its opus GO (b2317ff8; test fixes 0614ea5e) and ships in 1.18.0; the full suite ran on Windows and Linux (runs/p57/report-x64.md), the Windows boot crash is not reproduced (see laz-5600). K (patch 0074, lazpy.13) and L2 are stopped and go on on the Mac, K first (rows above); then K and L2 are joined, the x64 parts of both run on the PC, one opus as-built review, lazpy.13 is frozen. L2 = (step and run back, GDB).
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.
6. laz-6000: four features Guy chose (rows above); part 1 can be built on the PC.
7. laz-500: branch 58-g (09e7916b, texture changes per frame in `speed`) is done, read by main and green on Windows and Linux; it joins with 60-a after 1.18.0. Its guide text names 1.18.0 as the older version. Mac: fast suite not run yet.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; holds back only pip install; Guy: "After 1.16.0 is out", the legal audit first. Steps: docs/plans/phase-43.md section 4, sent with the RealSteps skill.

## Pointers
- Release 1.16.0: plan docs/plans/phase-53.md, scripts runs/p53/rel/, core .claude/worktrees/rel53/build-core; the last release docs/status/lazpy/5-done/5200-release-1-15-0.md; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
