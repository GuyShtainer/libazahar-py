<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 23:01 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2500: opus review of the joined core patches, read only | reads .claude/worktrees/p25 (core tip 03f62c47) | a78e73cc65d14ced1 | docs/reviews/p25-core-review.md is complete |
| laz-2400: lane T1, staging and release check (sonnet) | .claude/worktrees/p24-t1 | a1d0b3de2b8d43757 | /tmp/libazahar-py-p24-t1-report.md is complete |
| laz-2400: lane T2, clone check (sonnet) | .claude/worktrees/p24-t2 | acc23d43b30a1187f | /tmp/libazahar-py-p24-t2-report.md is complete |
| laz-2500: Mac dev build of the joined core lazpy.6, under the Mac lock (task bk4gf1k4c) | runs/p25/join/build.sh, build.log | main | build.log ends with "build rc=" |

Branch tips: main holds phases 20, 22 and 23 and the first half of the 1.7.0 texts (64bcba3e, version 1.7.0, not released); `p21` 9d2b2d69 (holds `p20` only); `p25` and `p25-g` 15adf051 hold every core lane, F, G, H, main and the
join (39 exports); `p26` 53c370cf is made from `p25` b12c0f92 and holds lanes T, S and D. The shell sits in the toolkit root: use `git -C` and absolute paths.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. If no row above names them, dispatch two sonnet agents now: the rewind fix round (docs/briefs/p21-fixes.md, worktree p21; it also merges main and renumbers the guide section to 12n), and step P2 (docs/briefs/p25-p2.md, worktree p25-g).
2. When the Mac build ends: `nm -gU` shows 39 `lazpy_` names, a boot of the test app, then the PC dev build (first copy the PC's lazpy.5 core to runs/p25/core-lazpy5/ there; needs the PC lock; the PC is free since the side test ended).
   A link error in a may-drop part: drop order 0038, 0035, 0034, 0040. My edit to 0030 (`lazpy_tex_list` shows the frame just run) was never compiled before this build.
3. The fast suite and the live tests of phases 20 to 23 once on main, on the Mac (LAZ_CORE = v1.6.0's released core, copy in runs/p19/cxi/core; build-core/ holds a dev build), and on the PC (free now)
   (model runs/p20/pcgate/). Rebuild any `--p16-apps` folder with `make testapp-files`.
4. P2 in: merge into `p25`, then `p25` into `p26`. P3 after phase 21 (a new kind must not copy the journal's early return while a cut is pending). Then docs, the fault run; lane I last (needs the joined dev core).
5. The rewind fixes in: read them, rerun the live rows on Mac and PC, merge `p21` into main. Then the one full suite on main. Phase 26's lane C1 needs phases 21 and 25 (P2) in `p26`, and the review's rule for a `back`
   that fails after it moved (docs/reviews/p21-asbuilt-review.md, last part but one).
6. Phase 24: merge T1, then T2; lane D's steps 4 and 5 (STATUS, USING) after phase 21, with the notes' sentences on Windows brought up to date (the PC did run the callbacks live). Then the history rewrite (plan, step 2):
   commit 986afbdd (docs/reviews/p20-s0-report.md line 2) holds a private word and a home path; it is in main and every open branch, not on GitHub. About 170 commits on main get new ids.
   Rehearse first, tell Guy before it runs, no lane writing. No push before it.
7. The reviser's idea, not decided: at the release push the tag, publish, and push main last, so that installs from main never fail for some minutes (docs/reviews/p24-rev2-report.md).
8. Clean-up of what is merged (reload the ClearCache skill first): on the PC `C:/lazpy/w/p20` and `D:/lazpy/p8/p20`; and D:/lazpy/p8/p19 (the side test is done), which holds a game and save copy
   (also the source of host and core for PC gates: copy those first). On the Mac about 250 MB in runs/p19/scene/ (try1 to try3, seed-wrong-save, repeat); keep seed, core and try4.
9. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (docs/plans/phase-19.md, section 4): M3 with the old and the new host (closes laz-1903), M1, V4 (runs/p20/lv/v4_cost.py, load under 10;
   closes laz-2000 with `test_state_boot` inside 2.5 s), rewind's cost (tools/rewind_cost.py). No lane builds or boots on the Mac meanwhile. Add the figures to docs/research/phase-19-measurements.md,
   then confirm section 1 of the roadmap by section 7 of that plan. `DEFAULT_EVERY` stays 1 unless this window says otherwise.
10. laz-1904 closes with phase 21's plan (the USB disk was the whole cause).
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
- Working notes of phase 19, with the side test's report, in runs/p19 (not in git; nothing private in it goes into a tracked file). Legal conditions for 23 and 26: docs/research/legal-phase-23-26.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
