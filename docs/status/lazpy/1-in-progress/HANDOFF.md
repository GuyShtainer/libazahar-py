<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 14:10 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Item | Where | Agent id | Stops when |
|---|---|---|---|---|
| Release v1.6.0, order table steps 1 to 3 | laz-1700 | main checkout, runs/p17 | main | the source audit says SHIPPABLE and P1 is pushed |
| Source audit | laz-1700 | runs/reviews/release-legal-audit-v1.6.0-source.md | a89ef22a338c625f5 | report written |
| Review of the release plan | laz-1700 | docs/reviews/p17-review.md | aac53a2888ddaf584 | report written |
| Docs lane docs16 | laz-1700 | .claude/worktrees/docs16 | aba11013de175321a | gate lines in /tmp/libazahar-py-docs16-report.md |

Cores lazpy.5: Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll, also on the PC's shared install.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Release v1.6.0 by docs/plans/phase-17.md section 3 (steps: docs/plans/phase-14.md section 4). Guy's word is in item 1700: audit first, then push main and publish; an audit problem stops the work and goes to Guy.
2. Gen3D isn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
3. On the PC leave D:/lazpy/build/rosalina-mcp and D:/lazpy/tools alone (3DS-MCP builds there), and do not restart it before asking that session.
Granted: libazahar-py main and release v1.6.0, only after the audit. Not granted: the PC's shared install on the release build.
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
Nothing blocks. Ask later: move the PC's shared install to the v1.6.0 build; why Windows Explorer on the PC grew to 52.8 GB
twice in two days; brew unpin openssl@3 (only after the release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Release: docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md, docs/plans/phase-17.md; credits: docs/status/lazpy/1-in-progress/1660-amiitool-notice.md. Phase 16: docs/status/lazpy/5-done/1600-phase-16-guest-devices.md; Linux: docs/status/lazpy/5-done/1650-linux.md.
- The way back on the PC's shared install: item 1600, evidence of 2026-12-23 11:04.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
