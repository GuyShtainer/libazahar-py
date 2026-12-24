<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 21:51 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2000: whole suite on `p20`, Mac (holds the Mac lock) | results in the session scratchpad, p20-suite.log and p20-junit.xml | main | the background job bj8m6hwnh ends |
| laz-2000: PC gate of phase 20 (holds the PC lock) | runs/p20/pcgate, output pc.out | main | the background job brkcxcjz5 ends |
| laz-2100: revision of the rewind plan, lane briefs (opus) | docs/plans/phase-21.md, docs/briefs/p21-lanes.md | a46b48468e87360c4 | it reports rev 2 |
| laz-2100: memory after load and replay (sonnet) | runs/p21/step0, brief docs/briefs/p21-memory.md | a4096e0f7bfef873e | /tmp/libazahar-py-p21-memory-report.md is complete |
| laz-2200: lane G2, live debugger tests (sonnet) | .claude/worktrees/p22-g2, brief docs/briefs/p22-lanes.md, section G2 | a089b66005b3ef0c5 | /tmp/libazahar-py-p22-g2-report.md is complete |
| laz-2500: revision of the core rebuild plan, lane briefs (opus) | docs/plans/phase-25.md, docs/briefs/p25-lanes.md | a84289e89a1d54834 | /tmp/libazahar-py-p25-rev2-report.md is complete |

Branch tips: `p20` 0b2f8fb8 (review fixes in), `p22` 5438193a (wired, `p20` in, documented), `p23` 89ee95dd (all lanes before the wiring). A report in /tmp can exist before its lane is done: wait for the notification.
Guy, 20:57: "keep working, we have much to do". If the usage limit cuts an agent, resume it with SendMessage and go on in the main session. No wake-up is scheduled; no job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. Phase 20: read both gates' results (docs/plans/phase-20.md, section 6). The PC gate sets no `LAZ_CORE_OLD*`, so old-core tests may skip or fail for that. Then the trims of U4c and the doctor's third Restart Manager call, V4 when the load is under 10 (runs/p20/lv/v4_cost.py), merge `p20` into main; items 2000 and 1902 close. Delete `C:/lazpy/w/p20` and `D:/lazpy/p8/p20` on the PC.
2. Phase 22: whole fast suite on `p22` when the Mac is free (`PY=runs/p22/venv/bin/python` has capstone), a docs/map/runners.md line on that venv, merge G2, then one opus as-built review.
3. Phase 23: wiring W by the main session after phase 20 is in main, not beside another wiring: `boot_dir = workdir / "libazahar-boot"`; `prepare` returns `app` itself when no copy is needed; call `check_other_overrides` after `fresh_sd` and before `prepare`; USING text in docs/reviews/p23-c2-report.md; docs/map/runners.md:88-92 needs `make testapp-files`. Then lane L (live rows). Rebuild any `--p16-apps` folder.
4. Phase 21: after the revision, lane J (sonnet) from `p20`'s tip; R after J and the memory figures; then W and L. `rewind` and `gdb_server` must refuse each other: whichever is wired second writes it.
   Phase 25: after the revision, start its first lanes as docs/briefs/p25-lanes.md allows.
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
