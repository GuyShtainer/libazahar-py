<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-17 08:26 (main loop; main pushed, CI green)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1400 lane rel15: release tooling and CI | .claude/worktrees/rel15 | aec959503e15bca4a | brief p14-rel15 done |
| laz-1400 lane docs15: version and docs | .claude/worktrees/docs15 | a8a9235df1fc207c1 | brief p14-docs15 done |
| laz-1400 step 4c: Mac release core build | build-core/build.log (Mac lock p14-core) | main | build.exit written |

- live-remote-out/ in the repo root is not ours (another session's `live remote` output); map_check fails on it; leave it.
- Phases 12 and 13 CLOSED 2026-12-17 (1200, 1300 in 5-done, with 1108, 1111-1115). laz-500: paused (open-ended asks).

## Next steps, in order
1. Main pushed 07:35 (faaeddd, after a rewrite of the unpushed commits that took home paths out; map
   docs/commit-map-g13.tsv, old main = branch main-before-g13). CI green on bdaed16 (test-windows,
   test-windows-live). Live workflow dispatch: skip test_live_windows under route b first (runner forbids breakaway). Live workflow dispatch: skip test_live_windows under b first.
2. Release v1.5.0 (laz-1400) on Guy's word 2026-12-18: plan docs/plans/phase-14.md from the v1.4.0 route, review, run. Then CI DLL, release fixture v1.6 (`tools/mkfixture.py`, V7),
   N1 sha regen + N2 lazpy.4 bump. Pre-push recipe runs/p9/911/pre2.sh (needles on stdin); release-legal-audit first.
3. No phase is planned after 13. New work comes from laz-500 asks (Gen3D, 3DP, 3DS-MCP) or Guy.

## Waiting on Guy (only what blocks a step above)
- Release v1.5.0: Guy said yes 2026-12-18; nothing else in it waits on him unless the audit finds a legal call.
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
