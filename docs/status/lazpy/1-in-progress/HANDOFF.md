<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-28 16:18 (main loop; v1.12.0 is public, tag on c8c20a60, core lazpy.8 of v1.10.0, ABI 13, live protocol 11)

## Running now
Nothing.

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Clean-up after 1.12.0: `runs/p37/clear-copies.sh`, then through ClearCache host-win, host-mac, mac-local and pc-lp in runs/p37 and the worktree p36 (branch p36-plan, merged). On the PC D:/lazpy/p35/gh and D:/lazpy/p37.
   On the PC stay: D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-* (the live install is in C:/lazpy/STAMP.json), everything of other projects.
2. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
3. laz-500: the open asks of users, in its item file. They decide what the next version is.

## Waiting on Guy (only what blocks a step above)
- The live progress page is not republished since 2026-12-26: the publish needs his approval. docs/progress.html is current.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900); the last release: docs/status/lazpy/5-done/3700-phase-37-release-1-12-0.md and runs/p37/notes.md (the scripts to copy for the next one); a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
