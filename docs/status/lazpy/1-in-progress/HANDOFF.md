<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-21 23:18 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| 9b fresh-clone check on the PC, rerun after the GPU driver restart (runs/p14/pc15b/job/clone3.sh, bundle 61c4a35, memory guard) (laz-1400) | Mac task bfr6woajh | main | `clone_check rc` line in runs/p14/pc15b/clone3.out |
| Plan for phase 15: one live step holding touch + C-stick + keys, and the live end bug (brief docs/briefs/p15-plan.md) (laz-1500) | read-only, writes /tmp/libazahar-py-phase-15.md | adf95da77341b0e6d (opus) | its plan is copied to docs/plans/phase-15.md; one opus review next; no build before v1.5.0 is out |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400) Read runs/p14/pc15b/clone3.out (9b: clone ok, pytest summary, skips_check --list w7, guard.log). A fix
   only in tests/workflows; then step 4 cleanup on the PC (D:\lazpy\p14\pc15\repo\build, the clone's build output).
2. Final: commit records, restage from that final HEAD (mkrelease; only build-files + SHA256SUMS may differ), final
   pre-push (`sh runs/p14/pre.sh runs/p14/pre4 < <scratchpad>/needles.txt`; expect FAIL 12 = 37 only), then step 12
   (gated push check, push, P2 test-windows green, tag, gh release, download + compare), 13, 14 (phase-14.md section 4).
3. After publishing: delete main-before-g13/p14rw/p14rw2/p14rw3, write the GitHub Support purge text for Guy, flip
   "staged" wording (README:10, STATUS:3/:10, docs/CI.md:56), PC switch + tell 3DS-MCP/3DP/Gen3D, ClearCache, republish.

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
