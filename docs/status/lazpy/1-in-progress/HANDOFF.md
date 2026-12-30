<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 13:29 (main loop; v1.15.0 is public, cores lazpy.9). Guy is here; he said go for all of it (12:57, 12:58).
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on branch release-1.16.0 in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: release 1.16.0 (core lazpy.10): ea42eab3 is pushed, both cores passed; the macOS host build waits for a GitHub Mac runner; runs/p53/rel/mac-wait2.sh waits (retries only after 45 minutes and once GitHub says Actions is well: each dropped try mails Guy), then stages (output mac-wait.run) | main folder, branch release-1.16.0 | main | 1.16.0 is public |
| laz-5600: lazpy.12 is frozen (Mac core runs/p55/cores/lazpy12.dylib); trial branch core-lazpy12-rc is pushed, its Windows and Linux builds run (runs/p55/rc/ids, downloads into runs/p55/rc/dl), then T6 to T8 and the full suite on both on the PC | worktree 56-l at f8bc088f | main | both systems are green on lazpy.12 |
| laz-5700 L1: measure on the large scene, then past.changed (no new core), brief runs/p57/briefs/L1.md | worktree 57-l1 (from 56-l) | a703caf401bf8f6da | runs/p57/report-l1.md is whole |

## Next steps, in order
1. laz-5500, after again.sh (background job of main; log runs/p53/rel/after-push.run; it makes the pins commit): fill nothing by hand, `push.sh p2`, test-linux and test-windows green on HEAD, installs.sh (Mac and PC), part 2 of the legal audit (runs/p53/audit.md, "Still to audit"), ci-gate.sh, final.sh.
   Guy's word is given for both the push and the publishing. HEAD stands still from staging to the push. Then tell the console-side session. Worktrees rel53 and 53-guide stay until it is public.
2. laz-5400: after 1.16.0 is public: join it into 54-int, version 1.17.0, notes from runs/p54/notes-new.md, notices by runs/p54/notices.sh, GitHub's builds with the rows of section 10 of docs/plans/phase-54.md.
3. laz-5600: plan docs/plans/phase-56.md; branch 56-l is the joined tree (kept out of 54-int until 1.17.0 is out). Open: Windows and Linux; at the release the golden log is recorded from the merged tree's test app (LAZ_P11_GOLDEN_RECORD=1), then release-legal-audit.
4. laz-5700: plan docs/plans/phase-57.md; after L1: its V3 script on the PC, then K (patch 0074, lazpy.13) once lazpy.12 is frozen and R1 to R3 pass, then L2.
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; holds back only pip install. Steps: docs/plans/phase-43.md section 4, sent with the RealSteps skill.

## Pointers
- Release 1.16.0: plan docs/plans/phase-53.md, scripts runs/p53/rel/, core .claude/worktrees/rel53/build-core; the last release docs/status/lazpy/5-done/5200-release-1-15-0.md; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
