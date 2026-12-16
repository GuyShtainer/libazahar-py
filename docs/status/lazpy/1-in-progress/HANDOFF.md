<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-17 01:07 (main loop; NIGHT MODE since 22:50; Guy: no SlowStop for this session, "finish overnight")

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|

- live-remote-out/ in the repo root is not ours (another session's `live remote` output); map_check fails on it; leave it.
- Phases 12 and 13 CLOSED 2026-12-17 (1200, 1300 in 5-done, with 1108, 1111-1115). laz-500: paused (open-ended asks).

## Next steps, in order
1. Morning: Guy keeps or flips the night decisions below; if he keeps the example, merge branch p13-ex (054ebe0) into
   main (fast tier + `tests/python/test_debug_break_live.py` on main), then remove .claude/worktrees/p13-ex and runs/p13/ex.
2. Release v1.6 (plan D9 held it): needs Guy's push word. Then CI DLL, release fixture v1.6 (`tools/mkfixture.py`, V7),
   N1 sha regen + N2 lazpy.4 bump. Pre-push recipe runs/p9/911/pre2.sh (needles on stdin); release-legal-audit first.
3. No phase is planned after 13. New work comes from laz-500 asks (Gen3D, 3DP, 3DS-MCP) or Guy.

## Waiting on Guy (only what blocks a step above)
- Pushes: main, tags and publishing need his word. Local commits after 6e9aaec are unpushed. Release v1.6 the same.
- The release page notes edit; ClearCache of phase 9 leftovers.
- `brew unpin openssl@3`: the permission check refused it; Guy runs it, or it stays pinned.
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier.
- NIGHT DECISION 2026-12-17 00:53: examples for the debug API (E2 left it open) | took: add one example, examples/debug_break.py (recommended) | others: no example | switch costs: delete branch p13-ex (unmerged) | work: branch p13-ex 054ebe0 (green), report docs/reviews/p13-ex-report.md
- NIGHT DECISION 2026-12-16 22:58: rebuild the Mac core and redeploy the dev core to the PC after fix F | took: yes, on Guy's "Redeploy dev core to PC" + "finish overnight" | others: wait for morning | switch costs: restore C:\lazpy\STAMP.before-p13f.json and rebuild the pre-F core at 5217693 (~50 min Mac); PC live back to code 1b6337f589 | work: M2 00:06, M3+M4 01:03 (docs/reviews/p13-m34-report.md)
- NIGHT DECISION 2026-12-16 22:58: exact-watch cost: took the full exact route (cost measured, not gated: Mac 1.08x-1.38x, PC 1.82x-2.10x) | others: attribution-only fallback (written in docs/briefs/p13-f.md) | switch costs: one F2-like core lane + rebuild, ~2 h | work: c1830d8
- Older night decisions to keep or flip: 1300 Evidence lines 02:20 (H beside C2b), 00:46/03:38 (exit 6b narrowed), 03:47 (P/LV/E plan gaps).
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
