<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 20:20 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1900: lane D, doc fixes and the two .cxi/.cia checks (sonnet); its edits are read and right, its fast tests still run | .claude/worktrees/p19-d | ace3ed33b76d08e0b | it commits; report /tmp/libazahar-py-p19-d-report.md |
| laz-1900: the measurements on the PC (sonnet), brief docs/briefs/p19-rpc.md | the PC's D:/lazpy/p8/p19, results in runs/p19/pc | a97fae8d47c0e7d6f | its report /tmp/libazahar-py-p19-rpc-report.md |
| laz-2000: step S0, the shared base (sonnet), brief in docs/briefs/p20-lanes.md | .claude/worktrees/p20 on branch p20 | af07b66cfe41a3e31 | its report /tmp/libazahar-py-p20-s0-report.md |
| laz-2200: the plan of phase 22 (opus), brief docs/briefs/p22-plan.md | main checkout, no commit | a1f4714e64ae69a09 | docs/plans/phase-22.md, /tmp/libazahar-py-p22-plan-report.md |
| laz-2300: the plan of phase 23 (opus), brief docs/briefs/p23-plan.md | main checkout, no commit | a1dc3d462d1e80d13 | docs/plans/phase-23.md, /tmp/libazahar-py-p23-plan-report.md |

laz-500 stays open for asks from other projects. No job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. For each lane that reports: commit main first, read its diff and report, move the report to docs/reviews/, merge with --no-ff and -m, remove its worktree and its row in docs/storage/in-use.tsv, write the item's Evidence and the hours row.
2. S0 back: read its diff, then make the worktrees .claude/worktrees/p20-<lane> from p20 (link vendor and dl, add in-use rows) and dispatch L1, L2, L3, L4 and L6 at once (docs/briefs/p20-lanes.md). L5 starts when lane D
   is merged into p20. Then LV, the gates of docs/plans/phase-20.md, its docs step, one as-built review (opus).
3. A plan back (22, 23): search it for private words, commit, one fresh opus review, then the planner's one revision. The lanes that a plan says can start beside phase 20 start after its revision.
4. PC run back: dispatch the private side test (sonnet, brief runs/p19/side/brief.md, not in git), alone on the PC. After it, delete the PC tree D:/lazpy/p8/p19, which holds a game and save copy.
5. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (docs/plans/phase-19.md, section 4): M3, then M1. No lane builds or boots on the Mac meanwhile.
6. Results of 19 go to docs/research/phase-19-measurements.md; then confirm or change section 1 of the roadmap by section 7 of the plan. The PC's state times are enough to start the plan of phase 21 in a free opus slot.
7. At phase 19's clean-up, clear about 250 MB of spent runs with ClearCache: runs/p19/scene/ try1 to try3, seed-wrong-save, repeat. Keep seed, core and try4.

Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page online is from 2026-12-24 19:43 (version 1798134194-f0fb), before the nine phase items. Each publish needs his own yes; asked, no answer yet. It blocks nothing.
- The PC has to stay on for step 4 and what runs there now.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 2000, 2200, 2300 and 2500 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Phase 19: docs/plans/phase-19.md, reports docs/reviews/p19-*.md. Working notes in runs/p19 (not in git; nothing private in it goes into a tracked file).
- Phase 20: docs/plans/phase-20.md, docs/briefs/p20-lanes.md. Legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
