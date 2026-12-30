<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 07:10 (main loop; v1.15.0 is public, cores lazpy.9). Guy at 07:02: "You cant continue, im going so learn handoff and progress". Start nothing until he says go.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on branch release-1.16.0 in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5500: release 1.16.0 (core lazpy.10), all local parts done; its branch is not pushed | main folder, branch release-1.16.0 at 3e3e0eda | main | 1.16.0 is public |
| laz-5400: 1.17.0 (core lazpy.11, sha 03b16265990a7da6), done on the Mac, but the drawing times must come out (Guy, 2026-12-30) | worktree 54-int | main | they are out and checked, and 1.16.0 is public |
| laz-5600: the plan of phase 56, brief runs/p55/briefs/P.md | writes runs/p55/phase-55.md | a82eeb3f4b33e7adc | the plan is written; if the file is absent, dispatch the brief again |
| laz-5600: clearing worktrees of lanes that are taken in, brief runs/p55/briefs/C.md | main folder | a0603374d496dc25e | its list is done; then the obsolete rows it names leave docs/storage/in-use.tsv |

## Next steps, in order
1. laz-5500: the push of branch release-1.16.0: `runs/p53/rel/push.sh p1`, then `runs/p53/rel/ci-start.sh` (Windows and Linux builds). The permission check refused this call twice: only after Guy allows it, no other way round.
2. laz-5500, after the builds: ci-gate, stage, the pins (pins.py; `>= 9` becomes 10 in tests/python/test_p53_host_pin.py:54), pre.sh, installs on the Mac and the PC, pcgate.py on the PC,
   the three TODO(ci) lines of the notes, part 2 of the legal audit (runs/p53/audit.md), release-all.sh. To pick into it: the mended tools/measure_compare.py (eee2a017).
   HEAD stands still from staging to the push. Then tell the console-side session. Worktrees rel53 and 53-guide stay until it is public.
3. laz-5400: take the drawing times out, brief runs/p55/briefs/D.md (a new core build; needs no push). Before the lanes of laz-5600 start.
4. laz-5600: one opus review with runs/p55/briefs/R.md, the revision as docs/plans/phase-56.md, then the lanes from 54-int. Needs no push.
5. laz-5400, after 1.16.0 is public: join it into 54-int, version 1.17.0, notes from runs/p54/notes-new.md, notices by runs/p54/notices.sh, GitHub's Windows and Linux builds with the rows of section 10 of docs/plans/phase-54.md.
6. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.

## Waiting on Guy (only what blocks a step above)
- Release 1.16.0: allow the push of its branch (step 1).
- His go, in this chat, to start steps 3 and 4.
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; holds back only pip install. Steps: docs/plans/phase-43.md section 4, sent with the RealSteps skill.

## Pointers
- Release 1.16.0: plan docs/plans/phase-53.md, scripts runs/p53/rel/, core .claude/worktrees/rel53/build-core; the last release docs/status/lazpy/5-done/5200-release-1-15-0.md; a fault in a release: docs/plans/phase-27.md section 8
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check)
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
