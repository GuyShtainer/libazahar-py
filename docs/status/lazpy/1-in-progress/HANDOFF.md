<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-16 04:52 (main loop, SlowStop done; night mode until Guy's good morning)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
- Nothing runs: SlowStop 05:00 (Guy 23:04 via 3DP: "tell all other agents to slowstop at 5am cuz i gotta leave at 8am").
- live-remote-out/ in the repo root (02:06-02:16) is not ours (another session's `live remote` output); map_check fails on it ("top-level live-remote-out is not named"); leave it.
- laz-1300: Guy 22:49 via 3DP: start phase 13 once phase 12 closes, "Yes, all four (Recommended)". NIGHT DECISIONS of this night are in 1300 Evidence (H beside C2b; 6b narrowed; P/LV/E plan-gap choices).
- laz-1100, 1110, 1000, 1006, 900, 909: DONE. laz-500: paused.

## Next steps, in order
1. Merge lane H (branch p13-h e766f2a 342e6d6 a8aaf56, worktree .claude/worktrees/p13-h, report docs/reviews/p13-h-report.md):
   rerun its gate on the B core (tests/gate_p13_h.py; old_core check with runs/p13/b/core-lazpy3-backup.dylib), a whole
   fast suite, mkmap for host/dbg.c, tests/host/test_abi10.c, tests/gate_p13_h.py; then the PC llvm-mingw host build and
   export list. Check AZH_WATCH_READ/WRITE/RW 1/2/3 against core patch 0020.
2. Then lanes P (2 parts) and LV in parallel, then E (2 parts): briefs docs/briefs/p13-p.md, p13-lv.md, p13-e.md
   (fill the base SHA = main after the H merge). Then R (opus as-built review), F, D1-D3. Plan docs/plans/phase-13.md Rev 1.1.
3. State of phase 13: C1 ddb0532, C2a d5f1cc6, C2b merged (watchpoints, 1-byte state residue after any watch: 6b narrowed),
   B DONE (Mac build-core/azahar_lazpy_libretro.dylib lazpy.4 a7801382...; PC D:\lazpy\p13\tree\build-dev-r4\azahar_lazpy_dev.dll
   3afb2cfd...; gates green, r2 t_state is load). Main's host accepts up to lazpy.3: use LAZ_ANY_CORE=1 until H merges.
4. Phase 12 close: Mac full suite + E2E at load < 10; the PC live restage (stage_live.py, p10-pc-stage, DLL 1b6337f) (3DP sent "BW2 clear" at 07:32: free to go;
   send 3DP the DLL hash, ABI 9, protocol 5); close 1113, 1114, 1200. PC scratch D:\lazpy\p8\p12-d2,
   p12-d2-c4, p12-pc2, p12-d2b, p13-l0pc, p13-b, p13-bfx to clear at phase end (deletes: Guy's word).
5. 3DS-MCP (04:24) has one pyjob queued (guest socket probe) refused by the PC stamp mismatch: it runs once the PC py
   deploy matches (tools/pc/deploy_py.py, Guy's word) or from a v1.4.0 checkout (untested).

## Waiting on Guy (only what blocks a step above)
- PC py STAMP redeploy (unblocks 3DS-MCP's queued pyjob); the release page notes edit; ClearCache of phase 9 leftovers.
- 6 orphan fake-holder python processes from L2 part 1 may still be on the PC (2 entries in D:\lazpy\p8\p10-pc\tmp);
  the permission check refused the builder's kill; Guy ends them or says to (laz-1003 notes).
- `brew unpin openssl@3`: the permission check refused it; Guy runs it, or it stays pinned.
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: main, tags and publishing need his word. Local commits after 6e9aaec are unpushed.
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier.
- Night decisions to keep or flip: 1300 Evidence lines 02:20 (H beside C2b), 00:46/03:38 (exit 6b narrowed), 03:47 (P/LV/E plan gaps).
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 13 plan docs/plans/phase-13.md; item docs/status/lazpy/1-in-progress/1300-*.md (Evidence + lessons); lane reports docs/reviews/p13-*.md.
- Mac lock: `sh tools/maclock.sh wait <lane> [MAX_S]`. Lane worktrees link vendor, dl (and build-core) from main: runners.md.
- Mac tests: LAZ_CORE=$PWD/build-core/azahar_lazpy_libretro.dylib. B gate script runs/p13/b/gates.sh; PC check folder runs/p13/b/pcfx.
- Release: runs/release/v1.4.0; pre-push recipe runs/p9/911/pre2.sh (needles on stdin).
- Lane reports: /tmp/libazahar-py-<lane>-report.md. Briefs from docs/briefs/TEMPLATE.md. Worktrees .claude/worktrees/.
- PC commands: `docs/map/runners.md`. Storage: docs/storage/ (30 GB cap), storage_check in the pre-commit hook.
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH (republish only in /progress or on Guy's ask).
- Rules: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
