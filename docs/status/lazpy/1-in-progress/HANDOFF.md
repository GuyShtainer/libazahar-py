<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 13:49 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
Nothing. Phase 16 is closed; local main is ahead of GitHub's main (e972b7d) by all of it.

Cores lazpy.5: Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll, also on the PC's shared install.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Only on Guy's yes: push main, then the next release. Its list: item 1660, last evidence line. Before it: the whole legal audit (the last one covered 4bc88af), docs/reviews/p16-ip-report.md, the release steps in docs/map/runners.md. Do not publish the camnfc and uds app files (an absolute build path is inside). tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line.
2. Gen3D isn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
3. On the PC leave D:/lazpy/build/rosalina-mcp and D:/lazpy/tools alone (3DS-MCP builds there), and do not restart it before asking that session.
No push to main and no release is granted. The `linux-ci` grant is used up in purpose: its run is green (4 of 5 pushes).
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
- Push phase 16 to GitHub's main and publish the next release? (item 1660)
Open, not blocking: why Windows Explorer on the PC grew to 52.8 GB twice in two days; brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Release leftovers: docs/status/lazpy/3-waiting-on-guy/1660-amiitool-notice.md. Phase 16: docs/status/lazpy/5-done/1600-phase-16-guest-devices.md; Linux: docs/status/lazpy/5-done/1650-linux.md.
- The way back on the PC's shared install: item 1600, evidence of 2026-12-23 11:04.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
