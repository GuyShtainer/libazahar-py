<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 04:16 (main loop; v1.5.0 is published and closed; phase 15 is merged on local main, its last full test run is going)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| fast suite on the final phase 15 tree b9d6fe7 (laz-1510), output runs/p15/fast-final2.out in the end15 worktree | Mac | main | prints a passed line, about 04:35 |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1510) Read the suite's result FIRST; then, as a separate command, merge end15 (b9d6fe7, tests only) into main, add the result to the item, move
   laz-1510 to 5-done.
2. (laz-1500) Every exit gate line is met except the last: the asking peer session needs the install sha, and the PC install waits for Guy. Move it to
   3-waiting-on-guy. The step's shape: `combo [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N`, live protocol 7.
3. Remove .claude/worktrees/end15 and its branch last (this session's shell sits in it), and drop its storage row; then republish the page.
4. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
5. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.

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
