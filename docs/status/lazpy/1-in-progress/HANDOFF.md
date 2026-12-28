<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-28 13:06 (main loop; v1.11.0 is public, tag on ea6fc907, core lazpy.8, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3700: release 1.12.0, Guy said to go on 2026-12-28 | main, scripts in runs/p37 | main | v1.12.0 is public, installed from GitHub on both machines, and its copies are cleared |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-3700, each part after the one before passed: `push.sh p1` and host-bin.yml on the branch (p1.sha, run.id); `after-push.sh <run>`; `clone-mac.sh` and `send-pc.sh`; the audit of the files, audit.ok; `release-all.sh`; `gh-install.sh`; the published texts, `push.sh p3`; `clear-copies.sh`. No question to Guy; tell him when it is out.
2. The storage map keeps until then: the worktree p36; on the PC D:/lazpy/p35/gh (for loadprev.py), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-* (the live install is in C:/lazpy/STAMP.json), everything of other projects.
3. The live progress page: not republished since 2026-12-26; once with the published texts.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- The live progress page: the publish of 2026-12-27 15:40 needs his approval.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3700); the plan of 1.12.0: docs/plans/roadmap-5.md; the last release: docs/status/lazpy/5-done/3500-phase-35-release-1-11-0.md and runs/p35/notes.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
