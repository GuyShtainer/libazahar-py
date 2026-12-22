<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 04:26 (main loop; v1.5.0 is published and closed; phase 15 is done on local main, not pushed)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
Nothing of this project is running, on the Mac or the PC.

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1500) When Guy says yes: push main (run the push check and the push as one gated command), put main on the PC's shared install, tell its users first,
   then tell the asking peer session the install sha and the shape: `combo [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N`, live protocol 7 (running
   sessions must restart). Then laz-1500 goes to 5-done.
2. From a session that does not start in it: remove .claude/worktrees/end15 and branch end15 (merged), and drop its row (`storage_check.py --drop`).
3. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
4. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
5. Small follow-ups nobody asked for yet: RAM_PER_COPY_GB (0.6) looks low, about 0.9 GB measured (item 1510); report an open frame in the next host ABI
   (item 1500). They need a yes to become a phase.

## Waiting on Guy (only what blocks a step above)
- GitHub Support request: the text and the 5 old commit ids are ready in runs/p14/purge/ (request.txt, old-ids.txt); Guy sends it.
- (night) May the 11 phase 9 and 3 phase 8 worktrees and their branches go (about 0.9 GB)? The storage map calls the phase 9 ones merged in
  content and says "Guy says delete"; the phase 8 ones hold 1 to 3 uncommitted files each. Recommended: yes, after a look at those files.
- (night) Push phase 15 to GitHub, and put it on the PC's shared install? It is reviewed and passes on both
  machines. Recommended: yes to both.
- (night) May the four local main-before-* backup branches go? Their old ids are checked. Recommended: yes.
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 15 plan: docs/plans/phase-15.md; as-built review: docs/reviews/p15-asbuilt.md. The release: docs/status/lazpy/5-done/1400-release-v1-5-0.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Local backup branches main-before-*: never push; they wait for Guy's word.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
