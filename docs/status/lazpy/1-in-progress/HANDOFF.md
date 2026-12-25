<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 13:49 (main loop; v1.8.0 is public since 2026-12-25 13:39, tag on 19b1225f, core lazpy.6, ABI 12, live protocol 9)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. GitHub's Windows tests of d9206e09 (runs 51779501758 and 51779501739): read the result once. The project that asked for the connect fix has been told (2026-12-25).
2. Clean-up through ClearCache, own project only. The six folders in runs/p24/helpers/six.txt (0.8 GB) hold patch drafts and notes of phase 16: only on Guy's yes. Without asking: the rows runs/p24/* and runs/p27/* of docs/storage/unused.tsv (ClearCache `--apply --only` with absolute paths; the scan takes over 6 minutes, so in the background), then drop their rows; runs/p25/quiet-old; on the PC D:/lazpy/p24, D:/lazpy/p8/p24-*, D:/lazpy/p27, D:/lazpy/p8/p27-*, C:/lazpy/w/p27. Keep D:/lazpy/p17/pc/fixture-v1.6.0, runs/release and the worktree `core-180` (the release core's build).
3. Small test fixes, next version: the Linux live tests that take the wrong test app (item 2700, lessons); check_after_wireless in tests/p16_e2e_checks.py clears one of its state's three files; the curl line in tools/build-core.sh with the next core.
4. laz-1904 (file states slow on Windows for large apps) and laz-1900 (M1, saving a state on a quiet Mac) are the open steps. No new phase is planned: ask Guy what he wants next.

## Waiting on Guy (only what blocks a step above)
- The six old folders of phase 16 (0.8 GB): delete or keep.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 1904); the release: docs/status/lazpy/5-done/2700-phase-27-release-1-8-0.md; a fault in 1.8.0: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p27's scripts; vars.sh is the only file with version names.
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
