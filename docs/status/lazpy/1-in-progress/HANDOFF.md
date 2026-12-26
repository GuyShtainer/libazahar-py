<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-26 12:27 (main loop; v1.9.0 is public since 2026-12-26 09:31, tag on 4d21ffb9, core lazpy.7, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Clean-up through ClearCache, own project only: the 18 unused paths are gone (2026-12-26). Next: the merged lanes p25, p25-i, p26, p26-v and p30-c, still in in-use.tsv; the tool copies upstream texts through a lane's `dl` link into .claude/worktrees/_evidence, so delete that folder again after it. Keep core-180, rel31, p30s, runs/release, runs/p25/devcore-mac, runs/p30/core-lazpy6 and D:/lazpy/p17/pc/fixture-v1.6.0. On the PC also D:/lazpy/p8/p30-o1, p30-stoplook, p30-states, C:/lazpy/w/p30 (after the next version's cores are built) and C:/lazpy/w/p31/runs/o1. Copy C:/lazpy/w/p31/runs/release-fixtures/v1.9.0 out before that folder goes.
2. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
3. The next version (laz-2590): faster rewind; row S1 passed on 2026-12-26 (over 50 % faster saves). Open its item and plan with a test plan (level 1 or 3 is settled there), one opus review, merge `p30-states` (35279b2a), new cores, all release tests. Its push and its publishing each need Guy's own word.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900); the release: docs/status/lazpy/5-done/3100-phase-31-release-1-9-0.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p31's scripts; vars.sh is the only file with version names.
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
