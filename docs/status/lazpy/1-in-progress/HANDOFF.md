<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 22:23 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2000: rerun of test_state.py and test_p13_debug.py on `p20`, waits for the Mac lock as p20re | scratchpad p20-re.sh, full log p20-re.log | main | the background job b99rmfui1 ends |
| laz-2200: whole quick suite on `p22` with capstone, no lock | scratchpad p22-fast.log | main | the background job boc2ys6i9 ends |
| laz-2100: lane L, first rewind runs on the real core, Mac and PC (sonnet) | .claude/worktrees/p21-l, brief docs/briefs/p21-lanes.md | a8691d24bb94c4f8c | /tmp/libazahar-py-p21-l-report.md is complete |
| laz-2300: lane L, first real boots of patched apps and `.cia` (sonnet), PC then Mac | .claude/worktrees/p23-l, brief docs/briefs/p23-lanes.md | a71d5dca13cc03b35 | /tmp/libazahar-py-p23-l-report.md is complete |
| laz-2300: lane X, fixes of the as-built review (sonnet) | .claude/worktrees/p23-x, brief docs/briefs/p23-fixes.md | a8e2f01592b9ffe97 | /tmp/libazahar-py-p23-x-report.md is complete |
| laz-2400: planner of release 1.7.0 (opus), writes docs/plans/ in the main checkout | brief docs/briefs/p24-plan.md | ad1fc5148cd77aece | /tmp/libazahar-py-p24-plan-report.md is complete |
| laz-2500: lane A, base patch and Mac dev build of the core (sonnet), holds the Mac lock since 22:13 | .claude/worktrees/p25-a, brief docs/briefs/p25-lanes.md | a1297fa187886bfee | /tmp/libazahar-py-p25-a-report.md is complete; a list may call it completed while its build runs |
| laz-2600: review of the phase 26 plan (opus), writes docs/reviews/ in the main checkout | brief docs/briefs/p26-review.md | a7c2c808cff6e69fd | its notification |

Branch tips: `p20` a9d95c22, `p21` c846cc9b, `p22` 06fa006b, `p23` 40c3e5fe (all three hold `p20`), `p25` c80e9036 (H and F in). A report in /tmp can exist before its lane is done: wait for the notification.
The session sits in .claude/worktrees/p22: use `git -C` and absolute paths, and do not remove that worktree while it does.
Guy, 20:57: "keep working, we have much to do". If the usage limit cuts an agent, resume it with SendMessage and go on in the main session. No wake-up is scheduled; no job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. Phase 20: the 22:11 rerun gave "1 failed, 18 passed" and the test's name was cut off, so no merge before the cause is known. When the new rerun is green or the cause is a test's own, merge `p20` into main; items 2000 and 1902 close; V4 (runs/p20/lv/v4_cost.py, load under 10) moves to the Mac window (step 8). Delete `C:/lazpy/w/p20` and `D:/lazpy/p8/p20` on the PC.
2. Phase 22: every lane is in. When its quick suite is green and `p20` is on main: add a docs/map/runners.md line on `runs/p22/venv/bin/python` (it has capstone; without it V1 ends as a skip) and merge `p22`. The emulator tests of 20 to 23 run once together, on the joined main.
3. Phase 23: merge L and X, then N10 of its review (release notes, STATUS). Rebuild any `--p16-apps` folder with `make testapp-files`. Merge, then the one full suite on the joined main. USING sections 12k and 12l come from `p22`, 12m from `p23`.
   Records then: roadmap-2.md and items 2300 and 2500 name ABI 12 and 13; phase 23 needed no host change, so phase 25 becomes ABI 12.
4. Phase 21: merge lane L (live rows), then the as-built review (opus). Its guide section is also called 12k: renumber it 12n (emulator.py docstring, STATUS.md, README.md, the 1.7.0 release notes, the lists in USING). The refusal between rewind and gdb, with its U5 row, is the main session's when `p21` and `p22` meet.
5. Phase 25: when A reports a green dev build, merge it, then start B, C, D, E side by side (sonnet, briefs in docs/briefs/p25-lanes.md, worktrees `p25-<lane>` from `p25` with `vendor` and `dl` linked). First read question 1 of the phase 26 review: must phase 25 add anything to core or host? G needs phases 20, 22, 23 joined. Before any PC build of the core, copy the PC's lazpy.5 core to runs/p25/core-lazpy5/ there.
6. Phase 26: after the review, one revision by its planner (SendMessage to aa35369121092a621; it also writes the lane briefs), then lanes D (from main), S (needs phase 20), T (on `p25`). Phase 24: after its plan, one review, one revision.
7. Private side test (sonnet, brief runs/p19/side/brief.md, not in git), alone on the PC. After it, delete the PC tree D:/lazpy/p8/p19, which holds a game and save copy (also the source of host and core for PC gates).
8. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (docs/plans/phase-19.md, section 4): M3 with the old and the new host (closes laz-1903), M1, V4, rewind's cost. No lane builds or boots on the Mac meanwhile. Add the figures to docs/research/phase-19-measurements.md, then confirm section 1 of the roadmap by section 7 of that plan. `DEFAULT_EVERY` stays 1 unless this window says otherwise.
9. laz-1904 closes with phase 21's plan (the USB disk was the whole cause). At phase 19's clean-up, clear about 250 MB of spent runs with ClearCache: runs/p19/scene/ try1 to try3, seed-wrong-save, repeat. Keep seed, core and try4.
When merging a lane: commit main first, merge with --no-ff and -m and check its exit code, search the report for private words, move it to docs/reviews/, remove the worktree, its branch and its in-use row, then Evidence, hours, commit.

Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page online is from 2026-12-24 19:43 (version 1798134194-f0fb), before the nine phase items. Each publish needs his own yes; asked, no answer yet. It blocks nothing.
- The PC has to stay on: steps 3, 4 and 7 use it.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 1902, 1903, 1904, 2000, 2100, 2200, 2300, 2400, 2500 and 2600 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Plans: docs/plans/phase-19.md to phase-23.md, phase-25.md, phase-26.md. Lane briefs: docs/briefs/p20-lanes.md to p25-lanes.md. Reviews and lane reports: docs/reviews/.
- Working notes of phase 19 in runs/p19 (not in git; nothing private in it goes into a tracked file). Legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
