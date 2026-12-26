<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-26 19:38 (main loop; v1.10.0 is public since 2026-12-26 18:06, tag on 3548fa4f, core lazpy.8, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3500: source audit of 407395e4 | report to runs/p35/audit-source.md | abdb97f898bb899b6 | it hands back its verdict |
| laz-3500: push of `release-1.11.0`, GitHub's host files, staging | main | main | the 14 files are staged |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-3500, from the main folder, scripts in runs/p35 (names in vars.sh): audit clean, then `push.sh p1`; run host-bin.yml on the branch; `after-ci.sh <run>`; `stage.sh runs/p35/stage1/v1.11.0`; `pins.py`, commit; `push.sh p2` waits for Guy's word; `stage.sh runs/release/v1.11.0`; `pre.sh`; `clone-mac.sh` and `send-pc.sh` at the same time; audit of the staged files.
2. Ask Guy to publish, then `release-all.sh` and `gh-install.sh`. Until then main stays local (from 407395e4 on).
   Afterwards, through ClearCache: /tmp/p34-review-R, /tmp/p34-review-R2, /tmp/p35-dry.4HAXRo, /tmp/p35-sums.xFafKk, D:/lazpy/p8/p34, p34b, p34c on the PC, and the worktree p34-b last.
3. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
4. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3500); the plan: docs/plans/roadmap-4.md; the release: docs/status/lazpy/5-done/3200-phase-32-faster-rewind.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
