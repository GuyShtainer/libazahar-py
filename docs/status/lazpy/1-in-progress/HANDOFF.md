<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-27 13:25 (main loop; v1.11.0 is public, tag on ea6fc907, core lazpy.8, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | Stops when |
|---|---|---|---|
| laz-3700: source audit of 2e87fa6c | report to runs/p37/audit-source.md | a8d3d877ba3cb651a | it hands back its verdict |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Clean-up, the rest (the Mac part is done, 2026-12-27; what went: ~/.claude/cleanup-logs/libazahar-py.md). The PC did not answer at 13:16 (ssh timeout). When it is on: first look
   (`sh runs/p8/bin/pc "$PWD/runs/p35/pc-look" p35-look2 look2.sh`), then delete D:/lazpy/p8/p34, p34b, p34c and the clone and pay folders in D:/lazpy/p35. Keep D:/lazpy/p32/fixture-v1.10.0 (1.11.0 has the same core, so it needs no fixture of its own).
2. Remove the merged worktrees p36-a, p36-b, p36-c through ClearCache (reports kept in runs/p36/lane-*), their branches and storage rows; p36 stays until 1.12.0 is public.
3. laz-3700, release 1.12.0, scripts in runs/p37 (names in vars.sh): source audit of HEAD (opus, report runs/p37/audit-source.md); write word-push and word-publish with Guy's standing yes; `push.sh p1`; run host-bin.yml on the branch and write p1.sha; write `save2.py` (after-push.sh calls it); `after-push.sh <run>`; `clone-mac.sh` and `send-pc.sh` (the PC must be on); audit of the files, audit.ok; `release-all.sh`; `gh-install.sh`; published texts; clear-copies.sh. No question to Guy; tell him when it is out.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing. Guy 2026-12-26 on releases of this project: "always yes! why do i have to say it over and over??"

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3700); the plan of 1.12.0: docs/plans/roadmap-5.md; the last release: docs/status/lazpy/5-done/3500-phase-35-release-1-11-0.md and runs/p35/notes.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
