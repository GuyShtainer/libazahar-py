<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 21:00 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2200: review of the phase 22 plan (opus) | brief docs/briefs/p22-review.md | a1b2d3dad71871b7f | docs/reviews/p22-review.md is written |
| laz-2300: plan of phase 23, resumed (opus) | brief docs/briefs/p23-plan.md | a1dc3d462d1e80d13 | docs/plans/phase-23.md is written |
| laz-1903: fast pictures on Windows (sonnet) | .claude/worktrees/p19-1903, the PC | ab2897500ff6f8c06 | /tmp/libazahar-py-p19-1903-report.md is complete |
| laz-2000 lane L1: splitter (sonnet) | .claude/worktrees/p20-l1 | a8511551c0b1410c4 | /tmp/libazahar-py-p20-l1-report.md is complete |
| laz-2000 lane L2: recording (sonnet) | .claude/worktrees/p20-l2 | aba4b6a408fbf0227 | /tmp/libazahar-py-p20-l2-report.md is complete |
| laz-2000 lane L3: freeze and keys (sonnet) | .claude/worktrees/p20-l3 | ae44ee926bb84401f | /tmp/libazahar-py-p20-l3-report.md is complete |
| laz-2000 lane L4: profile, thumbnail (sonnet) | .claude/worktrees/p20-l4 | af6267cbfd067b56f | /tmp/libazahar-py-p20-l4-report.md is complete |
| laz-2000 lane L5: live hang (laz-1902), doctor (sonnet) | .claude/worktrees/p20-l5 | ac8950c9d7e48331b | /tmp/libazahar-py-p20-l5-report.md is complete |
| laz-2000 lane L6: callbacks (sonnet) | .claude/worktrees/p20-l6 | a8f962b7856ade734 | /tmp/libazahar-py-p20-l6-report.md is complete |

Guy, 20:57: "keep working, we have much to do". The usage limit cut an agent at 20:21; if one is cut again, resume it with SendMessage, and the main session goes on by itself.
The wake-up of Dec 28 is cancelled on Guy's word. laz-500 stays open for asks from other projects. No job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. As each row above ends: read report and diff, merge (laz-1903 into main; L1 to L6 into p20, then the main session's wiring, plan section 4), move the report to docs/reviews/ after a search for private words, Evidence, hours, commit.
   laz-1903's result sets `DEFAULT_EVERY` on p20 (lane L2's constant).
2. After phase 22's review: its planner's one revision (a1f4714e64ae69a09). After phase 23's plan: one fresh opus review, then its revision. Next opus work: the plan of phase 21 (it settles laz-1904 first).
3. After the lanes: LV (live rows, sonnet), the gates of docs/plans/phase-20.md, its docs step, one as-built review (opus).
4. Private side test (sonnet, brief runs/p19/side/brief.md, not in git), alone on the PC. After it, delete the PC tree D:/lazpy/p8/p19, which holds a game and save copy.
5. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (docs/plans/phase-19.md, section 4): M3, then M1. No lane builds or boots on the Mac meanwhile.
6. Add the Mac's figures to docs/research/phase-19-measurements.md; then confirm or change section 1 of the roadmap by section 7 of the plan. The PC's state times are enough to start the plan of phase 21 in a free opus slot; it settles laz-1904 (slow file states, raw or file) first.
7. After phase 22's revision, its lanes S0 and G1 may start beside phase 20 (new files only, no boot); D and B after S0.
8. At phase 19's clean-up, clear about 250 MB of spent runs with ClearCache: runs/p19/scene/ try1 to try3, seed-wrong-save, repeat. Keep seed, core and try4.
When merging a lane: commit main first, read diff and report, merge with --no-ff and -m, remove its worktree and its in-use row.

Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page online is from 2026-12-24 19:43 (version 1798134194-f0fb), before the nine phase items. Each publish needs his own yes; asked, no answer yet. It blocks nothing.
- The PC has to stay on: laz-1903 and lanes L2 and L5 use it now, then step 4.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 1902, 1903, 2000, 2200, 2300 and 2500 in this folder; not started: 1904 (slow file states). Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Phase 19: docs/plans/phase-19.md, reports docs/reviews/p19-*.md. Working notes in runs/p19 (not in git; nothing private in it goes into a tracked file).
- Phase 20: docs/plans/phase-20.md, docs/briefs/p20-lanes.md. Phase 22: docs/plans/phase-22.md. Legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
