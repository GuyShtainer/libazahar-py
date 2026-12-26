<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-26 19:04 (main loop; v1.10.0 is public since 2026-12-26 18:06, tag on 3548fa4f, core lazpy.8, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3400: lane D, the guide (sonnet) | .claude/worktrees/p34-d, branch p34-d | acbc392af1a24d2db | its report is at /tmp/libazahar-py-p34-d-report.md |
| laz-3400: rows B6 and B7 on the released core | runs/p34/live2.sh, cli-live.log, out/go-released.log; the test is not committed yet on p34-b | main | both logs are read |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. B6 and B7 read: commit `test_p34_cli_live.py` on p34-b, delete `runs/p34/seed`, `work` and `play.3dsx`, write the numbers in the item.
2. Lane D reports: check its gate, hours row, join p34-b and p34-d; its sentence on fixed ids waits for B6.
3. The PC job (item 3400, notes; PC rules: docs/map/runners.md, "On the Windows PC"), one opus as-built review, fixes, one merge to main. Then phase 35, release 1.11.0; publishing needs Guy's word.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3400); the plan: docs/plans/roadmap-4.md; the release: docs/status/lazpy/5-done/3200-phase-32-faster-rewind.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p32's scripts; vars.sh is the only file with version names; raise the RAM start limit in clone-pc.sh (item 3200, lessons).
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
