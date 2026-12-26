<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-26 18:07 (main loop; v1.10.0 is public since 2026-12-26 18:06, tag on 3548fa4f, core lazpy.8, ABI 13, live protocol 10)

## Running now
Nothing.

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Clean-up after 1.10.0, through the ClearCache skill, this project only: the rows of `docs/storage/in-use.tsv` that end with "1.10.0 is public". Keep what the next release needs: `runs/p32` (its scripts), rel32, `runs/release`, `runs/release-fixtures`, and the old cores named in `runs/p32/vars.sh` (in runs/p9, p16, p25, p30).
   On the PC the finished lanes: D:/lazpy/p8/p30-o1, p30-stoplook, p30-states, C:/lazpy/w/p30, C:/lazpy/w/p31, D:/lazpy/p32/clone and pay. Keep there D:/lazpy/p17/pc/fixture-v1.6.0 and D:/lazpy/p32/fixture-v1.9.0, and copy the v1.10.0 fixture out of the PC job's folder first.
2. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
3. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900); the release: docs/status/lazpy/5-done/3200-phase-32-faster-rewind.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p32's scripts; vars.sh is the only file with version names; raise the RAM start limit in clone-pc.sh (item 3200, lessons).
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
