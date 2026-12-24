<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 22:11 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2000: rerun of test_state.py and test_p13_debug.py on `p20`, waits for the Mac lock as p20re | scratchpad p20-re.sh | main | the background job bc2kv8ok9 ends |
| laz-2200: lane G2, live debugger tests (sonnet), holds the Mac lock since 22:09 | .claude/worktrees/p22-g2 | a089b66005b3ef0c5 | /tmp/libazahar-py-p22-g2-report.md is complete |
| laz-2200: lane X1, damaged and packed ELF files (sonnet) | .claude/worktrees/p22-x1, brief docs/briefs/p22-fixes.md | a5a1ce5764bf1a564 | /tmp/libazahar-py-p22-x1-report.md is complete |
| laz-2100: lane W, rewind wiring (sonnet) | .claude/worktrees/p21-w, brief docs/briefs/p21-lanes.md | a494a0ebc688b3d9d | /tmp/libazahar-py-p21-w-report.md is complete |
| laz-2300: lane L, first real boots of patched apps and `.cia` (sonnet), PC then Mac | .claude/worktrees/p23-l, brief docs/briefs/p23-lanes.md | a71d5dca13cc03b35 | /tmp/libazahar-py-p23-l-report.md is complete |
| laz-2300: as-built review of `p23` (opus) | brief docs/briefs/p23-asbuilt.md | afb87cb674a501244 | docs/reviews/p23-asbuilt-review.md is complete |
| laz-2500: lane A, base patch and Mac dev build of the core (sonnet) | .claude/worktrees/p25-a, brief docs/briefs/p25-lanes.md | a1297fa187886bfee | /tmp/libazahar-py-p25-a-report.md is complete |
| laz-2500: lane F, host side, ABI 12 (sonnet) | .claude/worktrees/p25-f, same brief | a9d4cd4ac50d07a55 | /tmp/libazahar-py-p25-f-report.md is complete |
| laz-2600: planner of phase 26 (opus), writes docs/plans/ in the main checkout | brief docs/briefs/p26-plan.md | aa35369121092a621 | /tmp/libazahar-py-p26-plan-report.md is complete |

Branch tips: `p20` a9d95c22, `p21` 3fe92734 (engine in), `p22` 9c7a0391 (X2 in), `p23` 82fb6c1b, `p25` 5bc2950b (H in). `p21`, `p22`, `p23` lack a9d95c22 (one test line). A report in /tmp can exist before its lane is done: wait for the notification.
Guy, 20:57: "keep working, we have much to do". If the usage limit cuts an agent, resume it with SendMessage and go on in the main session. No wake-up is scheduled; no job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. Phase 20: when the rerun is green, merge `p20` into main; items 2000 and 1902 close; V4 (runs/p20/lv/v4_cost.py, load under 10) moves to the Mac window (step 7). Delete `C:/lazpy/w/p20` and `D:/lazpy/p8/p20` on the PC.
2. Phase 22: merge X1 and G2, then the whole fast suite on `p22` (`PY=runs/p22/venv/bin/python` has capstone), a docs/map/runners.md line on that venv, merge.
3. Phase 23: merge L, act on the as-built review. Rebuild any `--p16-apps` folder with `make testapp-files`. One full suite, merge. USING sections 12k and 12l come from `p22`, 12m from `p23`.
   Records then: roadmap-2.md and items 2300 and 2500 name ABI 12 and 13; phase 23 needed no host change, so phase 25 becomes ABI 12. Phase 25 also rewords the core's "must be decrypted" text.
4. Phase 21: merge W, then lane L (live rows), then the as-built review. The refusal between rewind and gdb, with its U5 row, is the main session's when `p21` and `p22` meet.
5. Phase 25: act at once on the first section of phase 26's plan report. Merge A and F; lanes B, C, D, E start side by side when A's dev build is green; G needs F and phases 20, 22, 23 joined. Before any PC build of the core, copy the PC's lazpy.5 core to runs/p25/core-lazpy5/ there.
   Phase 26: one review of the plan, one revision.
6. Private side test (sonnet, brief runs/p19/side/brief.md, not in git), alone on the PC. After it, delete the PC tree D:/lazpy/p8/p19, which holds a game and save copy (also the source of host and core for PC gates).
7. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (docs/plans/phase-19.md, section 4): M3 with the old and the new host (closes laz-1903), M1, V4. No lane builds or boots on the Mac meanwhile. Add the figures to docs/research/phase-19-measurements.md, then confirm section 1 of the roadmap by section 7 of that plan. `DEFAULT_EVERY` stays 1 unless this window says otherwise.
8. laz-1904 closes with phase 21's plan (the USB disk was the whole cause). At phase 19's clean-up, clear about 250 MB of spent runs with ClearCache: runs/p19/scene/ try1 to try3, seed-wrong-save, repeat. Keep seed, core and try4.
When merging a lane: commit main first, merge with --no-ff and -m and check its exit code, search the report for private words, move it to docs/reviews/, remove the worktree, its branch and its in-use row, then Evidence, hours, commit.

Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page online is from 2026-12-24 19:43 (version 1798134194-f0fb), before the nine phase items. Each publish needs his own yes; asked, no answer yet. It blocks nothing.
- The PC has to stay on: steps 1, 3 and 6 use it.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 1902, 1903, 1904, 2000, 2100, 2200, 2300, 2500 and 2600 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Phase 19: docs/plans/phase-19.md, reports docs/reviews/p19-*.md. Working notes in runs/p19 (not in git; nothing private in it goes into a tracked file).
- Phase 20: docs/plans/phase-20.md, docs/briefs/p20-lanes.md. Phase 22: docs/plans/phase-22.md, docs/reviews/p22-asbuilt-review.md, docs/briefs/p22-fixes.md. Phases 21, 23, 25: docs/plans/phase-21.md, phase-23.md, phase-25.md; legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
