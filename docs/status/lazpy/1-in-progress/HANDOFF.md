<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 22:52 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1900: a private side test (sonnet), alone on the PC, holds the PC lock | runs/p19/side/ (not in git) | aa9890dfeb6c98e91 | its notification; report runs/p19/side/report.md |
| laz-2100: as-built review of rewind (opus) | brief docs/briefs/p21-asbuilt.md | a832df9515c4b4dfa | docs/reviews/p21-asbuilt-review.md is complete |
| laz-2400: the one revision of the 1.7.0 plan (opus); writes docs/plans/phase-24.md and docs/briefs/p24-lanes.md in main's tree | main's tree, not committed | ad1fc5148cd77aece | /tmp/libazahar-py-p24-rev2-report.md is complete |

Branch tips: main 620f0476 holds phases 20, 22 and 23; `p21` 9d2b2d69 (holds `p20` only); `p25` b12c0f92 holds every core lane, F, H and main. Done and read, to merge into the new branch `p26` (made from `p25`): `p26-t` b2d4920b, `p26-s` be196eda, `p26-d` 355ff13f (reports in /tmp).
The session now sits in the main checkout; use `git -C` and absolute paths for worktrees.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. Start phase 25's lane G (sonnet, own worktree from `p25`, docs/briefs/p25-lanes.md section G, docs/reviews/p25-f-report.md): it may start now.
2. Phase 25's join, the main session's (brief, "Main session"): the 18 new names from docs/reviews/p25-{b,c,d,e}-report.md into core/EXPORTS, `core_exports.py --patch`, all patches and every may-drop-left-out stack at
   `--fuzz 0`, the Makefile rule for the sleep test (p25-b report), Mac incremental build in runs/p25/devcore-mac, then the PC build (first copy the PC's lazpy.5 core to runs/p25/core-lazpy5/ there). Make `p26` and merge its three lanes.
3. The fast suite and the live tests of phases 20 to 23 once on main, on the Mac (host library rebuilt 22:51; LAZ_CORE = v1.6.0's released core, copy in runs/p19/cxi/core; build-core/ holds a dev build), and on the
   PC after the side test (model runs/p20/pcgate/). Rebuild any `--p16-apps` folder with `make testapp-files`.
4. Phase 21: after its review, the fixes, then merge. Its guide section 12k becomes 12n (emulator.py docstring, STATUS.md, README.md, the 1.7.0 release notes, the lists in USING). The refusal between
   rewind and gdb, with its U5 row, is the main session's at this merge. Then the one full suite on main.
5. Phase 25 after the join: P2 (`emulator.py`) after G, P3 after phase 21, `__init__.py`, docs, the fault run; lane I last. Phase 26: C1 needs phase 21 on main too.
6. Phase 24: after the revision, lane T, then lane D after step 4. Commit 986afbdd (docs/reviews/p20-s0-report.md line 2) holds a private word and a home path; it is
   in main and every open branch, not on GitHub. The plan of its clean-up: docs/reviews/p24-review.md, "Question 3". Tell Guy before it runs. No push before it.
7. Clean-up of what is merged (reload the ClearCache skill first): on the PC `C:/lazpy/w/p20` and `D:/lazpy/p8/p20`; after the side test D:/lazpy/p8/p19, which holds a game and save copy
   (also the source of host and core for PC gates: copy those first). On the Mac about 250 MB in runs/p19/scene/ (try1 to try3, seed-wrong-save, repeat); keep seed, core and try4.
8. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (docs/plans/phase-19.md, section 4): M3 with the old and the new host (closes laz-1903), M1, V4 (runs/p20/lv/v4_cost.py, load under 10;
   closes laz-2000 with `test_state_boot` inside 2.5 s), rewind's cost (tools/rewind_cost.py). No lane builds or boots on the Mac meanwhile. Add the figures to docs/research/phase-19-measurements.md,
   then confirm section 1 of the roadmap by section 7 of that plan. `DEFAULT_EVERY` stays 1 unless this window says otherwise.
9. laz-1904 closes with phase 21's plan (the USB disk was the whole cause).
When merging a lane: commit main first, merge with --no-ff and -m and check its exit code, search the report for private words, move it to docs/reviews/, remove the worktree, its branch and its in-use row, then Evidence, hours, commit.

Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page online is from 2026-12-24 19:43 (version 1798134194-f0fb), before the nine phase items. Each publish needs his own yes; asked, no answer yet. It blocks nothing.
- Nothing for the PC: Guy keeps it on tonight (2026-12-24 about 22:40).
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 1903, 1904, 2000, 2100, 2200, 2300, 2400, 2500 and 2600 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Plans: docs/plans/phase-19.md to phase-26.md. Lane briefs: docs/briefs/p20-lanes.md to p26-lanes.md. Reviews and lane reports: docs/reviews/.
- Working notes of phase 19 in runs/p19 (not in git; nothing private in it goes into a tracked file). Legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
