<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 21:32 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2000 fix lane F1: recorder (sonnet) | .claude/worktrees/p20-f1, brief docs/briefs/p20-fixes.md | a4c41a034e676971d | /tmp/libazahar-py-p20-f1-report.md is complete |
| laz-2000 fix lane F2: splitter (sonnet) | .claude/worktrees/p20-f2, same brief | abe45e03e6f306a60 | /tmp/libazahar-py-p20-f2-report.md is complete |
| laz-2100: the plan of phase 21, rewind (opus) | docs/plans/phase-21.md, brief docs/briefs/p21-plan.md | a46b48468e87360c4 | /tmp/libazahar-py-p21-plan-report.md is complete |
| laz-2300 lane C, second half: `prepare` (sonnet) | .claude/worktrees/p23-c | a9017acf3b4da2aaf | /tmp/libazahar-py-p23-c2-report.md is complete |
| laz-2500: the plan of phase 25, core rebuild (opus) | docs/plans/phase-25.md, brief docs/briefs/p25-plan.md | a84289e89a1d54834 | /tmp/libazahar-py-p25-plan-report.md is complete |

Branch tips: `p20` 62bd80b9 (all lanes, live rows, docs), `p22` cc9cdb99 (p20 at e869fd4a, S0, D, G1, B; not wired), `p23` 7860e349 (p20 with LV, A, B, C's first half, D). A report in /tmp can exist before its lane is done: wait for the notification.
Guy, 20:57: "keep working, we have much to do". If the usage limit cuts an agent, resume it with SendMessage and go on in the main session. No wake-up is scheduled; no job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. Phase 20: read and merge F1 and F2 into `p20`; the main session's rest of the review (item 2000, Evidence 21:3x); `make` in the p20 worktree, which has no `build/`; then the gates of docs/plans/phase-20.md, section 6: whole suite once on the Mac, the PC gate by the main session (run test_p20_live.py whole, V2's tests depend on their order; V3 stays out on the PC). Then merge `p20` into main; items 2000 and 1902 close.
2. Phase 22: the main session's wiring in `p22` (docs/briefs/p22-lanes.md, step 4.1, and item 2200's last Evidence line); then lane G2 (live rows). GDB on the PC: `C:/devkitPro/devkitARM/bin/arm-none-eabi-gdb.exe`, not the path in the brief.
3. Phase 23: merge lane C's second half; wiring W after phase 20 is in main, not beside phase 22's; then lane L (live rows), outside the Mac's quiet window. After D, rebuild any `--p16-apps` folder.
4. Phases 21 and 25: when a plan is written, one fresh opus review each, then the planner's revision and briefs.
5. `DEFAULT_EVERY` stays 1 (PC: 151.9 frames a second at the lowest); the Mac window (step 8) confirms it.
6. laz-1904: the USB disk is the whole cause (file save 0.62 s on the SSD). It closes with phase 21's plan.
7. Private side test (sonnet, brief runs/p19/side/brief.md, not in git), alone on the PC. After it, delete the PC tree D:/lazpy/p8/p19, which holds a game and save copy.
8. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (docs/plans/phase-19.md, section 4): M3 with the old and the new host (closes laz-1903), then M1. No lane builds or boots on the Mac meanwhile. Add the figures to docs/research/phase-19-measurements.md, then confirm section 1 of the roadmap by section 7 of that plan.
9. At phase 19's clean-up, clear about 250 MB of spent runs with ClearCache: runs/p19/scene/ try1 to try3, seed-wrong-save, repeat. Keep seed, core and try4.
When merging a lane: commit main first, merge with --no-ff and -m, search the report for private words, move it to docs/reviews/, remove the worktree, its branch and its in-use row, then Evidence, hours, commit.

Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page online is from 2026-12-24 19:43 (version 1798134194-f0fb), before the nine phase items. Each publish needs his own yes; asked, no answer yet. It blocks nothing.
- The PC has to stay on: steps 1, 2 and 7 use it.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 1902, 1903, 1904, 2000, 2100, 2200, 2300 and 2500 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Phase 19: docs/plans/phase-19.md, reports docs/reviews/p19-*.md. Working notes in runs/p19 (not in git; nothing private in it goes into a tracked file).
- Phase 20: docs/plans/phase-20.md, docs/briefs/p20-lanes.md. Phase 22: docs/plans/phase-22.md, docs/reviews/p22-review.md. Phase 23: docs/plans/phase-23.md; legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
