<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 10:48 (main loop; phase 15 is closed, CI green on e972b7d; nothing is in progress)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- Nothing. No agent is running.
- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. When Guy says go: laz-530 (docs/status/lazpy/4-not-started/530-new-sd-file-after-restore.md). First re-test on v1.5.0 with core lazpy.4
   whether a guest can open a new SD file after a state restore; only if it fails, find the cause and plan the fix.
2. Before any further switch of the PC's shared install, tell its users first: a peer session has live sessions open there. On GitHub, judge
   test-windows-live by its RESULT line, not its colour. Main has local records commits not pushed yet: they go with the next push Guy grants.
3. From a session that does not start in it: remove .claude/worktrees/end15 and branch end15 (merged), and drop its row (`storage_check.py --drop`).
4. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
5. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
6. Small follow-ups nobody asked for yet: RAM_PER_COPY_GB (0.6) looks low, about 0.9 GB measured (item 1510); report an open frame in the next host ABI
   (docs/status/lazpy/5-done/1500-live-combined-hold.md); make the live CI run red on "NOT A PASS". They need a yes to become a phase.

## Waiting on Guy (only what blocks a step above)
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 15 plan: docs/plans/phase-15.md; as-built review: docs/reviews/p15-asbuilt.md. The release: docs/status/lazpy/5-done/1400-release-v1-5-0.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
