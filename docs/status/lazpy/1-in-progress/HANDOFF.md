<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-26 18:44 (main loop; v1.10.0 is public since 2026-12-26 18:06, tag on 3548fa4f, core lazpy.8, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3400: lane A, `Emulator.do` and `run --steps` (sonnet) | .claude/worktrees/p34-a, branch p34-a | a11b2c108d3a76ffc | its report is at /tmp/libazahar-py-p34-a-report.md |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Lane A reports: check its gate lines and that they ran on core lazpy.8 (sha256 694e04be), add its hours row.
2. Lane B (sonnet, `runs/p34/brief-B.md`): worktree p34-b from p34-a, a storage row, dispatch. Then lane D the same way (`runs/p34/brief-D.md`, p34-d from p34-b).
3. Main's row B6 (step 0's recipe through the new id option), the PC job, one opus as-built review, fixes, one merge to main. Then phase 35, release 1.11.0; publishing needs Guy's word.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3400); the plan: docs/plans/roadmap-4.md; the release: docs/status/lazpy/5-done/3200-phase-32-faster-rewind.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p32's scripts; vars.sh is the only file with version names; raise the RAM start limit in clone-pc.sh (item 3200, lessons).
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
