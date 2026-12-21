<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-21 15:25 (main loop; release v1.5.0, steps 6-7 on the PC)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| lane pc15: PC build gate, fixtures, phase 13 E2E, v1.5.0 Windows fixture, runner simulation (laz-1400 steps 6, 7) | PC D:\lazpy\p14\pc15, brief docs/briefs/p14-pc15.md, base e50429b | a36ae4481340121dc (sonnet) | report /tmp/libazahar-py-pc15-report.md |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400) Step 5 Mac gates on build-core/azahar_lazpy_libretro.dylib once the Mac load is under 10 (34 at 15:25;
   another session's VM). Commands in docs/plans/phase-14.md row 5.
2. When pc15 hands back: copy its report to docs/reviews/p14-pc15-report.md, apply any fix.patch (tests/workflows only).
3. Step 8 stage (mkrelease.sh, attested core in runs/p14/attested, host zips in runs/p14/host-win, host-mac), then 9a/9b/9c,
   10, 11 legal assets half, 12 publish, 13, 14 per phase-14.md section 4. Part 2 brief of pc15 (9b) after step 8.
   Delete main-before-p14rw2 with the other backup branches after publishing.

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
