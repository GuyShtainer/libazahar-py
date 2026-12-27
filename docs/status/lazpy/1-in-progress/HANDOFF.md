<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-27 13:08 (main loop; v1.11.0 is public, tag on ea6fc907, core lazpy.8, ABI 13, live protocol 10)

## Running now
Nothing.

## Next steps, in order
First: `git push origin main` after the push check (the records of the slow stop are local).
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. RUNNING since 2026-12-27 13:06 (Guy: "run /ClearCache again, it has been improved so you stop missing files"): the release files lie 24 times on the Mac
   (18 in runs/: p8, p27, p32, p35, release/v1.4.0 to v1.11.0; 6 in /tmp/p35-dry.4HAXRo). Project 20.10 GB, runs/ 12.10. Keep one set of the last release and the old cores the next
   install needs, then make the release scripts link or delete their copies. What is still read, what GitHub already holds and the judged list: end of runs/p35/notes.md. Scan results: size.txt, tars.txt, copies.txt, full.txt in /private/tmp/claude-501/s/597192315137/scratchpad. The list: /tmp/p34-review-R, /tmp/p34-review-R2, /tmp/p35-dry.4HAXRo, /tmp/p35-sums.xFafKk; on the PC D:/lazpy/p8/p34, p34b, p34c and D:/lazpy/p35 (first keep what a release fixture of v1.11.0 needs, as for 1.10.0); worktrees p34-b, p36-a, p36-b, p36-c; runs/p35/stage2 once its files are where the next carry takes them. The Mac disk was 94% full.
2. laz-3600, finished and not merged: merge `p36-plan` (94328473, worktree .claude/worktrees/p36) into main (docs/hours.tsv and README conflict: keep both sides), status checks, push. The tests passed on the Mac and the PC; only code the merge changes is tested again.
3. Release 1.12.0 (phase 37; make its item): copy runs/p35's scripts (vars.sh, the resumable publish.sh). The PC's fresh install starts at 6500 MB of free RAM. Publish as soon as every gate passed, without asking Guy; tell him afterwards.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing. Guy 2026-12-26 on releases of this project: "always yes! why do i have to say it over and over??"

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900; 3600 is on the branch `p36-plan`); the plan of 1.12.0: docs/plans/roadmap-5.md on that branch; the last release: docs/status/lazpy/5-done/3500-phase-35-release-1-11-0.md and runs/p35/notes.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
