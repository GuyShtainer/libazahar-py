<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 13:14 (main loop; v1.15.0 is public, cores lazpy.9). Guy is here; he said go for all of it (12:57, 12:58).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on branch release-1.16.0 in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: release 1.16.0 (core lazpy.10): the Linux test fixes are committed (fa9d7b43); runs/p53/rel/again.sh runs in the background: PC Linux job, push, builds, staging | main folder, branch release-1.16.0 | main | 1.16.0 is public |
| laz-5600: the plan of 1.18.0 is revised after its review | runs/p55/phase-56-final.md | af261fd0e6ccae773 | the revision and briefs K.md, L.md are written |
| laz-5700: first measurement: is a replay equal to the instruction, brief runs/p57/briefs/M.md | runs/p57/v0 | ab3cfbd872b3548e8 | runs/p57/v0/result.md is written |

## Next steps, in order
1. laz-5500: the whole host job once in the PC's Ubuntu (runs/p53/rel/linux-pc), `push.sh p1`, `ci-start.sh`, `after-push.sh` in the background (it stages), test-linux and test-windows green on HEAD, installs.sh (Mac and PC), part 2 of the legal audit (runs/p53/audit.md, "Still to audit"), ci-gate.sh, final.sh.
   Guy's word is given for both the push and the publishing. HEAD stands still from staging to the push. Then tell the console-side session. Worktrees rel53 and 53-guide stay until it is public.
2. laz-5400: after 1.16.0 is public: join it into 54-int, version 1.17.0, notes from runs/p54/notes-new.md, notices by runs/p54/notices.sh, GitHub's builds with the rows of section 10 of docs/plans/phase-54.md.
3. laz-5600: the revision goes to docs/plans/phase-56.md, then the lanes from 54-int (briefs runs/p55/briefs/K.md, L.md).
4. laz-5700: one opus review of runs/p57/phase-57.md (brief runs/p57/briefs/R.md, after the planner of laz-5600 is done), the revision as docs/plans/phase-57.md, then the lanes; before laz-5600 if it needs no new core.
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; holds back only pip install. Steps: docs/plans/phase-43.md section 4, sent with the RealSteps skill.

## Pointers
- Release 1.16.0: plan docs/plans/phase-53.md, scripts runs/p53/rel/, core .claude/worktrees/rel53/build-core; the last release docs/status/lazpy/5-done/5200-release-1-15-0.md; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
