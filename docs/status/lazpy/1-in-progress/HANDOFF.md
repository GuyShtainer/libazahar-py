<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 03:30 (main loop; v1.5.0 is published, phase 15 is merged on local main and passes on the Mac and PC emulators)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| one live session's memory on the PC, then the live tests under the same sampler (laz-1510), runs/p15/pc15/job4, output meas4.out beside it | PC, same lock | main | prints "== per process" |
| ClearCache of the rebuildable parts of runs/p14 (laz-1400; list in docs/storage/unused.tsv) | Mac | main | prints the freed size; then drop the rows |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1510) Read meas4.out: live peak = holder + worker of one session. Set COMMIT_PER_SESSION_GB (python/libazahar/_live_win.py:22) to the larger of it and
   0.8, with its comment; fix the texts and tests that say 0.6 or 2.6 for commit (test_live_spawn_win.py, USING.md section on the memory check); touched
   tests, fast suite, merge. If a live worker reaches 1.8 GB, find which test or option does it and write it in USING.md.
2. (laz-1400) Close: drop the deleted rows from docs/storage/unused.tsv, PC D:\lazpy\p14 and D:\lazpy\p15 (after step 1; they hold the clone it uses),
   republish the page, move laz-1400 to 5-done.
3. (laz-1500, laz-1510) Exit gate of docs/plans/phase-15.md, then move both to 5-done. Pushing and the PC install need Guy's word. Remove
   .claude/worktrees/end15 last (this session's shell sits in it).
4. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
5. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.

## Waiting on Guy (only what blocks a step above)
- GitHub Support request: the text and the 5 old commit ids are ready in runs/p14/purge/ (request.txt, old-ids.txt); Guy sends it.
- (night) May the 11 phase 9 and 3 phase 8 worktrees and their branches go (about 0.9 GB)? The storage map calls the phase 9 ones merged in
  content and says "Guy says delete"; the phase 8 ones hold 1 to 3 uncommitted files each. Recommended: yes, after a look at those files.
- (night) Push phase 15 to GitHub, and put it on the PC's shared install, once its review is done? Recommended: yes to both.
- (night) May the four local main-before-* backup branches go? Their old ids are checked. Recommended: yes.
- Older, not blocking: brew unpin openssl@3 (after the
  release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Item: docs/status/lazpy/1-in-progress/1400-release-v1-5-0.md (every step's Evidence). Plan: docs/plans/phase-14.md
  (section 4 steps, 6 pins, 7 legal, 9 tests). Review: docs/reviews/p14-review.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Local backup branches main-before-*: never push; they wait for Guy's word.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
