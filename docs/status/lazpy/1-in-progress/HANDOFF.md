<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 12:47 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1630 C1 camera core patch 0021 (brief docs/briefs/p16-c1.md) | .claude/worktrees/p16-c1 | ae7dd226fdd3d6bb7 | sonnet | report in /tmp/libazahar-py-p16-c1-report.md |
| laz-530 SD core patch 0025, state finds its SD folder (brief docs/briefs/p16-sd2.md) | .claude/worktrees/p16-sd | ae22d33786cc0974b | sonnet | report in /tmp/libazahar-py-p16-sd2-report.md |
| laz-1620 W1 wireless test app: agent stopped, app done (tip 5513bb5); the main loop runs the rest, `sh runs/p16/w1/chain2.sh` (queued for the Mac lock) | .claude/worktrees/p16-w1 (wiring edits there not committed) | a5a87fbd41a049155 | sonnet | chain2.rc says done: judge T5-T8 and the red, commit the wiring, gate, merge |
| laz-1620 W3 wireless host calls: DONE (tip 7261535), merge right after the Linux merge; then `make win64 test-host` on the PC | .claude/worktrees/p16-w3 | a845a8e41a333466f | sonnet | merged |
| laz-1600 review of the new host C code (read-only, copy in runs/p16/hrev) | runs/p16/hrev | a4d0897eb12b2a322 | opus | report in /tmp/libazahar-py-p16-hrev-report.md |

C1 and SD show as "completed" while they wait for their own builds or the Mac lock; they are done only when their report file exists.

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Finish the Linux merge (row above). Next merge W3 (Makefile conflict: its test-netbind target and host/netframe.c go into all three parts; map rows in its report),
   then act on the host code review before lane P starts. Then start lane L4, the first real Linux build in a small virtual machine (brief docs/briefs/p16-l4.md, base = that merge):
   only when no core build runs, over 30 % memory is free and 15 GB of disk; it is a cheap (sonnet) lane.
2. As each report lands: file it in docs/reviews/, book its hours row, merge the lane, drop its worktree and storage row
   (runs/p16/bin/land.py and finish.sh do it; both name a scratch folder that a reboot clears). Order: W1, C1, SD, C2, W3, P, W2, L4, QL, then the last steps in 3.
   At W1's merge its Makefile target goes into the macOS and Linux parts by hand; at W3's merge add host/netframe.c to the test list of all three parts.
   `make win64 test-host` on the PC still has to run on main (once, right after W3 is merged). A refused lazpy.4 state in lane SD is a stop for Guy.
3. Start C2 after C1, W2 after SD and W1, then P, then QL. Name the base commit in each dispatch. P waits for C2's answer to F5
   (a tag placed before the first frame): "no" means a host change first. W5 is split: W5a (below `Wireless`) then W5b.
   Last steps, briefs ready: docs/briefs/p16-stepb.md (part 1 = rehearsal lane, straight after W2: no core build from main between the two),
   p16-e.md, p16-w6.md, p16-l3.md (any time after L4), p16-r.md. Fill in each "Fill in before dispatch" table from the lane reports.
   Order: rehearsal, W5a, W5b, step B, E with W6, R. Rehearsal tree: patches 0021, 0022, 0023, 0025 in one tree and the checked-in export lists 12 -> 21 in one edit.
   One ABI bump 11, one live protocol bump 8, one core rebuild lazpy.5. Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. Legal conditions: docs/reviews/p16-ip-report.md.
4. Run tools/pushcheck.py after every commit that adds a brief or a report: home paths, six-group addresses and private words fail it.
5. Before any switch of the PC's shared install, tell its users first: a peer session has live sessions open there. Judge test-windows-live by its RESULT line.
   Main has local commits not pushed; no push and no release is granted for phase 16. Linux can only be proven by GitHub CI, so it needs a push grant:
   up to 5 pushes to a branch `linux-ci` (the first makes all phase 16 commits public). Ask Guy once, after the Mac and PC gates pass;
   in the same sitting ask whether the PC's shared install may switch to lazpy.5 after the review.
6. From a session that does not start in it: remove the merged worktree and branch end15, and drop its row (`storage_check.py --drop`).
   laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
7. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
8. The live progress page is the 12:06 version of 2026-12-22 (the 12:16 republish was refused): republish with the Linux merge; refused again, tell Guy.
9. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1610 to 1650.
- Phase 15 plan: docs/plans/phase-15.md; as-built review: docs/reviews/p15-asbuilt.md. The release: docs/status/lazpy/5-done/1400-release-v1-5-0.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
