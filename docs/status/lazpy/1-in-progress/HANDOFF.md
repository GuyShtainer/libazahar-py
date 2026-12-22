<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 07:10 (main loop; Guy said yes to the push, the PC install and the deletions; being carried out)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- (laz-1500) main: push, then the PC's shared install, then the deletions Guy approved. No agent is running.

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1500) Push main (push check and push as one gated command). Then the PC's shared install: tell its users first, wait until none has a live
   session open, switch, boot smoke. Then tell the asking peer session the install sha and the shape
   `combo [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N`, live protocol 7 (running sessions must restart). Then laz-1500 goes to 5-done.
   Also approved: delete the 11 phase 9 and 3 phase 8 worktrees with branches, and the 4 main-before-* branches (item 1500, 07:10 answers).
2. From a session that does not start in it: remove .claude/worktrees/end15 and branch end15 (merged), and drop its row (`storage_check.py --drop`).
3. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
4. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
5. Small follow-ups nobody asked for yet: RAM_PER_COPY_GB (0.6) looks low, about 0.9 GB measured (item 1510); report an open frame in the next host ABI
   (item 1500). They need a yes to become a phase.

## Waiting on Guy (only what blocks a step above)
- GitHub Support request: the text and the 5 old commit ids are ready in runs/p14/purge/ (request.txt, old-ids.txt); Guy sends it.
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 15 plan: docs/plans/phase-15.md; as-built review: docs/reviews/p15-asbuilt.md. The release: docs/status/lazpy/5-done/1400-release-v1-5-0.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Local backup branches main-before-*: never push; delete them (approved).
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
