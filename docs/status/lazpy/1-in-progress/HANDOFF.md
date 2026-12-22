<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 02:44 (main loop; v1.5.0 is published, phase 15 and its review fixes are merged on local main)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| all live tests again on merged main 14c62ca (laz-1500; 340 passed on f7017ad), log runs/p15/livereg.log in .claude/worktrees/end15 | Mac lock | main | the log has its last line |
| v1.5.0 fresh-clone check (laz-1400), log runs/p14/pc15b/clone5.out | PC, lock D:/lazpy/p8/pc.lock | main | prints clone_check rc |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400 step 13) macOS rerun: done 01:48, 0 failed. If the save-state leak check fails again later, find the cause; do not raise the limit.
2. (laz-1400 step 13) PC fresh clone at v1.5.0 started 02:22 in 3DP's quiet window. When it ends, send 3DP (BW2-3DS) one line at once so it lifts its hold,
   then write the result in the item.
3. (laz-1400) Close: delete main-before-g13/p14rw/p14rw2/p14rw3 (their old ids are checked), ClearCache for own data (runs/p14 scratch, PC D:\lazpy\p14; the old phase 8
   and 9 worktrees wait for Guy), republish the page, move laz-1400 to 5-done.
4. (laz-1500, laz-1510) All fixes merged (14c62ca), the opus re-check is answered. When the v1.5.0 check ends: run win2.sh from runs/p15/pc15/job2 with the PC helper runs/p8/bin/pc, remote folder D:/lazpy/p15/j2
   (no emulator; uses the finished clone in D:/lazpy/p14). Then the PC lane (docs/briefs/p15-pc15.md, sonnet; at most two emulator copies in all on the
   PC), then remove .claude/worktrees/end15 (this session's shell sits in it). Pushing phase 15 and its PC install need Guy's word.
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
