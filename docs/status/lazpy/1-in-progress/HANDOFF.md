<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 18:45 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1700: the last live test on the tag v1.6.0, macos-live with host=build (GitHub had no free Mac twice) | GitHub run 51620775309, restarted by a background watcher of this session | main | a Mac ran it, or 6 tries; result in runs/p17/ci-tag-51620775309.txt |

v1.6.0 is public since 2026-12-24 18:03, tag on 5bc6e49c. No lane is open.

## Next steps, in order
1. Read that run's summary line (want 0 failed; host=release had 1576 passed, 154 skipped). If the watcher is gone: `gh run view 51620775309`, and `gh run rerun 51620775309` when it says "not acquired by Runner".
2. If origin/main is behind: `bash runs/p17/push.sh p4` (key scan and push check first; pushing main is granted for this release).
3. The PC's shared install (needs Guy's yes, below). It runs lazpy.5 from our own PC build since 2026-12-23 11:04; the release core is GitHub's build of the same patches. Steps: docs/plans/phase-14.md section 8, with v1.6.0's
   files (runs/p17/attested, runs/p17/host-win). Tell the 3DP and 3DS-MCP sessions before the switch and wait until neither runs anything there. Without a yes: leave it, and close the release.
4. Close: hours, items 1700 and 1660 to 5-done with their evidence, ClearCache for this project (runs/p17, worktree rel17, on the PC D:/lazpy/p17 and D:/lazpy/p8/p17-9b and p17-13; keep the fixture v1.6.0 and what runs/p17/pc-inputs.txt
   names as used elsewhere), storage maps, /progress.
5. Gen3D wasn't running: when it returns, tell it v1.6.0 is out, the PC has core lazpy.5, and its own save states need a check.
Granted (Guy 2026-12-23, words in item 1700): push libazahar-py main and publish v1.6.0 (done). Not granted: the shared install's switch, deleting remote branches. No PC restart before asking 3DS-MCP.
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
- Step 3: may the PC's shared install move to the v1.6.0 release build?
Ask later, nothing waits on them: delete GitHub's branches linux-ci and p9; why Windows Explorer on the PC grew to 52.8 GB twice (166 MB on 2026-12-24 18:15); `brew unpin openssl@3`; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md (every result), docs/status/lazpy/1-in-progress/1660-amiitool-notice.md (credits).
- Plan: docs/plans/phase-17.md, docs/plans/phase-14.md section 4 (row 14) and section 8 (the shared install).
- The way back on the shared install: docs/status/lazpy/5-done/1600-phase-16-guest-devices.md, evidence of 2026-12-23 11:04.
- PC results: runs/p17/pc13 (clone from GitHub). live-remote-out/ in the repo root is another project's; leave it.
- Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
