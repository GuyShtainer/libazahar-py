<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 20:02 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1900: the one revision of the phase 19 plan (opus) | main checkout, no commit: docs/plans/phase-19.md and the private plan in runs/p19 | ad17784802b8f739a | it replies; the plan says Rev 1 |
| laz-2000: fresh review of the phase 20 plan (opus, read-only) | main checkout, no commit: docs/reviews | a32fd8bb0887626e5 | its report in docs/reviews is written |

The scene probe left about 250 MB of spent runs (runs/p19/scene: try1 to try3, seed-wrong-save, repeat): clear them with ClearCache at phase 19's clean-up. Keep seed, core and try4.
laz-500 stays open for asks from other projects. No job runs on GitHub or the PC.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Keep both opus slots on real work.
1. When the phase 19 revision is back: read it, search it for private words, commit, then dispatch its lanes (it is the green light). Every finding of docs/reviews/p19-review.md was accepted.
   The private test's pictures need Guy's word first (runs/p19/side-test-review.md, finding 1); its steps by numbers do not.
2. When the phase 20 review is back: commit it, then send it to the phase 20 planner (a73e41b59305411a7, SendMessage) for the one revision.
3. Build and measure by the plans' lanes, 19 and 20 side by side; 19's doc fixes merge before any lane of 20. One timing run at a time per machine, with nothing else on it. The PC must be on.
4. The next opus slot that frees up: the ip-legal consult for phases 23 and 26, then the plan of phase 22 (docs/research/gdb-packets.md, docs/research/unwind-tables.md, the notes in item 2200),
   then 21 once phase 19's state times are in.
5. Confirm or change section 1 of the roadmap from phase 19's results. Phases follow each other without stopping.
Not granted: a push of new work, publishing, switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- May agents look at the private test's pictures through temporary copies on the Mac? Asked 2026-12-24; only the picture steps of that test wait for it.
- The progress page was republished 2026-12-24 19:43 with Guy's yes (version 1798134194-f0fb); each publish needs his own yes, and the nine phase items and the memory search fix are newer than that page: ask him.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: 1900, 2000, 2200 and 2500 in this folder. Roadmap: docs/plans/roadmap-2.md. Open gaps: docs/research/feature-gap-2.md.
- Plan and review of 19: docs/plans/phase-19.md, docs/reviews/p19-review.md. Plan and review brief of 20: docs/plans/phase-20.md, docs/briefs/p20-review.md. Working notes: runs/p19 (not in git; nothing private in it ever goes into a tracked file).
- Guy's words on the roadmap: docs/status/lazpy/5-done/1800-roadmap-remaining-gaps.md.
- The last release's scripts: runs/p17. State fixtures: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC).
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
