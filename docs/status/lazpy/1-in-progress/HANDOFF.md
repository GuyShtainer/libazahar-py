<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-26 19:30 (main loop; v1.10.0 is public since 2026-12-26 18:06, tag on 3548fa4f, core lazpy.8, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3400: fast tests on the final code, then the merge | p34-b, caac18f9 (logs `runs/p34/fast`) | main | both branches are on main and pushed |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Merge `p34-b` (caac18f9) and `p35-tools` (f9c19b25) to main, gates, push with `runs/p34/push-main.sh`.
2. Clear the worktrees p34-a, p34-b, p34-d, p35-tools (first copy `build/testapp-sdopen.*` of p34-b to `runs/p35/apps`), /tmp/p34-review-R, /tmp/p34-review-R2, /tmp/p35-dry.4HAXRo, /tmp/p35-sums.xFafKk, and D:/lazpy/p8/p34, p34b, p34c on the PC.
3. Phase 35, release 1.11.0: scripts from runs/p32 (what to change: item 3500, lessons), texts, version; publishing needs Guy's word.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3400, 3500); the plan: docs/plans/roadmap-4.md; the release: docs/status/lazpy/5-done/3200-phase-32-faster-rewind.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p32's scripts; vars.sh is the only file with version names; raise the RAM start limit in clone-pc.sh (item 3200, lessons).
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
