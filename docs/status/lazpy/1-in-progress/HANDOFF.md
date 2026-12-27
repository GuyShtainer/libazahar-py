<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-27 15:40 SLOWSTOP DONE (main loop; v1.11.0 is public, tag on ea6fc907, core lazpy.8, ABI 13, live protocol 10)

## Running now
Nothing. The branch of the stopped release: `release-1.12.0` at 188d4d72, on GitHub.

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Nothing until Guy says to go on. The storage clean-up is done on the Mac and the PC (8.48 GB there; log in ~/.claude/cleanup-logs/libazahar-py.md).
   On the PC stay: D:/lazpy/p35/gh (for loadprev.py), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-* (the live install is in C:/lazpy/STAMP.json), everything of other projects.
2. After Guy says to go on: p36 (worktree) stays until 1.12.0 is public.
3. laz-3700, release 1.12.0: ONLY when Guy says to go on (2026-12-27: "i only wanted you to clear storage", "dont continue past that"). State: branch `release-1.12.0` is on GitHub at 188d4d72, host-bin run 52102089806 was cancelled, nothing staged. Then: `push.sh p1` again if HEAD moved, start host-bin.yml on the branch, write p1.sha and run.id, `after-push.sh <run>`; `clone-mac.sh` and `send-pc.sh` (the PC must be on); audit of the files, audit.ok; `release-all.sh`; `gh-install.sh`; published texts; clear-copies.sh. No question to Guy; tell him when it is out.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- laz-3700: his word to go on with the release of 1.12.0. After it, no more questions: "always yes! why do i have to say it over and over??" (2026-12-26).
- The live progress page is not republished since 2026-12-26: the publish of 2026-12-27 15:40 needs his approval. Then /progress sends docs/progress.html, which is current.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900) and 3-waiting-on-guy/ (3700); the plan of 1.12.0: docs/plans/roadmap-5.md; the last release: docs/status/lazpy/5-done/3500-phase-35-release-1-11-0.md and runs/p35/notes.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
