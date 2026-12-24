<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 20:26 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1900: picture cost, then state times on the PC, one script (sonnet waits for it) | the PC's D:/lazpy/p8/p19, results in runs/p19/pc/m3 and m1, output runs/p19/pc/chain.out | a97fae8d47c0e7d6f | its report /tmp/libazahar-py-p19-rpc-report.md is complete |
| laz-2000: step S0, committed as WIP 6e00766c, its fast test run is open (sonnet) | .claude/worktrees/p20 on branch p20, log runs/p20/s0/fast.log | af07b66cfe41a3e31 | its report /tmp/libazahar-py-p20-s0-report.md is complete |

The weekly usage limit cut an agent on 2026-12-24 20:21; the notice names Dec 28, 14:00 (Asia/Jerusalem) as the reset. Start no new agent before that, unless Guy says so.
Cut then, to be resumed with SendMessage and not started again: laz-2300's planner (opus, a1dc3d462d1e80d13, brief docs/briefs/p23-plan.md); it had written no file.
laz-500 stays open for asks from other projects. No job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. When the two rows above end: read each report, move it to docs/reviews/ (the PC one only after a search for private words), write Evidence and hours, commit. If an agent was cut, its report says how to repeat the open command.
2. After the reset: resume the phase 23 planner; start one fresh opus review of docs/plans/phase-22.md (a brief like docs/briefs/p19-review.md, open points in section 6 of the plan), then its planner's one revision (a1f4714e64ae69a09).
3. Phase 20: read S0's diff, merge main into p20 (it brings lane D's live.py), make the worktrees .claude/worktrees/p20-<lane> from p20 (link vendor and dl, add in-use rows) and dispatch L1 to L6 at once (docs/briefs/p20-lanes.md).
   L5 owns live.py: give it laz-1902 too. Then LV, the gates of docs/plans/phase-20.md, its docs step, one as-built review (opus).
4. Private side test (sonnet, brief runs/p19/side/brief.md, not in git), alone on the PC. After it, delete the PC tree D:/lazpy/p8/p19, which holds a game and save copy.
5. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (docs/plans/phase-19.md, section 4): M3, then M1. No lane builds or boots on the Mac meanwhile.
6. Results of 19 go to docs/research/phase-19-measurements.md; then confirm or change section 1 of the roadmap by section 7 of the plan. The PC's state times are enough to start the plan of phase 21 in a free opus slot.
7. After phase 22's revision, its lanes S0 and G1 may start beside phase 20 (new files only, no boot); D and B after S0.
8. At phase 19's clean-up, clear about 250 MB of spent runs with ClearCache: runs/p19/scene/ try1 to try3, seed-wrong-save, repeat. Keep seed, core and try4.
When merging a lane: commit main first, read diff and report, merge with --no-ff and -m, remove its worktree and its in-use row.

Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page online is from 2026-12-24 19:43 (version 1798134194-f0fb), before the nine phase items. Each publish needs his own yes; asked, no answer yet. It blocks nothing.
- The PC has to stay on for what runs there now and for step 4.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 2000, 2200, 2300 and 2500 in this folder; the hang is 4-not-started/1902. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Phase 19: docs/plans/phase-19.md, reports docs/reviews/p19-*.md. Working notes in runs/p19 (not in git; nothing private in it goes into a tracked file).
- Phase 20: docs/plans/phase-20.md, docs/briefs/p20-lanes.md. Phase 22: docs/plans/phase-22.md. Legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
