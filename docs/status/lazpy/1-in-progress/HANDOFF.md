<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-28 21:03 (main loop; v1.12.0 is public, tag on c8c20a60, core lazpy.8 of v1.10.0, ABI 13, live protocol 11)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3900: opus review of the crash hunter's plan | main, read-only | a226a4139025b6e1e | docs/reviews/p39-review.md is written |
| laz-3900: M1, how often two builds walk apart | runs/p39/trial/m1.py, m1.log | main | it prints apart N of 6, wild and gentle |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-500: an open ask of a user goes first, if one came in (its item file). None is open now.
2. laz-3900: revise docs/plans/phase-39.md once from the review and M1 (gate G2 decides if the comparison ships), then build it: one sonnet lane, brief from docs/briefs/TEMPLATE.md,
   then one opus as-built review. No push or release overnight (told the night session 12-28); the release waits for the morning.
3. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
4. The next release takes along what is on main since 1.12.0 (laz-3800, two Windows clock faults). Before publishing, GitHub's test-windows and the live job must be green on the release commit, read per job.
   On the PC stay: D:/lazpy/p37/gh (the published 1.12.0, for the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-* (the live install is in C:/lazpy/STAMP.json), everything of other projects.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3900); the trial: docs/research/hunt-trial.md; the last release: docs/status/lazpy/5-done/3700-phase-37-release-1-12-0.md and runs/p37/notes.md (the scripts to copy for the next one); a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
