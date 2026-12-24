<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 20:12 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1900: lane D, doc fixes and the two .cxi/.cia checks (sonnet) | .claude/worktrees/p19-d | ace3ed33b76d08e0b | its report /tmp/libazahar-py-p19-d-report.md |
| laz-1900: M6 (code writes) on the PC, background job | PC: D:/lazpy/p8/p19, output runs/p19/pc/m6.out | main | the output ends with rc |
| laz-1900: lane T1, time of saving and loading states (sonnet) | .claude/worktrees/p19-t1 | ac0f05b1289b3852d | its report /tmp/libazahar-py-p19-t1-report.md |
| laz-1900: lane T2, does saving change the run (sonnet) | .claude/worktrees/p19-t2 | ac73cdf8d7528cf8c | its report /tmp/libazahar-py-p19-t2-report.md |
| laz-1900: lane T3, cost of a picture per frame (sonnet) | .claude/worktrees/p19-t3 | ac7e9a81c56a1b584 | its report /tmp/libazahar-py-p19-t3-report.md |
| laz-2300: legal consult for phases 23 and 26 (opus) | main checkout, no commit | a39cab75cc8d70e88 | docs/research/legal-phase-23-26.md is written |
| laz-2000: the one revision of the phase 20 plan (opus) | main checkout, no commit: docs/plans/phase-20.md | a73e41b59305411a7 | it replies; the plan says rev 2 |

laz-500 stays open for asks from other projects. No job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. For each lane that reports: read its diff and report, move the report to docs/reviews/, merge with --no-ff, remove its worktree and its row in docs/storage/in-use.tsv, write item 1900's Evidence and the hours row.
   Lane D goes first: L5 and the docs step of phase 20 wait for it.
2. When T1 to T3 are in: brief and dispatch the PC run (docs/plans/phase-19.md, section 6, R-pc). The PC tree is ready; how to ship files and start a job: runs/p19/pc/report.md, "Next agent". Check the first log
   rows of tools/quiet_run.py: its Windows branch has never run (docs/reviews/p19-b-report.md). The private test runs last on the PC; its Rev 2 section wins (runs/p19/side-test-plan.md); Guy allowed temporary pictures.
3. Ask Guy when the Mac may be quiet for about 10 minutes, then run the Mac window (section 4 of the plan): M3, then M1.
4. When the phase 20 revision is back: search it for private words, commit, do its step S0 on branch p20, then its lanes, side by side with 19 but outside the timing window.
5. When the legal consult is back: commit it, put its answers into items 2300 and 2600. The next free opus slot: the plan of phase 22 (docs/research/gdb-packets.md, docs/research/unwind-tables.md, item 2200's notes),
   then 21 once phase 19's state times are in.
6. Results of 19 go to docs/research/phase-19-measurements.md; then confirm or change section 1 of the roadmap by section 7 of the plan. Phases follow each other without stopping.
7. At phase 19's clean-up, clear about 250 MB of spent runs with ClearCache: runs/p19/scene/ try1 to try3, seed-wrong-save, repeat. Keep seed, core and try4.

Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page online is from 2026-12-24 19:43 (version 1798134194-f0fb), before the nine phase items. Each publish needs his own yes; asked twice, no answer yet. It blocks nothing.
- The PC has to stay on for step 2.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 2000, 2200, 2300 and 2500 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Phase 19: docs/plans/phase-19.md, lane briefs docs/briefs/p19-lanes.md, reports docs/reviews/p19-b-report.md and docs/reviews/p19-w-report.md. Working notes in runs/p19 (not in git; nothing private in it goes into a tracked file).
- Phase 20: docs/plans/phase-20.md, docs/reviews/p20-review.md. Legal brief: docs/briefs/p23-legal.md.
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
