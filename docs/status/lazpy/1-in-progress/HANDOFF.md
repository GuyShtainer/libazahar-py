<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 11:46 (main loop; phase 16: wave 1 running, seven builders, and the wave 2 and 3 briefs being written)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1630 C1 camera core patch 0021 (brief docs/briefs/p16-c1.md) | .claude/worktrees/p16-c1 | ae7dd226fdd3d6bb7 | sonnet | report in /tmp/libazahar-py-p16-c1-report.md |
| laz-1640 N tag file module and checker (brief docs/briefs/p16-n.md) | .claude/worktrees/p16-n | acc152992bd5d1715 | sonnet | report in /tmp/libazahar-py-p16-n-report.md |
| laz-1600 G picture reader, RAM check per session (brief docs/briefs/p16-g.md) | .claude/worktrees/p16-g | a62381535c5c0ba09 | sonnet | report in /tmp/libazahar-py-p16-g-report.md |
| laz-1600 H host ABI 11, camera and NFC calls (brief docs/briefs/p16-h.md) | .claude/worktrees/p16-h | afb10ba15ceae6f5b | sonnet | report in /tmp/libazahar-py-p16-h-report.md |
| laz-530 SD core patch 0025, state finds its SD folder (brief docs/briefs/p16-sd2.md) | .claude/worktrees/p16-sd | ae22d33786cc0974b | sonnet | report in /tmp/libazahar-py-p16-sd2-report.md |
| laz-1620 W1 wireless test app (brief docs/briefs/p16-w1.md) | .claude/worktrees/p16-w1 | a5a87fbd41a049155 | sonnet | report in /tmp/libazahar-py-p16-w1-report.md |
| laz-1650 L1 Linux host code, Makefile, tests (brief docs/briefs/p16-l1.md) | .claude/worktrees/p16-l1 | a8dfe4ba692bf8c67 | sonnet | report in /tmp/libazahar-py-p16-l1-report.md |
| laz-1600 briefs C2, P, QL | docs/briefs/ in the main checkout | a284227e0e382c8e3 | opus | report in /tmp/libazahar-py-p16-ra2-report.md |
| laz-1600 briefs W2, W3, L4, W5 | docs/briefs/ in the main checkout | a0b87f1072f22cf79 | opus | report in /tmp/libazahar-py-p16-rb2-report.md |

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. As each report lands: file it in docs/reviews/, book its hours row, merge the lane, drop its worktree and storage row.
   Merge order: N, G, W1, L1, C1, H, SD, C2, W3, P, W2, L4, QL, then the rehearsal tree, W5, step B, E and W6, R, F (plan part B section 7). At H's merge add
   the new guestev source file to the Linux list and run `make win64 test-host` on the PC. A refused lazpy.4 state in lane SD is a stop for Guy.
2. Start C2 after C1, W3 after H is merged, W2 after SD and W1, L4 after L1 is merged, P after N, G, H are merged, then QL. Fill <BASE> in each brief first.
   Rehearsal tree before W5: patches 0021, 0022, 0023, 0025 in one tree and the checked-in export lists 12 -> 21 in one edit.
   One ABI bump 11, one live protocol bump 8, one core rebuild lazpy.5. Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. Legal conditions: docs/reviews/p16-ip-report.md.
3. Run tools/pushcheck.py after every commit that adds a brief or a report: home paths, six-group addresses and private words fail it.
4. Before any switch of the PC's shared install, tell its users first: a peer session has live sessions open there. Judge test-windows-live by its RESULT line.
   Main has local commits not pushed; no push and no release is granted for phase 16. Linux can only be proven by GitHub CI, so it needs a push grant:
   up to 5 pushes to a branch `linux-ci`. Ask Guy once, after the Mac and PC gates pass.
5. From a session that does not start in it: remove the merged worktree and branch end15, and drop its row (`storage_check.py --drop`).
   laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
6. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
7. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1610 to 1650.
- Phase 15 plan: docs/plans/phase-15.md; as-built review: docs/reviews/p15-asbuilt.md. The release: docs/status/lazpy/5-done/1400-release-v1-5-0.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
