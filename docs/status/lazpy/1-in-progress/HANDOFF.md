<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-16 21:31 (main loop; Guy: "Continue work on libazahar-py", night flag expired)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1300 lane E part 1: end-to-end --phase 13, p13 golden, docs numbers (Mac) | .claude/worktrees/p13-e | a6e771fc6a377b106 (sonnet) | part 1 gate; report /tmp/libazahar-py-p13-e1-report.md |
| laz-1200 PC live restage to phase 12 (1b6337f, protocol 5) | PC D:\lazpy\live | aad5c09c7d84a0389 (sonnet) | installed + smoke, or guard stop; report /tmp/libazahar-py-p12-stage-report.md |

- live-remote-out/ in the repo root is not ours (another session's `live remote` output); map_check fails on it; leave it.
- laz-1100, 1110, 1000, 1006, 900, 909: DONE. laz-500: paused.

## Next steps, in order
1. H, P (both parts) and LV MERGED (main 4a41df4). E part 1 hands back: then E part 2 (PC; brief docs/briefs/p13-e.md part 2;
   fill the D2 host DLL sha: the ABI 10 DLL built at the H merge is D:\lazpy\p8\p13-hpc\repo\build\libazhost.dll a1ae4429...,
   copy it to D:\lazpy\live\host\<sha>\ first). Then R (opus as-built review), F, D1-D3. Plan docs/plans/phase-13.md Rev 1.1.
   A main fast suite runs after the P2 merge (USING.md/live.py auto-merged) in the next batch.
2. PC py route is on the dev core (deploy-py-c543b6abc2): any Mac build-core rebuild before release needs a py redeploy
   (toolkit docs/pc-worker/lanes/SR.md last entry has the recipe).
3. State of phase 13: C1, C2a, C2b, B, H merged (H = 300972e, evidence in item 1300). Mac core build-core lazpy.4;
   PC dev DLL D:\lazpy\p13\tree\build-dev-r4\azahar_lazpy_dev.dll; ABI 10 host DLL built on the PC in D:\lazpy\p8\p13-hpc.
4. Phase 12 close: Mac full suite + E2E at load < 10 (after the lanes, Mac lock); the PC live restage runs now (Guy 21:2x:
   "Do phase 12's now"; 3DP told and clear); close 1113, 1114, 1200. PC scratch to clear at phase end (deletes: Guy's word): D:\lazpy\p8\p12-d2, p12-d2-c4,
   p12-pc2, p12-d2b, p13-l0pc, p13-b, p13-bfx, p13-hpc.
5. 3DS-MCP has one pyjob queued (guest socket probe) refused by the PC stamp mismatch: it runs once the PC py deploy
   matches (tools/pc/deploy_py.py, Guy's word) or from a v1.4.0 checkout (untested).

## Waiting on Guy (only what blocks a step above)
- The release page notes edit; ClearCache of phase 9 leftovers.
- 6 orphan fake-holder python processes from L2 part 1 may still be on the PC (laz-1003 notes): Guy ends them or says to.
- `brew unpin openssl@3`: the permission check refused it; Guy runs it, or it stays pinned.
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: main, tags and publishing need his word. Local commits after 6e9aaec are unpushed.
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier.
- Night decisions to keep or flip: 1300 Evidence lines 02:20 (H beside C2b), 00:46/03:38 (exit 6b narrowed), 03:47 (P/LV/E plan gaps).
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
