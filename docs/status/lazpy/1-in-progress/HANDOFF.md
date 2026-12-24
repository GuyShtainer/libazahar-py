<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 21:09 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2200: the one revision of the phase 22 plan (opus) | docs/plans/phase-22.md rev 2, docs/briefs/p22-lanes.md | a1f4714e64ae69a09 | both files are written |
| laz-2300: review of the phase 23 plan (opus) | brief docs/briefs/p23-review.md | a00ae40764965ab17 | docs/reviews/p23-review.md is written |
| laz-1903: fast pictures on Windows (sonnet) | .claude/worktrees/p19-1903, the PC | ab2897500ff6f8c06 | /tmp/libazahar-py-p19-1903-report.md is complete |
| laz-2000 lane L1: splitter (sonnet) | .claude/worktrees/p20-l1 | a8511551c0b1410c4 | /tmp/libazahar-py-p20-l1-report.md is complete |
| laz-2000 lane L2: recording (sonnet) | .claude/worktrees/p20-l2 | aba4b6a408fbf0227 | /tmp/libazahar-py-p20-l2-report.md is complete |
| laz-2000 lane L4: profile, thumbnail (sonnet) | .claude/worktrees/p20-l4 | af6267cbfd067b56f | /tmp/libazahar-py-p20-l4-report.md is complete |
| laz-2000 lane L5: live hang (laz-1902), doctor (sonnet) | .claude/worktrees/p20-l5 | ac8950c9d7e48331b | /tmp/libazahar-py-p20-l5-report.md is complete |

Lanes L3 and L6 are merged into `p20` (8fb6a357). A report file in /tmp can exist before its lane is done: wait for the notification.
Guy, 20:57: "keep working, we have much to do". If the usage limit cuts an agent, resume it with SendMessage and go on in the main session. No wake-up is scheduled; no job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. As each lane ends: read report and diff, merge (laz-1903 into main; L1, L2, L4, L5 into p20), then the main session's wiring (docs/plans/phase-20.md section 4: `Hook` and `Recording` in `__all__`, `RunResult` text, USING, STATUS).
   Check L1 against the five points L3 and L6 rely on (docs/reviews/p20-l3-report.md and p20-l6-report.md, "What the splitter must do"). laz-1903's result sets `DEFAULT_EVERY` on p20 (lane L2's constant).
2. laz-1904, when no `D:/lazpy/p8/pc.lock` is held: run `runs/p19/1904/copy.ps1` on the PC as an encoded PowerShell command (it refuses while the lock is held, about 1 minute, cleans up). Write the result into the item.
3. When phase 22's revision is in: read it, then start its lanes S0, then D, B and G1 from `p20` (docs/briefs/p22-lanes.md). The PC has GDB. The wiring and G2 wait for phase 20's merge into main.
4. When phase 23's review is in: its planner's one revision (a1dc3d462d1e80d13), with lane briefs; then lanes A, B and D may start beside phase 20. Its two wirings and phase 22's run one after the other. Fix the ABI lines in roadmap-2.md and items 2300, 2500 (plan, section 6).
5. Next opus work: the plan of phase 21 (rewind). It settles laz-1904 and the state kind first (docs/research/phase-19-measurements.md, M1).
6. After the phase 20 lanes: LV (live rows, sonnet), the gates of docs/plans/phase-20.md, its docs step, one as-built review (opus).
7. Private side test (sonnet, brief runs/p19/side/brief.md, not in git), alone on the PC. After it, delete the PC tree D:/lazpy/p8/p19, which holds a game and save copy (laz-1903 and laz-1904 read it before).
8. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (docs/plans/phase-19.md, section 4): M3, then M1. No lane builds or boots on the Mac meanwhile. Add the figures to docs/research/phase-19-measurements.md, then confirm section 1 of the roadmap by section 7 of that plan.
9. At phase 19's clean-up, clear about 250 MB of spent runs with ClearCache: runs/p19/scene/ try1 to try3, seed-wrong-save, repeat. Keep seed, core and try4.
When merging a lane: commit main first, merge with --no-ff and -m, search the report for private words, move it to docs/reviews/, remove the worktree, its branch and its in-use row, then Evidence, hours, commit.

Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page online is from 2026-12-24 19:43 (version 1798134194-f0fb), before the nine phase items. Each publish needs his own yes; asked, no answer yet. It blocks nothing.
- The PC has to stay on: laz-1903 and lanes L2 and L5 use it now, then steps 2 and 7.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 1902, 1903, 1904, 2000, 2200, 2300 and 2500 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Phase 19: docs/plans/phase-19.md, reports docs/reviews/p19-*.md. Working notes in runs/p19 (not in git; nothing private in it goes into a tracked file).
- Phase 20: docs/plans/phase-20.md, docs/briefs/p20-lanes.md. Phase 22: docs/plans/phase-22.md, docs/reviews/p22-review.md. Phase 23: docs/plans/phase-23.md; legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
