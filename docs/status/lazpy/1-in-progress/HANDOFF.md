<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-17 00:13 (main loop; NIGHT MODE since 22:50, Guy: no SlowStop for this session, "finish overnight")

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1300 F3: PC x64 proof (r5 build, PC e2e, atomic RED, PC cost, fixtures) | PC D:\lazpy\p13f + runs/p13/f3 | ad32c028129b4c528 (sonnet) | report /tmp/libazahar-py-p13-f3-report.md |
| laz-1300 p13-fx: full-suite fixes (protocol 6 pin, mic bounds by core, mic-gate run.c:465 abort, LAZ_CORE_OLD) | .claude/worktrees/p13-fx | afbfc6923d6530909 (sonnet) | full suite 0 failed 0 errors; report /tmp/libazahar-py-p13-fx-report.md |

- live-remote-out/ in the repo root is not ours (another session's `live remote` output); map_check fails on it; leave it.
- laz-1100, 1110, 1000, 1006, 900, 909: DONE. laz-500: paused.

## Next steps, in order
1. Phase 13 F: F1, F2 MERGED (fe72289, c1830d8); M2 Mac core rebuilt + all gates GREEN (sha 7edec3b9…, 1300 Evidence);
   golden re-recorded (0x125dac). Brief docs/briefs/p13-f.md (F merge sha 4702af6).
2. F3 hands back -> copy report, Evidence. Then M3 PC py route redeploy (brief "Main-loop steps", toolkit
   docs/pc-worker/lanes/SR.md 2026-12-16 recipe): clone at main's sha, CORE_FROM = r5 DLL D:\lazpy\p13f\tree\build-dev-r5,
   INPUTS = Mac build-core/build.inputs (new), STAMP backup first, lane-pc smoke, stamp_mismatch empty; tell 3DS-MCP (it was told
   its PC pyjobs refuse from 00:04 until M3).
3. M4 = D3: host DLL at the final sha into a new D:\lazpy\live\host\<sha>\; restage the PC live install with
   tools/win/stage_live.py into a new sub-folder (tell 3DP first; it runs no session tonight); the Mac live install the same.
   PC ship dirs need core/options-lazpy.txt + host/options-default.txt (E2 finding). D1 (test app fixture) still to check.
4. Full suite 00:24 had 4 failed + 3 errors (1300 Evidence) -> p13-fx; merge it, then close phase 13 (1300 -> 5-done) once M3/M4 land and phase 12 (1113, 1114, 1200).
5. Then PC scratch deletes (Guy said yes 22:53): D:\lazpy\p8\p12-d2, p12-d2-c4, p12-pc2, p12-d2b, p13-l0pc, p13-b, p13-bfx,
   p13-hpc, D:\lazpy\live\sessions\p12stg (+ lane E's D:\lazpy\p8\p13-e, p13-e-peek, D:\lazpy\p13\e once phase 13 closes).
   Mac: runs/p13/f2 (~330 MB), runs/p9/devcore-mac dylib is a STALE plant build (do not use; rebuild before reuse).
6. No release this phase (plan D9). N1 sha regen + N2 wait for the lazpy.4 release bump.

## Waiting on Guy (only what blocks a step above)
- The release page notes edit; ClearCache of phase 9 leftovers.
- `brew unpin openssl@3`: the permission check refused it; Guy runs it, or it stays pinned.
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: main, tags and publishing need his word. Local commits after 6e9aaec are unpushed.
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier.
- Examples for the debug API in examples/ (E2 left it open).
- Night decisions to keep or flip: 1300 Evidence lines 02:20 (H beside C2b), 00:46/03:38 (exit 6b narrowed), 03:47 (P/LV/E plan gaps).
- NIGHT DECISION 2026-12-16 22:58: F brief asks Guy "Rebuild the Mac core and redeploy the dev core to the PC after fix F?" | took: yes, on Guy's own 2026-12-16 "Redeploy dev core to PC" + his "finish overnight" | others: wait for morning | switch costs: restore C:\lazpy\STAMP backup + runs/p13/fb/core-lazpy4-preF-backup.dylib, ~15 min | work: M2 done 00:06, M3 next
- NIGHT DECISION 2026-12-16 22:58: exact-watch cost: took the full exact route (cost measured, not gated: Mac 1.08x-1.38x) | others: attribution-only fallback (written in the brief) | switch costs: one F2-like core lane + rebuild, ~2 h | work: p13-f2 (c1830d8)
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 13 plan docs/plans/phase-13.md; item docs/status/lazpy/1-in-progress/1300-*.md (Evidence + lessons); lane reports docs/reviews/p13-*.md.
- Mac rebuild + gates: runs/p13/fb/m2.sh (sum, logs); full suite runs/p13/fb/full.sh. Pre-F core backup runs/p13/fb/core-lazpy4-preF-backup.dylib.
- Mac lock: `sh tools/maclock.sh wait <lane> [MAX_S]`. Lane worktrees link vendor, dl, build-core from main: runners.md.
- Mac tests: LAZ_CORE=$PWD/build-core/azahar_lazpy_libretro.dylib. Old lazpy.3 core: runs/p13/b/core-lazpy3-backup.dylib.
- PC py route now deploy-py-c543b6abc2 (pre-F dev core); PC live install on phase 12 (D:\lazpy\live\code\1b6337f589).
- Release: runs/release/v1.4.0; pre-push recipe runs/p9/911/pre2.sh (needles on stdin).
- PC commands: `docs/map/runners.md`. Storage: docs/storage/ (30 GB cap), storage_check in the pre-commit hook.
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH (republish only in /progress or on Guy's ask).
- Rules: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
