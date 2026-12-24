<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 20:11 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1900: lane D, doc fixes (sonnet) | .claude/worktrees/p19-d | ace3ed33b76d08e0b | its report /tmp/libazahar-py-p19-d-report.md |
| laz-1900: lane T1, time of saving and loading states (sonnet) | .claude/worktrees/p19-t1 | ac0f05b1289b3852d | its report /tmp/libazahar-py-p19-t1-report.md |
| laz-1900: lane T2, does saving change the run (sonnet) | .claude/worktrees/p19-t2 | ac73cdf8d7528cf8c | its report /tmp/libazahar-py-p19-t2-report.md |
| laz-1900: lane T3, cost of a picture per frame (sonnet) | .claude/worktrees/p19-t3 | ac7e9a81c56a1b584 | its report /tmp/libazahar-py-p19-t3-report.md |
| laz-1900: lane P, the PC tree (sonnet) | PC: D:/lazpy/p8/p19 | a30b11cca93a29c40 | its report /tmp/libazahar-py-p19-p-report.md |
| laz-2300: legal consult for phases 23 and 26 (opus) | main checkout, no commit | a39cab75cc8d70e88 | docs/research/legal-phase-23-26.md is written |
| laz-2000: the one revision of the phase 20 plan (opus) | main checkout, no commit: docs/plans/phase-20.md | a73e41b59305411a7 | it replies; the plan says rev 2 |

The scene probe left about 250 MB of spent runs (runs/p19/scene: try1 to try3, seed-wrong-save, repeat): clear them with ClearCache at phase 19's clean-up. Keep seed, core and try4.
laz-500 stays open for asks from other projects. No job runs on GitHub.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work.
1. Phase 19 (docs/plans/phase-19.md, section 6): merge lane D as soon as it reports (S0's docs step and L5 of phase 20 wait for it), then T1 to T3; then the PC run (W and B are merged). The Mac timing window needs Guy's word that the Mac is free.
   The private test runs last on the PC; its Rev 2 section wins (runs/p19/side-test-plan.md). Guy gave his word on temporary pictures (20:07).
2. When the phase 20 revision is back: search it for private words, commit, do step S0 on branch `p20`, then its six lanes.
   Guy's test rule for every brief: each test is necessary, the set is minimal, and it starts from the quickest state (load a saved state, do not walk twice).
3. Build and measure by the plans' lanes, 19 and 20 side by side; 19's doc fixes merge before any lane of 20. One timing run at a time per machine, with nothing else on it. The PC must be on.
4. The next opus slot that frees up: the plan of phase 22 (docs/research/gdb-packets.md, docs/research/unwind-tables.md, the notes in item 2200),
   then 21 once phase 19's state times are in.
5. Confirm or change section 1 of the roadmap from phase 19's results. Phases follow each other without stopping.
Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- The progress page was republished 2026-12-24 19:43 with Guy's yes (version 1798134194-f0fb); each publish needs his own yes, and the nine phase items and the memory search fix are newer than that page: ask him.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 2000, 2200, 2300 and 2500 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Plan and review of 19: docs/plans/phase-19.md, docs/reviews/p19-review.md. Plan and review brief of 20: docs/plans/phase-20.md, docs/reviews/p20-review.md. Lane briefs of 19: docs/briefs/p19-lanes.md. Working notes: runs/p19 (not in git; nothing private in it ever goes into a tracked file).
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
