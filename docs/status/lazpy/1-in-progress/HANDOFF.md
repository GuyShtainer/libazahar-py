<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 07:17 (main loop; phase 15 is pushed, on the PC and closed; nothing is in progress)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- Nothing. No agent is running.
- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Read the two CI runs on a485474 (test-windows 50978756211, test-windows-live 50978755907). CI-only fixes may be pushed without asking.
   A peer session will report on the combined step and on loading its saved states on the new PC install; act on what it finds (ids and rollback
   files: docs/status/lazpy/5-done/1500-live-combined-hold.md, 07:14).
2. From a session that does not start in it: remove .claude/worktrees/end15 and branch end15 (merged), and drop its row (`storage_check.py --drop`).
3. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
4. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
5. Small follow-ups nobody asked for yet: RAM_PER_COPY_GB (0.6) looks low, about 0.9 GB measured (item 1510); report an open frame in the next host ABI
   (docs/status/lazpy/5-done/1500-live-combined-hold.md). They need a yes to become a phase.

## Waiting on Guy (only what blocks a step above)
- GitHub Support request: the text and the 5 old commit ids are ready in runs/p14/purge/ (request.txt, old-ids.txt); Guy sends it.
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 15 plan: docs/plans/phase-15.md; as-built review: docs/reviews/p15-asbuilt.md. The release: docs/status/lazpy/5-done/1400-release-v1-5-0.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
