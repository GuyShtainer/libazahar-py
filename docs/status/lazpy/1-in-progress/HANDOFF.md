<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-17 07:37 (main loop; main pushed on Guy's word)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|

- live-remote-out/ in the repo root is not ours (another session's `live remote` output); map_check fails on it; leave it.
- Phases 12 and 13 CLOSED 2026-12-17 (1200, 1300 in 5-done, with 1108, 1111-1115). laz-500: paused (open-ended asks).

## Next steps, in order
1. Main pushed 07:35 (faaeddd, after a rewrite of the unpushed commits that took home paths out; map
   docs/commit-map-g13.tsv, old main = branch main-before-g13). Push CI: test-windows red on route a (runner
   forbids breakaway) and a Py3.14 path check; fixes pushed (route b in CI, route-a tests skip, path checks). Live workflow dispatch: skip test_live_windows under b first.
2. Release v1.6 (plan D9 held it): tag + GitHub release need Guy's publish word (his push word covered main). Then CI DLL, release fixture v1.6 (`tools/mkfixture.py`, V7),
   N1 sha regen + N2 lazpy.4 bump. Pre-push recipe runs/p9/911/pre2.sh (needles on stdin); release-legal-audit first.
3. No phase is planned after 13. New work comes from laz-500 asks (Gen3D, 3DP, 3DS-MCP) or Guy.

## Waiting on Guy (only what blocks a step above)
- Tags and publishing need his word (main is pushed). Release v1.6 the same.
- The release page notes edit; ClearCache of phase 9 leftovers.
- `brew unpin openssl@3`: the permission check refused it; Guy runs it, or it stays pinned.
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 13: docs/plans/phase-13.md; item docs/status/lazpy/5-done/1300-*.md (Evidence + lessons); reports docs/reviews/p13-*.md.
- Mac core: build-core/azahar_lazpy_libretro.dylib (lazpy.4, sha 7edec3b9…). Old cores: runs/p9/core-lazpy2, runs/p9/core-lazpy3.
  runs/p9/devcore-mac is a STALE plant build: rebuild before reuse.
- PC: py route C:\lazpy\deploy-py-cd85362898 (code 7d210438a0, core 42cde0de…); live D:\lazpy\live\code\7d210438a0,
  host D:\lazpy\live\host\fd283b9f; core build tree D:\lazpy\p13f (kept for incremental rebuilds).
- Mac lock: `sh tools/maclock.sh wait <lane> [MAX_S]`. PC commands: `docs/map/runners.md`. Storage: docs/storage/ (30 GB cap).
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH (republish only in /progress or on Guy's ask).
- Rules: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
