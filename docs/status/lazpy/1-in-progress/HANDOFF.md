<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 17:41 (main loop; v1.8.0 is public since 2026-12-25 13:39, tag on 19b1225f, core lazpy.6, ABI 12, live protocol 9)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3000 lane B: call log (brief docs/briefs/p30-B.md) | worktree p30-b, runs/p30/devcore-mac-b | ae7593d2153bd397f (sonnet) | rows C1 to C5 green and red |
| laz-3000 lane A part 2: kept core, curl line, lighter states (brief docs/briefs/p30-A.md) | worktree p30, runs/p30/devcore-mac | a032771b9f363858c (sonnet) | rows S1 to S4 |
| laz-2900 lane M: measurement, compare tool, Windows fixture (brief docs/briefs/p29-M.md) | worktree p29-m, runs/p29 | af215ec3ceef5724e (sonnet) | decisions (a) to (d) are given |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-2900: lane T is merged; when lane M is back: merge p29-m, close item 1904, take M1 of item 1900 from it, write decisions (a) to (d) into item 3000, close 2900. laz-3000 (plan section 4) runs beside it: the order after lane A's base is in the item. Guy said yes to building; the push and the release (laz-3100) need his own word each.
2. Clean-up through ClearCache, own project only. The six old phase 16 folders are gone (Guy's yes, 2026-12-25; project 11.09 GB). The Mac's release copies are gone (2026-12-25, 2.4 GB). The PC's release copies are gone too (2026-12-25, 3.9 GB). Next clean-up, once phase 29 has measured (it may need their dev core): .claude/worktrees/_evidence and the merged lanes p25, p25-i, p26, p26-v. Keep D:/lazpy/p17/pc/fixture-v1.6.0, runs/release and the worktree `core-180` (the release core's build).
3. The curl line in tools/build-core.sh goes with the new core (lane A, part 2).
4. laz-1900: M1, saving a state on a quiet Mac, is the one open row. laz-1904 closes with phase 29.

## Waiting on Guy (only what blocks a step above)
- Nothing now.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 1904, 2900, 3000); the release: docs/status/lazpy/5-done/2700-phase-27-release-1-8-0.md; a fault in 1.8.0: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p27's scripts; vars.sh is the only file with version names.
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
