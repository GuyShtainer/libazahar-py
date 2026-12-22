<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 03:12 (main loop; v1.5.0 is published, phase 15 and its review fixes are merged on local main)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| helper proof for the no-compiler route (laz-1400), runs/p14/pc15b/job6, output mic6.out beside it | PC, lock D:/lazpy/p8/pc.lock | main | prints three result lines |
| phase 15 live tests on the PC emulator plus the memory number (laz-1500, laz-1510), runs/p15/pc15/job3, output emu3.out beside it | PC, same lock | main | prints pytest rc and the holder/worker line |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400 step 13) macOS rerun: done 01:48, 0 failed. If the save-state leak check fails again later, find the cause; do not raise the limit.
2. (laz-1400 step 13) PC fresh clone at v1.5.0: done 03:03, 1253 passed, 3 failed for a missing compiled helper (a gap in our check, see the item).
   Read mic6.out (expect 3 failed, 3 skipped, 3 failed), then merge branch end15 into main. 3DP's hold is lifted.
3. (laz-1400) Close: delete main-before-g13/p14rw/p14rw2/p14rw3 (their old ids are checked), ClearCache for own data (runs/p14 scratch, PC D:\lazpy\p14; the old phase 8
   and 9 worktrees wait for Guy), republish the page, move laz-1400 to 5-done.
4. (laz-1500, laz-1510) All fixes merged (14c62ca), live tests on the Mac 341 passed, no-emulator tests on the PC 255 passed. Left: the emulator tests on
   the PC (docs/briefs/p15-pc15.md steps 1, 2 and 3; the main loop runs them in the clone D:/lazpy/p14/clone/out/repo, branch p15b; count copies first, two
   in all) and the commit number for COMMIT_PER_SESSION_GB. Then remove .claude/worktrees/end15 (this session's shell sits in it).
   Pushing phase 15 and its PC install need Guy's word.
5. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.

## Waiting on Guy (only what blocks a step above)
- GitHub Support request: the text and the 5 old commit ids are ready in runs/p14/purge/ (request.txt, old-ids.txt); Guy sends it.
- (night) May the 11 phase 9 and 3 phase 8 worktrees and their branches go (about 0.9 GB)? The storage map calls the phase 9 ones merged in
  content and says "Guy says delete"; the phase 8 ones hold 1 to 3 uncommitted files each. Recommended: yes, after a look at those files.
- (night) Push phase 15 to GitHub, and put it on the PC's shared install, once its review is done? Recommended: yes to both.
- Older, not blocking: brew unpin openssl@3 (after the
  release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Item: docs/status/lazpy/1-in-progress/1400-release-v1-5-0.md (every step's Evidence). Plan: docs/plans/phase-14.md
  (section 4 steps, 6 pins, 7 legal, 9 tests). Review: docs/reviews/p14-review.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Local backup branches main-before-*: never push; deleted at the close (step 3).
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
