<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 19:44 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1900: the plan of phase 19, measure first (opus, read-only) | main checkout, no commit: the phase 19 plan in docs/plans, runs/p19/side-test-plan.md | ad17784802b8f739a | its report /tmp/libazahar-py-p19-plan-report.md is written |

laz-500 stays open for asks from other projects. No job runs on GitHub, the Mac or the PC.

## Next steps, in order
1. When the plan is back: search it for private words, commit it, then one fresh opus review (read-only, into docs/reviews), then the planner's one revision,
   which is the green light. The private side test's plan (runs/p19/side-test-plan.md) is reviewed too, but its findings stay in runs/p19.
2. Build and measure by the plan's lanes with cheap agents. One timing run at a time per machine, and nothing else on that machine. The PC must be on (it answered 19:44).
3. Confirm or change section 1 of the roadmap from the results, close laz-1900, then phase 20 the same way, and so on without stopping between phases.
Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- Nothing blocks. The progress page was republished 2026-12-24 19:43 with Guy's yes (version 1798134194-f0fb); a later publish may need his yes again.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Item: docs/status/lazpy/1-in-progress/1900-phase-19-measure-first.md. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- The planner's brief: docs/briefs/p19-plan.md. Working notes: runs/p19 (not in git; nothing private in it ever goes into a tracked file).
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
