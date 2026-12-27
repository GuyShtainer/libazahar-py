<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-27 13:18 (main loop; v1.11.0 is public, tag on ea6fc907, core lazpy.8, ABI 13, live protocol 10)

## Running now
Nothing.

## Next steps, in order
First: `git push origin main` after the push check (the records of the slow stop are local).
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Clean-up, the rest (the Mac part is done, 2026-12-27; what went: ~/.claude/cleanup-logs/libazahar-py.md). The PC did not answer at 13:16 (ssh timeout). When it is on: first look
   (`sh runs/p8/bin/pc "$PWD/runs/p35/pc-look" p35-look2 look2.sh`), then delete D:/lazpy/p8/p34, p34b, p34c and the clone and pay folders in D:/lazpy/p35. Keep D:/lazpy/p32/fixture-v1.10.0 (1.11.0 has the same core, so it needs no fixture of its own).
   Worktrees p36-a, p36-b, p36-c go right after step 2's merge.
2. laz-3600, finished and not merged: merge `p36-plan` (94328473, worktree .claude/worktrees/p36) into main (docs/hours.tsv and README conflict: keep both sides), status checks, push. The tests passed on the Mac and the PC; only code the merge changes is tested again.
3. Release 1.12.0 (phase 37; make its item): copy runs/p35's scripts (vars.sh, the resumable publish.sh, and clear-copies.sh, the last step: it deletes the release's own copies). The PC's fresh install starts at 6500 MB of free RAM. Publish as soon as every gate passed, without asking Guy; tell him afterwards.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing. Guy 2026-12-26 on releases of this project: "always yes! why do i have to say it over and over??"

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900; 3600 is on the branch `p36-plan`); the plan of 1.12.0: docs/plans/roadmap-5.md on that branch; the last release: docs/status/lazpy/5-done/3500-phase-35-release-1-11-0.md and runs/p35/notes.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
