<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 13:29 (main loop; v1.15.0 is public, cores lazpy.9). Guy is here; he said go for all of it (12:57, 12:58).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on branch release-1.16.0 in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: release 1.16.0 (core lazpy.10): ea42eab3 is pushed, both cores passed; the macOS host build waits for a GitHub Mac runner; the waiter runs/p53/rel/mac-wait3.sh is STOPPED since 16:42 (Guy left; it would stage on the Mac): start it again when the Mac is free, but first look at run 52743134704: try 5 was dropped too (no Mac at GitHub). When Guy is back: one last try, or the macOS host built on this Mac (his rule: his own machines first), then after-push.sh (tried again at 16:39, one more try 45 minutes after a drop: each dropped try mails Guy), then stages (output mac-wait.run) | main folder, branch release-1.16.0 | main | 1.16.0 is public |
| laz-5600 on Windows (PC only): is the boot crash with several copies (vk_stream_buffer.cpp:262, GPU buffer) new in lazpy.12, and an honest fix of test_ten_resets_do_not_leak (patch file in runs/p57/x64) | PC, D:/lazpy/p8 | a169e9bb2447f9246 | the two answers are appended to runs/p57/report-x64.md |
| laz-5700 lane K, STOPPED 16:42 (Guy left: no work on the Mac): core patch 0074; at b1dad84a plus an uncommitted edit of tests/python/test_p57_core_live.py; it was at B7/R10 (off means off). Go on by a message to the same agent; brief runs/p57/briefs/K.md | branch 57-k | ac11e3b27ed2fdc6d | Guy says the Mac is free |
| laz-5700 lane L2, STOPPED 16:42 (same reason), only just begun: an uncommitted edit of python/libazahar/_worker.py; core runs/p57/57-l2/lazpy13-frozen-interface.dylib; brief runs/p57/briefs/L2.md | branch 57-l2 | af8616c0e66dcd7f5 | Guy says the Mac is free |
| laz-5800, laz-500: the one opus review, text only, of the plans for fast drawing times (runs/p58/phase-58.md) and GPU load (phase-58-load.md), brief runs/p58/briefs/R.md | runs/p58 | a6acfc6cea473fb7d | runs/p58/review.md is whole; then an opus revision, then build what needs no Mac on the PC. laz-5900: the list is runs/p58/after-1.18.md, Guy chooses by card |
| laz-500: a user project's ask, answered outside this repo | PC | a9c473857534d540f | it is answered |

## Next steps, in order
1. laz-5500, after again.sh (background job of main; log runs/p53/rel/after-push.run; it makes the pins commit): fill nothing by hand, `push.sh p2`, test-linux and test-windows green on HEAD, installs.sh (Mac and PC), part 2 of the legal audit (runs/p53/audit.md, "Still to audit"), ci-gate.sh, final.sh.
   Guy's word is given for both the push and the publishing. HEAD stands still from staging to the push. Then tell the console-side session. Worktrees rel53 and 53-guide stay until it is public.
2. laz-5400: after 1.16.0 is public: join it into 54-int, version 1.17.0, notes from runs/p54/notes-new.md, notices by runs/p54/notices.sh, GitHub's builds with the rows of section 10 of docs/plans/phase-54.md.
3. laz-5600: plan docs/plans/phase-56.md. 1.18.0 = branch 57-l1 (56-l plus backwards debugging part 1), kept out of 54-int until 1.17.0 is out. At the release: AGENTS.md and examples/README.md name past.changed and past.py, the golden log is recorded from the merged tree's test app (LAZ_P11_GOLDEN_RECORD=1), release-legal-audit.
4. laz-5700: plan docs/plans/phase-57.md; part 1 has its opus GO (b2317ff8; test fixes 4fef5897) and ships in 1.18.0; the full suite ran on Windows and Linux (runs/p57/report-x64.md), only the two Windows questions above are open. K (patch 0074, lazpy.13) and L2 run now; then K and L2 are joined, the x64 parts of both run on the PC, one opus as-built review, lazpy.13 is frozen. L2 = (step and run back, GDB).
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; holds back only pip install. Steps: docs/plans/phase-43.md section 4, sent with the RealSteps skill.

## Pointers
- Release 1.16.0: plan docs/plans/phase-53.md, scripts runs/p53/rel/, core .claude/worktrees/rel53/build-core; the last release docs/status/lazpy/5-done/5200-release-1-15-0.md; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
