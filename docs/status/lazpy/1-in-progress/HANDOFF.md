<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 02:34 (main loop; v1.15.0 is public, tag on 4cb6d276, cores lazpy.9; branch release-1.16.0 checked out here, core lazpy.10, ABI 15)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: release 1.16.0, all local parts done; the push of branch release-1.16.0 was refused by the permission check | this folder | main | 1.16.0 is public |
| laz-5400: patch 0064 (a timed wait that is woken succeeds) with the review's findings in one build, then runs/p54/int/fix.sh rows and measure.py (WITH=strict,sd,draw) | worktree 54-int | main | measured drawing rows within 15 % |
| laz-5400: as-built review, brief runs/p54/briefs/R.md, report runs/p54/54-rev/report.md | worktree 54-int, read only | a6344726d988f7c08 | its report is in |

## Next steps, in order
1. laz-5500: `runs/p53/rel/push.sh p1`, then `ci-start.sh` (Windows and Linux builds of the pushed commit). They need the word file, and the permission
   check refused that the main loop writes it: Guy allows that call, or writes the file and pushes himself.
2. Then: ci-gate, stage, installs on the Mac and the PC, pcgate.py on the PC, the TODO(ci) lines of the notes, the second part of the legal audit
   (`runs/p53/audit.md` says what is left), release-all.sh. HEAD stands still from staging to the push.
3. After it is public: tell the console-side session; keep worktrees rel53 and 53-guide until then.
4. laz-5400: plan docs/plans/phase-54.md. On branch 54-int: freeze lazpy.11, NOTICES, one as-built review, the full suite once (`LAZ_P54_STATES=<repo>/runs/p54/states`).
   Not into release-1.16.0 before 1.16.0 is public. Open: L4 (live session against its replay) failed once in about 60 runs, cause not found.
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.
6. laz-1900: M1, how long a saved state takes on a quiet Mac; with the next speed run.

## Waiting on Guy (only what blocks a step above)
- Release 1.16.0: the push of its branch (step 1).
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; it holds back only pip install. The steps: `docs/plans/phase-43.md` section 4, to be sent with the RealSteps skill.

## Pointers
- Plan `docs/plans/phase-53.md`; briefs `runs/p53/briefs/`; reports `runs/p53/53-*/report.md`; the release core `.claude/worktrees/rel53/build-core`
- The last release: `docs/status/lazpy/5-done/5200-release-1-15-0.md`, scripts in runs/p51/rel; a fault in a release: `docs/plans/phase-27.md` section 8
- Shared with other projects: build-core/ here and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check (the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- To clear with ClearCache: runs/p51/core/tmp, the leftovers of runs/p53/53-k1, the worktrees of lanes that are taken in, worktrees rel51 and 51-core.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
