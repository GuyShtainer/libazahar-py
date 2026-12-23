<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 12:00 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1650: push 2 of 5, the `test-linux` run 51302251450 on GitHub for cee88f0, started 11:50. Job host is over (red, 7 tests, fixed in d000d1f); job core-live still runs (watcher `bash runs/p16/l3/watch-end.sh 51302251450 runs/p16/l3/run-2.log`, background, task b1a946k0z) | main | main | core-live ends, about 13:05 (`gh run view 51302251450`) |
| laz-1650: the checks before push 3 on the Mac: `xlinux.sh`, then `prepush.sh` (background; logs runs/p16/l3/checks-3.log) | main | main | about 5 minutes after the time above |

Cores lazpy.5: Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll, also on the PC's shared install.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Pushes to `linux-ci` (Guy said yes: up to 5, that branch only): 2 are used. Before each next one: `bash runs/p16/l3/xlinux.sh` (compiles the Linux half on the Mac), `bash runs/p16/l3/prepush.sh` (4 minutes), a clean tree. Gated in one command: `python3 -I tools/pushcheck.py --needles - --base origin/main --out runs/p16/l3/push-3.txt < runs/p16/bin/needles.txt && git push origin HEAD:linux-ci`. The legal audit covered 4bc88af; look at the diff of later commits yourself.
2. Do not push while core-live runs: a new push cancels it. When it ends, read its whole log and fix all its faults before push 3; if that changes code, repeat step 1's checks. The host job's faults and fixes: item 1650, last evidence line. New Windows skip in d000d1f: run the PC gate before push 3 (`bash runs/p16/stepb/pc-gate.sh <n>`). Red after push 5: stop and tell Guy. No pull request from the branch, no `[skip ci]`.
3. After green: docs/briefs/p16-l3.md, "Green": the `push:` trigger out, `needs: host` back into core-live, the README and STATUS texts of step 7 (docs/reviews/p16-l3-report.md), close 1650.
4. Final records. Legal conditions: docs/reviews/p16-ip-report.md. laz-1660 stays open for the next release: licence credits (amiitool, bimg, glslang C interface, in the Windows notices too), and p16_core off the optional inputs of macos-live.yml and test-windows-live.yml once a release has lazpy.5.
5. Limits that hold for all of these: no push to main and no release is granted for phase 16. Do not publish the camnfc and uds app files (an absolute build path is inside). tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line; small follow-up: that run is red on "NOT A PASS".
6. Gen3D isn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
7. Small, not started: a live `save` to a path that cannot be written ends the session (item 1600, last note).
8. When 1650 closes, clean through ClearCache (this project only): runs/p16/l3/{zig,zcache,xtree,xz} and runs/p16/rawleak/tree; on the PC D:/lazpy/dl/{laz-p16.bundle,p16-core,p16up}.
Do not restart the PC before asking the 3DS-MCP session: it builds there (D:/lazpy/build/rosalina-mcp; leave it and D:/lazpy/tools alone).
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
Nothing blocks a step. Open, not blocking: why Windows Explorer on the PC grew to 52.8 GB twice in two days; brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its open steps 1650 and 1660; plans docs/plans/phase-16-a.md and phase-16-b.md.
- The Linux lane: docs/briefs/p16-l3.md and docs/reviews/p16-l3-report.md. The way back on the PC's shared install: item 1600, evidence of 2026-12-23 11:04.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
