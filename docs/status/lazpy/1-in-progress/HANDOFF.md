<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-28 21:27 (main loop; v1.12.0 is public, tag on c8c20a60, core lazpy.8 of v1.10.0, ABI 13, live protocol 11)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3900: build the crash hunter (sonnet, brief docs/briefs/p39-B.md) | .claude/worktrees/p39-hunt | ab7eb84b2d1dfa7d2 | /tmp/libazahar-py-p39-hunt-report.md is written, both gate lines green |
| laz-3900: fix, a shot right after a state load killed the worker (branch p39-shotfix, merge when green, then make in main) | runs/p39/shotfix/run.sh, live.log | main | the probe app says refused 3 times and the tests pass |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-500: an open ask of a user goes first, if one came in (its item file). None is open now.
2. laz-3900: build docs/plans/phase-39.md Rev 1 in the sonnet lane p39-hunt (brief docs/briefs/p39-B.md; the comparison is out, G2 failed),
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
