<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-21 17:25 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| step 10 pre-push release_check (laz-1400) | runs/p14/pre.sh -> runs/p14/pre1, task b2hc50egd | main | `release_check rc` line |
| waiter: PC free RAM >= 2.9 GB (a peer session's WSL VM holds ~10 GB) for pc15 part 2 (laz-1400) | Mac task b51zwbmqp | main | RAM free or 3 h |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400) Step 10 rerun on the new HEAD (runs/p14/pre3; needles in the scratchpad, never in the repo: the
   bare-word needles were made precise). Expect FAIL 12 = 37 only (the accepted plan paths). When the RAM waiter fires,
   refresh runs/p14/clone/main.bundle and dispatch sonnet on docs/briefs/p14-pc15b.md (base 72292ed). The peer session
   will `wsl --terminate Ubuntu` on the PC after its last job and message us; the RAM waiter then fires.
2. After the PC lane passes: copy its fixture to runs/p14/fixture-win/v1.5.0; step 11 final pre-push on the tag
   commit, then step 12 (gated push check, push, tag, gh release, download and compare), 13, 14 per phase-14.md
   section 4. Staged files: runs/release/v1.5.0 (restaged from 30bc43f).
3. After publishing: delete main-before-g13/p14rw/p14rw2/p14rw3, write the GitHub Support purge text for Guy,
   flip the "staged" wording (README:10, STATUS:3/:10, docs/CI.md:56), PC switch, ClearCache, republish.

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
