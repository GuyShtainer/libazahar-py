<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 22:04 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2000: whole suite on `p20`, Mac (holds the Mac lock) | results in the session scratchpad, p20-suite.log and p20-junit.xml | main | the background job bj8m6hwnh ends |
| laz-2100: memory after load and replay (sonnet), waits for the Mac lock | runs/p21/step0, brief docs/briefs/p21-memory.md | a4096e0f7bfef873e | /tmp/libazahar-py-p21-memory-report.md is complete |
| laz-2200: as-built review of `p22` (opus) | brief docs/briefs/p22-asbuilt.md | a9f6c375851a836e0 | docs/reviews/p22-asbuilt-review.md is complete |
| laz-2100: lane R, the rewind engine (sonnet) | .claude/worktrees/p21-r, brief docs/briefs/p21-lanes.md | a96df49f7c71cc771 | /tmp/libazahar-py-p21-r-report.md is complete |
| laz-2300: lane L, first real boots of patched apps and `.cia` (sonnet), PC then Mac | .claude/worktrees/p23-l, brief docs/briefs/p23-lanes.md | a71d5dca13cc03b35 | /tmp/libazahar-py-p23-l-report.md is complete |
| laz-2300: as-built review of `p23` (opus) | brief docs/briefs/p23-asbuilt.md | afb87cb674a501244 | docs/reviews/p23-asbuilt-review.md is complete |
| laz-2500: lane A, base patch and Mac dev build of the core (sonnet), waits for the Mac lock for its build | .claude/worktrees/p25-a, runs/p25/devcore-mac, brief docs/briefs/p25-lanes.md | a1297fa187886bfee | /tmp/libazahar-py-p25-a-report.md is complete |
| laz-2500: lane F, host side, ABI 12 (sonnet) | .claude/worktrees/p25-f, same brief | a9d4cd4ac50d07a55 | /tmp/libazahar-py-p25-f-report.md is complete |
| laz-2500: lane H, test apps (sonnet) | .claude/worktrees/p25-h, same brief | ad99e808129b05720 | /tmp/libazahar-py-p25-h-report.md is complete |

Stopped, to resume with SendMessage when the Mac lock is free: laz-2200 lane G2, live debugger tests (sonnet, a089b66005b3ef0c5), .claude/worktrees/p22-g2, its test file is not committed yet.
Branch tips: `p20` 15100b26 (review fixes in, test fix after the gates), `p21` af446faf (lane J in), `p22` 5438193a (wired, documented; lacks `p20`'s 15100b26), `p23` 82fb6c1b (wired, `p20` in). A report in /tmp can exist before its lane is done: wait for the notification.
Guy, 20:57: "keep working, we have much to do". If the usage limit cuts an agent, resume it with SendMessage and go on in the main session. No wake-up is scheduled; no job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. Phase 20: the PC gate is done (item 2000, last Evidence line). Read the Mac suite: its three failures in test_p13_debug.py are fixed in 15100b26, any other is new. Then V4 when the load is under 10 (runs/p20/lv/v4_cost.py), or note it as open for the Mac window (step 8); merge `p20` into main; items 2000 and 1902 close. Delete `C:/lazpy/w/p20` and `D:/lazpy/p8/p20` on the PC.
2. Phase 22: resume and merge G2, merge `p20` in, act on the as-built review, whole fast suite on `p22` when the Mac is free (`PY=runs/p22/venv/bin/python` has capstone), a docs/map/runners.md line on that venv.
3. Phase 23: lane L runs (live rows V1 and V2). Rebuild any `--p16-apps` folder with `make testapp-files`. Then the suite, one opus as-built review, merge. USING sections 12k and 12l come from `p22`, 12m from `p23`.
   Records then: roadmap-2.md and items 2300 and 2500 name ABI 12 and 13; phase 23 needed no host change, so phase 25 becomes ABI 12. Phase 25 also rewords the core's "must be decrypted" text.
4. Phase 21: lane R runs; send it the memory answer when it comes (one line of the engine). W after phase 20 is on main and R in `p21`, not beside another wiring; then L. The refusal between rewind and gdb is part of W.
   Phase 25 (plan rev 2, branch `p25`): merge A, F and H as they come; lanes B, C, D, E start side by side when A's dev build is green; G needs F and phases 20, 22, 23 joined.
   Before any PC build of the core, copy the PC's lazpy.5 core to runs/p25/core-lazpy5/ there.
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
- Phase 20: docs/plans/phase-20.md, docs/briefs/p20-lanes.md. Phase 22: docs/plans/phase-22.md, docs/reviews/p22-review.md. Phases 21, 23, 25: docs/plans/phase-21.md, phase-23.md, phase-25.md; legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
