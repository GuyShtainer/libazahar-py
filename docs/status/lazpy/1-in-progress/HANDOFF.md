<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 19:46 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1900: the plan of phase 19, measure first (opus, read-only) | main checkout, no commit: the phase 19 plan in docs/plans, runs/p19/side-test-plan.md | ad17784802b8f739a | its report /tmp/libazahar-py-p19-plan-report.md is written |
| laz-2000: the plan of phase 20, everyday scripting (opus, read-only) | main checkout, no commit: the phase 20 plan in docs/plans | a73e41b59305411a7 | its report /tmp/libazahar-py-p20-plan-report.md is written |
| laz-1900: which functions have call-stack tables (sonnet) | runs/p19/elf | aac67006db276de91 | runs/p19/elf/report.md is written |
| laz-2200: what GDB asks a server, logged on a dummy one (sonnet) | runs/p19/gdb | a62e35d295edec269 | runs/p19/gdb/report.md is written |
| laz-2500: option re-read and texture address facts from the source (sonnet) | runs/p19/facts25 | acf2262f9e0c250de | runs/p19/facts25/report.md is written |

laz-500 stays open for asks from other projects. No job runs on GitHub, the Mac or the PC.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work.
1. When a plan (19 or 20) is back: search it for private words, commit it, one fresh opus review (read-only, into docs/reviews), then the planner's one revision,
   which is the green light. The private side test's plan (runs/p19/side-test-plan.md) is reviewed too; its findings stay in runs/p19.
2. Build and measure by the plans' lanes, 19 and 20 side by side. One timing run at a time per machine, and nothing else on that machine. The PC must be on.
3. The next opus slot that frees up: the ip-legal consult for phases 23 and 26, then the plan of phase 22 (from the reports in runs/p19/gdb and runs/p19/elf),
   then 21 once phase 19's state times are in. Move the facts reports into docs/research when their phase is planned.
4. Confirm or change section 1 of the roadmap from phase 19's results. Phases follow each other without stopping.
Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- Nothing blocks. The progress page was republished 2026-12-24 19:43 with Guy's yes (version 1798134194-f0fb); a later publish may need his yes again.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 2000, 2200 and 2500 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- The planners' briefs: docs/briefs/p19-plan.md, docs/briefs/p20-plan.md. Working notes: runs/p19 (not in git; nothing private in it ever goes into a tracked file).
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
