<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-21 14:03 (main loop; release v1.5.0 resumed 12-21 13:53)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| CI on cb086a7: test-windows 50804024089, test-windows-live 50804023358, core-win64 50804069219 (laz-1400 steps 3m/4a) | GitHub, waiter task b0l2ett0i | main | all three finish |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400) 4a: when core-win64 is green, `gh run download 50804069219 -n core-win64 -D runs/p14/attested`, verify the
   attestation, read gate_f2.txt, compare build.inputs. Then lane pc15 (steps 6, 7, 9b) on the PC.
2. Step 5 Mac gates once the Mac load is under 10 (another session's VM held it at 70-140 on 12-21 14:49).
3. Steps 8-14 per docs/plans/phase-14.md section 4. Delete main-before-p14rw2 with the other backup branches after publishing.

## Waiting on Guy (only what blocks a step above)
- Nothing blocks the release: publishing, the PC switch and CI-only fix pushes are approved (laz-1400 Evidence).
- Older, not blocking: laz-845 N5; GitHub Support purge of pre-rewrite commits; brew unpin openssl@3 (after the
  release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Item: docs/status/lazpy/1-in-progress/1400-release-v1-5-0.md (every step's Evidence). Plan: docs/plans/phase-14.md
  (section 4 steps, 6 pins, 7 legal, 9 tests). Review: docs/reviews/p14-review.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Local backup branches main-before-g13 and main-before-p14rw: never push; delete after publishing.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
