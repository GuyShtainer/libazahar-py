<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 19:39 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1800: the one revision of the roadmap (opus) | main checkout: docs/plans/roadmap-2.md, docs/research/feature-gap-2.md, no commit | a4c56758e37fe6691 | both files are revised (Rev 1) and its report is back |

laz-500 stays open for asks from other projects. No job runs on GitHub, the Mac or the PC.

## Next steps, in order
1. When the revision is back: check it against docs/reviews/roadmap-2-review.md (all 18 findings accepted at 19:39), search both files for private words,
   run the checks, commit. If the agent is gone, a fresh opus agent does the same revision. The revision is the green light.
2. One item file per phase from docs/status/templates/item.md: 1900 in 2-next/, 2000 to 2700 in 4-not-started/ (`hours: phase-19` and so on). Close laz-1800.
   Show Guy the phase list and the choices he may flip (roadmap section 5). Don't wait for an answer.
3. Phase 19 (measure first, and a private side test, details kept outside the repo): its own short plan, one opus review, revision, then the runs. It decides the later order.
   The PC must be on; private notes in runs/p18/private.md. Then phase 20 the same way, and so on.
Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- Nothing blocks. The progress page is not republished since 2026-12-24 19:13: the publish call was refused at 19:31, it needs Guy's approval.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- The item with Guy's words: docs/status/lazpy/1-in-progress/1800-roadmap-remaining-gaps.md. The plan: docs/plans/roadmap-2.md. The open gaps: docs/research/feature-gap-2.md.
- The review's brief: docs/briefs/p18-review.md. Working notes: runs/p18 (not in git; its private.md never goes into a tracked file).
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
