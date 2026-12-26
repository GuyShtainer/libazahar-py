<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-26 19:25 (main loop; v1.10.0 is public since 2026-12-26 18:06, tag on 3548fa4f, core lazpy.8, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3400: re-check of the review fixes | p34-b, 0e4c0b98 | a9eb92fb0658a30b5 | `runs/p34/review2.md` is written |
| laz-3500: release tools carry 1.10.0's core | p35-tools | aa6d706c3f3873037 | `runs/p35/report-tools.md` is written |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. One opus re-check of the fixes (brief `runs/p34/brief-R2.md`, report `runs/p34/review2.md`), because the review had blockers; fix what it finds.
2. One merge of `p34-b` to main, gates, push; clear the p34 worktrees and D:/lazpy/p8/p34, p34b, p34c on the PC.
3. Phase 35, release 1.11.0; publishing needs Guy's word.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3400); the plan: docs/plans/roadmap-4.md; the release: docs/status/lazpy/5-done/3200-phase-32-faster-rewind.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p32's scripts; vars.sh is the only file with version names; raise the RAM start limit in clone-pc.sh (item 3200, lessons).
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
