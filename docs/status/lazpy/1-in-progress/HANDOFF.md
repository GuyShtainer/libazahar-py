<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-21 16:42 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| waiter: PC free RAM >= 2.9 GB (a peer session's WSL VM holds ~10 GB) for pc15 part 2 (laz-1400) | Mac task b51zwbmqp | main | RAM free or 3 h |
| 9a Mac fresh clone + 9c runner simulation (laz-1400) | runs/p14/clone/mac.sh, task b1pdef9fj, Mac lock p14-clone | main | runs/p14/clone/mac.out, sim.out |
| step 11 assets legal audit (laz-1400) | runs/p14/audit-brief-v1.5.0.md | a9414793f7ba0e3c6 (opus) | runs/reviews/release-legal-audit-v1.5.0.md |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400) Read 9a/9c (mac.out: `clone_check rc 0`; sim.out: 0 failed). Then step 10: `printf needles | sh runs/p14/pre.sh runs/p14/pre1`.
   When the RAM waiter fires, dispatch sonnet on docs/briefs/p14-pc15b.md. The peer session will `wsl --terminate Ubuntu` on the PC after its last job and message us; the RAM waiter then fires.
2. pc15 resume (report docs/reviews/p14-pc15-report.md): steps 3-4 once PC RAM is free; send the lane a fresh brief part
   or resume it; step 4 script still to write. Apply any fix.patch (tests/workflows only).
3. Step 8 staged (runs/release/v1.5.0, 14 files); then 9a/9b/9c,
   10, 11 legal assets half, 12 publish, 13, 14 per phase-14.md section 4. Part 2 brief of pc15 (9b) after step 8.
   Delete main-before-p14rw2 with the other backup branches after publishing.

## Waiting on Guy (only what blocks a step above)
- Nothing blocks the release: publishing, the PC switch and CI-only fix pushes are approved (laz-1400 Evidence).
- Older, not blocking: GitHub Support purge of pre-rewrite commits (after the release: main writes the text, Guy sends it); brew unpin openssl@3 (after the
  release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Item: docs/status/lazpy/1-in-progress/1400-release-v1-5-0.md (every step's Evidence). Plan: docs/plans/phase-14.md
  (section 4 steps, 6 pins, 7 legal, 9 tests). Review: docs/reviews/p14-review.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Local backup branches main-before-g13 and main-before-p14rw: never push; delete after publishing.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
