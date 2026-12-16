<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-16 22:28 (main loop; Guy: "Continue work on libazahar-py", night flag expired)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1300 F3: PC x64 proof (r5 build, PC e2e, atomic RED, PC cost, fixtures) | PC D:\lazpy\p13f + runs/p13/f3 | ad32c028129b4c528 (sonnet) | report /tmp/libazahar-py-p13-f3-report.md |
| laz-1300 M2 Mac core rebuild after F, gates, phase 12+13 E2E, main fast suite | main, runs/p13/fb/m2.sh | main (bg) | runs/p13/fb/sum has an end line; tests/data/p13-golden.json is deleted in the tree until its e2e13 writes it (backup runs/p13/main/golden/p13-golden.before.json) |

- live-remote-out/ in the repo root is not ours (another session's `live remote` output); map_check fails on it; leave it.
- laz-1100, 1110, 1000, 1006, 900, 909: DONE. laz-500: paused.

## Next steps, in order
1. H, P, LV, E MERGED (main dbe1c17; E reports docs/reviews/p13-e1/e2-report.md). R: no blocker (S1-S3).
   F brief docs/briefs/p13-f.md: F1+F2 run; then merge F1, resume F2 (SendMessage), merge F2, F3 PC proof, M2 Mac core rebuild, M3 PC py redeploy, M4 D3 (3DP told first).
   Then: F fixes R's findings (opus re-check only on a blocker); D1-D3 (plan Rev 1.1),
   incl. the phase 13 PC live restage (3DP told first; it now runs phase 12, protocol 5).
2. PC py route is on the dev core (deploy-py-c543b6abc2): any Mac build-core rebuild before release needs a py redeploy
   (toolkit docs/pc-worker/lanes/SR.md last entry has the recipe).
3. State of phase 13: C1, C2a, C2b, B, H merged (H = 300972e, evidence in item 1300). Mac core build-core lazpy.4;
   PC dev DLL D:\lazpy\p13\tree\build-dev-r4\azahar_lazpy_dev.dll; ABI 10 host DLL built on the PC in D:\lazpy\p8\p13-hpc.
4. Phase 12 close: Mac full suite + E2E at load < 10 (after the lanes, Mac lock); the PC live restage is DONE (22:06, 1200 Evidence);
   close 1113, 1114, 1200. PC: ended session folder D:\lazpy\live\sessions\p12stg left (ours). PC scratch to clear at phase 13 end (Guy said yes 22:53): D:\lazpy\p8\p12-d2, p12-d2-c4,
   p12-pc2, p12-d2b, p13-l0pc, p13-b, p13-bfx, p13-hpc (+ E's D:\lazpy\p8\p13-e, p13-e-peek, D:\lazpy\p13\e once phase 13 closes).
   PC ship dirs need core/options-lazpy.txt + host/options-default.txt (E2 finding).
5. 3DS-MCP has one pyjob queued (guest socket probe) refused by the PC stamp mismatch: it runs once the PC py deploy
   matches (tools/pc/deploy_py.py, Guy's word) or from a v1.4.0 checkout (untested).

## Waiting on Guy (only what blocks a step above)
- The release page notes edit; ClearCache of phase 9 leftovers.
- `brew unpin openssl@3`: the permission check refused it; Guy runs it, or it stays pinned.
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: main, tags and publishing need his word. Local commits after 6e9aaec are unpushed.
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier.
- Night decisions to keep or flip: 1300 Evidence lines 02:20 (H beside C2b), 00:46/03:38 (exit 6b narrowed), 03:47 (P/LV/E plan gaps).
- NIGHT DECISION 2026-12-16 22:58: F brief asks Guy "Rebuild the Mac core and redeploy the dev core to the PC after fix F?" | took: yes, on Guy's own 2026-12-16 "Redeploy dev core to PC" + his "finish overnight" | others: wait for morning | switch costs: restore C:\lazpy\STAMP backup + the lazpy.4 dylib backup, ~15 min | work: M2/M3 after F merges
- NIGHT DECISION 2026-12-16 22:58: exact-watch cost: took the full exact route (brief's default; cost measured, not gated) | others: attribution-only fallback (written in the brief) | switch costs: one F2-like core lane + rebuild, ~2 h | work: p13-f2
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 13 plan docs/plans/phase-13.md; item docs/status/lazpy/1-in-progress/1300-*.md (Evidence + lessons); lane reports docs/reviews/p13-*.md.
- H merge checks: runs/p13/h/m1/run.sh (Mac), runs/p13/h/pc/run.sh (PC, via runs/p8/bin/pc <dir> <sub> run.sh).
- Mac lock: `sh tools/maclock.sh wait <lane> [MAX_S]`. Lane worktrees link vendor, dl, build-core from main: runners.md.
- Mac tests: LAZ_CORE=$PWD/build-core/azahar_lazpy_libretro.dylib. Old lazpy.3 core: runs/p13/b/core-lazpy3-backup.dylib.
- Release: runs/release/v1.4.0; pre-push recipe runs/p9/911/pre2.sh (needles on stdin).
- PC commands: `docs/map/runners.md`. Storage: docs/storage/ (30 GB cap), storage_check in the pre-commit hook.
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH (republish only in /progress or on Guy's ask).
- Rules: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
