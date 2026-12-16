<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-16 20:58 (main loop; Guy: "Continue work on libazahar-py", night flag expired)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1300 lane P part 2: CLI run flags, USING, API reference, gate scripts' touch patch | .claude/worktrees/p13-p | a3654627cc833cba7 (sonnet) | part 2 gate done; report /tmp/libazahar-py-p13-p2-report.md |
| laz-1300 lane LV finish: merge main, swaps, real-session + idle-CPU check | .claude/worktrees/p13-lv | af3c55faecd106692 (sonnet, resumed) | live checks done; report /tmp/libazahar-py-p13-lv-report.md |
| laz-1300 PC py route redeploy to the lazpy.4 dev DLL + main 1ca034d (Guy 20:5x: "Redeploy dev core to PC") | PC, toolkit tools/pc | ac6761862925cd539 (sonnet) | stamp_mismatch empty + pyjob smoke PASS, or stopped; report /tmp/libazahar-py-pcpy-report.md; then one line to 3DS-MCP |

- live-remote-out/ in the repo root is not ours (another session's `live remote` output); map_check fails on it; leave it.
- laz-1100, 1110, 1000, 1006, 900, 909: DONE. laz-500: paused.

## Next steps, in order
1. P part 1 MERGED (1ca034d). P part 2 hands back: merge p13-p. LV hands back: merge p13-lv (after P2 if both are back).
   Then E (2 parts, docs/briefs/p13-e.md: fill its base = main after P and LV merge; it still says <base>). Then R (opus
   as-built review), F, D1-D3. Plan docs/plans/phase-13.md Rev 1.1.
2. PC redeploy hands back: check its report, commit any toolkit tools/pc fix in the toolkit repo, note it in
   toolkit docs/pc-worker/lanes/SR.md, send 3DS-MCP one line (it holds its guest-socket pyjob until then).
3. State of phase 13: C1, C2a, C2b, B, H merged (H = 300972e, evidence in item 1300). Mac core build-core lazpy.4;
   PC dev DLL D:\lazpy\p13\tree\build-dev-r4\azahar_lazpy_dev.dll; ABI 10 host DLL built on the PC in D:\lazpy\p8\p13-hpc.
4. Phase 12 close: Mac full suite + E2E at load < 10 (after the lanes, Mac lock); the PC live restage (stage_live.py,
   p10-pc-stage, DLL 1b6337f; 3DP cleared it 07:32; the PC is on, Guy 19:4x): send 3DP the DLL hash, ABI 9, protocol 5;
   close 1113, 1114, 1200. PC scratch to clear at phase end (deletes: Guy's word): D:\lazpy\p8\p12-d2, p12-d2-c4,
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
