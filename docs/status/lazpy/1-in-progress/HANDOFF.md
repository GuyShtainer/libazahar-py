<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 13:29 (main loop; v1.15.0 is public, cores lazpy.9). Guy is here; he said go for all of it (12:57, 12:58).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on branch release-1.16.0 in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: release 1.16.0 (core lazpy.10): the Linux and Windows core builds of fa9d7b43 were refused by a wrong version check, fixed in ea42eab3; runs/p53/rel/again.sh runs the PC's Linux job, then pushes, builds and stages (output runs/p53/rel/again3.run, ids ci.ids) | main folder, branch release-1.16.0 | main | 1.16.0 is public |
| laz-5600 K: core patches 0067 to 0073, brief runs/p55/briefs/K.md | worktree 56-k | a455ff7dc4533d7fc | runs/p55/report-k.md is whole |
| laz-5600 L: words, compare tool, app keys, tests, guide, brief runs/p55/briefs/L.md | worktree 56-l | a72c884043a15e66a | runs/p55/report-l.md is whole |
| laz-5700: the plan is final (docs/plans/phase-57.md; lane briefs runs/p57/briefs/L1.md, K.md, L2.md); L1 starts once 56-l is joined | docs/plans/phase-57.md | main | the L1 lane is started |

## Next steps, in order
1. laz-5500, after again.sh (background job of main; log runs/p53/rel/after-push.run; it makes the pins commit): fill nothing by hand, `push.sh p2`, test-linux and test-windows green on HEAD, installs.sh (Mac and PC), part 2 of the legal audit (runs/p53/audit.md, "Still to audit"), ci-gate.sh, final.sh.
   Guy's word is given for both the push and the publishing. HEAD stands still from staging to the push. Then tell the console-side session. Worktrees rel53 and 53-guide stay until it is public.
2. laz-5400: after 1.16.0 is public: join it into 54-int, version 1.17.0, notes from runs/p54/notes-new.md, notices by runs/p54/notices.sh, GitHub's builds with the rows of section 10 of docs/plans/phase-54.md.
3. laz-5600: plan docs/plans/phase-56.md; after both lanes: join into 54-int, one opus as-built review, freeze lazpy.12, the full suite once.
4. laz-5700: the revision goes to docs/plans/phase-57.md; part 1 (no new core) is one library lane after lane 56-l is joined, the core part after lazpy.12 is frozen.
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; holds back only pip install. Steps: docs/plans/phase-43.md section 4, sent with the RealSteps skill.

## Pointers
- Release 1.16.0: plan docs/plans/phase-53.md, scripts runs/p53/rel/, core .claude/worktrees/rel53/build-core; the last release docs/status/lazpy/5-done/5200-release-1-15-0.md; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
