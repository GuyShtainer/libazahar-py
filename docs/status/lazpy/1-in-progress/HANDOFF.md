<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 11:09 (main loop; phase 16: both plan parts being written, wireless spike running)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-530 reproduce no new SD file after a restore, find the cause | p16-sd, .claude/worktrees/p16-sd | a25814a39680e8274 | sonnet | report in /tmp/libazahar-py-p16-*-report.md |
| laz-1660 missing amiitool notice, fix lane | p16-nt, .claude/worktrees/p16-nt | a07748023fc7d89ca | sonnet | report in /tmp/libazahar-py-p16-*-report.md |
| laz-1620 wireless spike (throwaway; owns runs/p9/devcore-mac) | p16-ws, .claude/worktrees/p16-ws | a148723f227b5f96a | sonnet | report in /tmp/libazahar-py-p16-*-report.md |
| laz-1600 plan part B (wireless, Linux, SD fix) | read-only | ac2ac09fefa0ba9e8 | opus | plan in /tmp/libazahar-py-p16-plan-b.md |
| laz-1600 plan part A (camera, NFC, small follow-ups) | read-only | ae095bb0fbec3e6f2 | opus | plan in /tmp/libazahar-py-p16-plan-a.md |

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. As each report lands: copy it into docs/reviews/, add or drop its storage row, book its hours row, act on what blocks another lane. Briefs: docs/briefs/p16-facts.md, p16-wireless.md.
2. When both plan parts are in: act on the spike and SD verdicts, then one Opus review of both parts (also the USING sentence "No network socket is
   opened"), an Opus revision, then the build. One ABI bump 11, one live protocol bump 8, one core rebuild lazpy.5.
   Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents at a time. The legal conditions in docs/reviews/p16-ip-report.md bind every lane.
3. laz-530 may merge before the plan if its fix is outside the core and its gate passes.
4. Before any switch of the PC's shared install, tell its users first: a peer session has live sessions open there. Judge test-windows-live by its RESULT line.
   Main has local commits not pushed; no push and no release is granted for phase 16. Linux can only be proven by GitHub CI, so it needs a push grant.
5. From a session that does not start in it: remove .claude/worktrees/end15 and branch end15 (merged), and drop its row (`storage_check.py --drop`).
6. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
7. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-ups for the plan to take in: RAM_PER_COPY_GB (0.6)
   looks low (item 1510), an open frame reported in the next host ABI (item 1500), the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1610 to 1650.
- Phase 15 plan: docs/plans/phase-15.md; as-built review: docs/reviews/p15-asbuilt.md. The release: docs/status/lazpy/5-done/1400-release-v1-5-0.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
