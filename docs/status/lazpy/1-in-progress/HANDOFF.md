<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 18:01 (main loop; v1.8.0 is public since 2026-12-25 13:39, tag on 19b1225f, core lazpy.6, ABI 12, live protocol 9)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3000 lane B: call log (brief docs/briefs/p30-B.md) | worktree p30-b, runs/p30/devcore-mac-b | ae7593d2153bd397f (sonnet) | rows C1 to C5 green and red |
| laz-3000 row S1 again on a quiet Mac (runs/p30/s1q.sh, result in runs/p30/s1q/out.log) | runs/p30/s1q | main | one quiet run is judged, or 02:00 |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-3000 (plan section 4), as the agents report: merge `p30-b` into `p30` (lane A is done there); merge `p30-0037` only if the quiet row S1 says PASS; then main does step 3 (`calls=` and `calls.txt` in `emulator.py`, texts in `errors.py`, call log line in core/README.md), dev builds on Mac and PC, the level by row S1 with `tools/state_compare.py`. Then steps 4 to 6 of the plan. Guy said yes to building; the push and the release (laz-3100) need his own word each.
2. Clean-up through ClearCache, own project only. The six old phase 16 folders are gone (Guy's yes, 2026-12-25; project 11.09 GB). The Mac's release copies are gone (2026-12-25, 2.4 GB). The PC's release copies are gone too (2026-12-25, 3.9 GB). Next clean-up (phase 29 has measured): the rows of docs/storage/unused.tsv and the merged lanes p25, p25-i, p26, p26-v. Keep runs/p25/devcore-mac (lazpy.6) until row S1 is done. Keep D:/lazpy/p17/pc/fixture-v1.6.0, runs/release and the worktree `core-180` (the release core's build).
3. The curl line in tools/build-core.sh goes with the new core (lane A, part 2).
4. laz-1900: M1, saving a state on a quiet Mac, is the one open row; it is taken with row O1 of phase 30.

## Waiting on Guy (only what blocks a step above)
- Nothing now.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3000); the release: docs/status/lazpy/5-done/2700-phase-27-release-1-8-0.md; a fault in 1.8.0: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p27's scripts; vars.sh is the only file with version names.
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
