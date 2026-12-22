<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 02:06 (main loop; v1.5.0 is published, phase 15 is merged on local main, review fixes being built)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| the review's 8 fixes (laz-1500, laz-1510), brief docs/briefs/p15-fix15.md | .claude/worktrees/fix15 | ab5a7bb48ed711235 | hands back |
| older live tests on the merged tree (laz-1500), log runs/p15/livereg.log in .claude/worktrees/end15 | Mac lock | main | the log has its last line |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400 step 13) macOS rerun: done 01:48, 0 failed. If the save-state leak check fails again later, find the cause; do not raise the limit.
2. (laz-1400 step 13) PC no-compiler clone from GitHub at v1.5.0: script `runs/p14/pc15b/job5/clone5.sh`, sent up with `runs/p8/bin/pc` to sub-folder j5 of pc15b, after the
   smoke. The PC's other user gives a gap of about 25 minutes
   between 03:00 and 05:00 and says when it starts; send it one line when the suite is done, so it lifts its hold.
3. (laz-1400) Close: delete main-before-g13/p14rw/p14rw2/p14rw3 (their old ids are checked), ClearCache for own data (runs/p14 scratch, PC D:\lazpy\p14; the old phase 8
   and 9 worktrees wait for Guy), republish the page, move laz-1400 to 5-done.
4. (laz-1500, laz-1510) All three lanes are merged (37ef250): fast suite and test 7 pass. The as-built review said ship with changes
   (docs/reviews/p15-asbuilt.md); fix15 builds them, then merge, fast suite, test 7 and the live tests again. Then the PC lane (docs/briefs/p15-pc15.md, sonnet), after step 2 and when the PC's graphics card has room; then remove
   .claude/worktrees/end15 (this session's shell sits in it). Pushing phase 15 and its PC install need Guy's word.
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
- Local backup branches main-before-g13 and main-before-p14rw: never push; delete after publishing.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
