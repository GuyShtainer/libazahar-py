<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 19:19 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1800: the plan for every remaining gap, in phases (opus) | main checkout, two new files, no commit | a4c56758e37fe6691 | docs/plans/roadmap-2.md and docs/research/feature-gap-2.md are written |

laz-500 stays open for asks from other projects. No job runs on GitHub or the PC.

## Next steps, in order
1. When the plan is back: read it, commit both files, start one fresh opus review of it (read-only; report to docs/reviews/roadmap-2-review.md).
2. Send the findings to the planner for one revision. That revision is the green light.
3. Make one item file per phase (1900, 2000, ...) from docs/status/templates/item.md: the first in 2-next/, the others in 4-not-started/. Close laz-1800.
4. First phase: its own plan, one opus review, a revision, then the build. Then the next phase the same way.
Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- Nothing.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- The item with Guy's words: docs/status/lazpy/1-in-progress/1800-roadmap-remaining-gaps.md. The brief: docs/briefs/p18-roadmap.md.
- Working notes: runs/p18 (not in git; its private.md never goes into a tracked file).
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
