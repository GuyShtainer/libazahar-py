<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-21 14:03 (main loop; release v1.5.0 resumed 12-21 13:53)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| fast suite on the notices + clone_check fix (laz-1400) | Mac, runs/p14/main/fast-notices.log, waiter task betigl2xj | main | .sum written |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400) Uncommitted on main: tools/mknotices.py (our lazpy_debug notice row + N1/N2 lines from the patches), NOTICES.md
   regenerated (step 4d done on the Mac core), test_clone_check Windows skip + allowed-skips/fast.txt, and the crash-report fix
   (proc_helpers.CRASH_SIGNAL = SIGUSR2 in fakeworker, test_client, test_live_errors). Gate: fast suite green AND no new
   ~/Library/Logs/DiagnosticReports/Python-*.ips during it; run test_live_errors live too. Commit, push check, push.
2. Crash causes the peer session relayed from Guy (laz-1400 Evidence 12-21): C exit-time segfault of an orphaned worker (make the worker
   leave with os._exit once a core is loaded), D dynarmic mach-handler mutex at teardown, E patch 0020 hook reading code
   through Read32OrNullopt into GPU MMIO (read only plain memory pages). C is host/Python; D and E are core patches = a new
   core revision (lazpy.5) before the release cores are built. Reply to the peer session when both parts are done.
3. Rerun core-win64 (workflow_dispatch) after the push; then 4a attestation, host-bin zips, plan steps 5-14 (phase-14.md).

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
