<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 11:24 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-1650: `make check`, the C tests and the fast suite on the PC for main's tip (`bash runs/p16/stepb/pc-gate.sh 14`, log runs/p16/l3/pc-gate-push1.log) | main | main | its "== done" line; it frees D:/lazpy/p8/pc.lock itself |

Cores lazpy.5: Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll, also on the PC's shared install.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. When the PC gate is green (0 failed, every skip allowed): push 1 of 5 to `linux-ci`, that branch only (Guy said yes after the checks). Check and push in one gated command: `python3 -I tools/pushcheck.py --needles - --base origin/main --out runs/p16/l3/push-1.txt < runs/p16/bin/needles.txt && git push origin HEAD:linux-ci`. The legal audit and the key-byte scan passed on 4bc88af (item 1650); later commits need a look at their diff.
2. Read the `test-linux` run to its end (about 75 minutes, two jobs, the RESULT line). Fix all its faults before the next push. Red after push 5: stop and tell Guy. No pull request from the branch, no `[skip ci]`.
3. After green: docs/briefs/p16-l3.md, "Green": the `push:` trigger out, the README and STATUS texts of step 7 (docs/reviews/p16-l3-report.md), close 1650.
4. Final records. Legal conditions: docs/reviews/p16-ip-report.md. laz-1660 stays open for the next release: licence credits (amiitool, bimg, glslang C interface, in the Windows notices too), and p16_core off the optional inputs of macos-live.yml and test-windows-live.yml once a release has lazpy.5.
5. Limits that hold for all of these: no push to main and no release is granted for phase 16. Do not publish the camnfc and uds app files (an absolute build path is inside). tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line; small follow-up: that run is red on "NOT A PASS".
6. Gen3D isn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
7. Small, not started: a live `save` to a path that cannot be written ends the session (item 1600, last note).
Do not restart the PC before asking the 3DS-MCP session: it builds there (D:/lazpy/build/rosalina-mcp; leave it and D:/lazpy/tools alone).
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
Nothing blocks a step. Open, not blocking: why Windows Explorer on the PC grew to 52.8 GB twice in two days; brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its open steps 1650 and 1660; plans docs/plans/phase-16-a.md and phase-16-b.md.
- The Linux lane: docs/briefs/p16-l3.md and docs/reviews/p16-l3-report.md. The way back on the PC's shared install: item 1600, evidence of 2026-12-23 11:04.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
