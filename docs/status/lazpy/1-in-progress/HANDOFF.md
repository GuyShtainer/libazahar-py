<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-26 14:38 (main loop; v1.9.0 is public since 2026-12-26 09:31, tag on 4d21ffb9, core lazpy.7, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3200 step 3: Mac release core and its tests | .claude/worktrees/rel32, runs/p32/gates | main | runs/p32/gates/gates.log ends with BAD=0 |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Clean-up of the PC, when 1.10.0's cores are built: D:/lazpy/p8/p30-o1, p30-stoplook, p30-states, C:/lazpy/w/p30, C:/lazpy/w/p31. Keep there D:/lazpy/p17/pc/fixture-v1.6.0 and D:/lazpy/p32/fixture-v1.9.0; on the Mac keep core-180, rel31, p30s, runs/release, runs/p25/devcore-mac, runs/p30/core-lazpy6. The Mac's merged lanes are gone (2026-12-26).
2. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
3. laz-3200, version 1.10.0 with faster rewind: `docs/plans/phase-32.md`, steps in its section on steps; steps 0a, 0b, 1 and 2 are done; now 3: the core builds in rel32 (`build-core/build.exit`), `runs/p32/gates-mac.sh` follows (log `runs/p32/gates-mac.run`), then NOTICES.md from that build, the "release cores" lines in STATUS.md and the notes, commit P1, `tools/pushcheck.py`. Its push and its publishing each need Guy's own word.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3200); the release: docs/status/lazpy/5-done/3100-phase-31-release-1-9-0.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p31's scripts; vars.sh is the only file with version names.
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
