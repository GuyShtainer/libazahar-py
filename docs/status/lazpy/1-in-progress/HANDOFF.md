<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 12:15 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1650: checks before push 3 (Mac: `xlinux.sh` and `prepush.sh`, log runs/p16/l3/checks-3b.log; PC: `pc-gate.sh 14`, log runs/p16/l3/pc-3b.log), then push 3 and its `test-linux` run (watcher `watch-end.sh <run id> runs/p16/l3/run-3.log`) | main | main | the checks: about 10 minutes after the time above; the run: up to 75 minutes after the push |

Cores lazpy.5: Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll, also on the PC's shared install.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Pushes to `linux-ci` (Guy said yes: up to 5, that branch only): 2 are used. Before each next one: `bash runs/p16/l3/xlinux.sh` (compiles the Linux half on the Mac), `bash runs/p16/l3/prepush.sh` (4 minutes), a clean tree. Gated in one command: `python3 -I tools/pushcheck.py --needles - --base origin/main --out runs/p16/l3/push-3.txt < runs/p16/bin/needles.txt && git push origin HEAD:linux-ci`. The legal audit covered 4bc88af; look at the diff of later commits yourself.
2. Do not push while a `test-linux` run works: a new push cancels it. When it ends, read its whole log and fix all its faults before the next push; if that changes code, repeat step 1's checks and the PC gate (`bash runs/p16/stepb/pc-gate.sh 14`). What runs 1 and 2 found: item 1650, its last evidence lines. On Linux not run yet: the key search, lavapipe, the emulator tests. Red after push 5: stop and tell Guy. No pull request from the branch, no `[skip ci]`.
3. After green: docs/briefs/p16-l3.md, "Green": the `push:` trigger out, `needs: host` back into core-live, the README and STATUS texts of step 7 (docs/reviews/p16-l3-report.md), close 1650.
4. Final records. Legal conditions: docs/reviews/p16-ip-report.md. laz-1660 stays open for the next release: licence credits (amiitool, bimg, glslang C interface, in the Windows notices too), and p16_core off the optional inputs of macos-live.yml and test-windows-live.yml once a release has lazpy.5.
5. Limits that hold for all of these: no push to main and no release is granted for phase 16. Do not publish the camnfc and uds app files (an absolute build path is inside). tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line; small follow-up: that run is red on "NOT A PASS".
6. Gen3D isn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
7. (done 12:14, item 1600) the live `save` to a path that cannot be written.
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
