<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-16 22:28 (main loop; Guy: "Continue work on libazahar-py", night flag expired)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1300 lane E part 2: PC --phase 13, PC lines 2b/5/11, watch cost, USING numbers | .claude/worktrees/p13-e + PC D:\lazpy\p13\e | a5f216a483340f0c9 (sonnet) | part 2 gate; report /tmp/libazahar-py-p13-e2-report.md |
| laz-1300 F brief: opus writes the fix-round brief for R's S1-S3 (+ nits) | main (writes docs/briefs/p13-f*.md) | a9cf3490709fa014e (opus) | brief written; base filled by main after the E merge |

- live-remote-out/ in the repo root is not ours (another session's `live remote` output); map_check fails on it; leave it.
- laz-1100, 1110, 1000, 1006, 900, 909: DONE. laz-500: paused.

## Next steps, in order
1. H, P, LV MERGED (main 4a41df4); E part 1 GREEN (3140c44, docs/reviews/p13-e1-report.md). E part 2 and R run now.
   Then: merge p13-e + main fast suite; F fixes R's findings (opus re-check only on a blocker); D1-D3 (plan Rev 1.1),
   incl. the phase 13 PC live restage (3DP told first; it now runs phase 12, protocol 5).
2. PC py route is on the dev core (deploy-py-c543b6abc2): any Mac build-core rebuild before release needs a py redeploy
   (toolkit docs/pc-worker/lanes/SR.md last entry has the recipe).
3. State of phase 13: C1, C2a, C2b, B, H merged (H = 300972e, evidence in item 1300). Mac core build-core lazpy.4;
   PC dev DLL D:\lazpy\p13\tree\build-dev-r4\azahar_lazpy_dev.dll; ABI 10 host DLL built on the PC in D:\lazpy\p8\p13-hpc.
4. Phase 12 close: Mac full suite + E2E at load < 10 (after the lanes, Mac lock); the PC live restage is DONE (22:06, 1200 Evidence);
   close 1113, 1114, 1200. PC: ended session folder D:\lazpy\live\sessions\p12stg left (ours). PC scratch to clear at phase end (deletes: Guy's word): D:\lazpy\p8\p12-d2, p12-d2-c4,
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
