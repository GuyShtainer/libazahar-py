<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 19:11 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| Nothing (laz-500 stays open for asks) | - | main | - |

v1.6.0 is public (2026-12-24 18:03) and its release is closed. No lane is open.

## Next steps, in order
1. No work is planned. Ask Guy what is next, or take an ask from Gen3D or 3DPlatinum into item laz-500.
2. Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
Not granted: switching the PC's shared install (Guy 2026-12-24: leave it), deleting remote branches, a push for new work. No PC restart before asking 3DS-MCP.

## Waiting on Guy (only what blocks a step above)
- Nothing blocks.
Ask later: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- The release's record: docs/status/lazpy/5-done/1700-release-v1-6-0.md. Its scripts for the next one: runs/p17 (push.sh, pre.sh, stage.sh, publish.sh, pc13/).
- State fixtures for the next release: runs/release-fixtures (Mac), D:/lazpy/p8/p17pre/fix (PC), v1.6.0 in both.
- live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
