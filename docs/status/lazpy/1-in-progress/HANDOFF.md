<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 13:11 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1630 C1 camera core patch 0021 (brief docs/briefs/p16-c1.md) | .claude/worktrees/p16-c1 | ae7dd226fdd3d6bb7 | sonnet | report in /tmp/libazahar-py-p16-c1-report.md |
| laz-530 SD core patch 0025, state finds its SD folder (brief docs/briefs/p16-sd2.md) | .claude/worktrees/p16-sd | ae22d33786cc0974b | sonnet | report in /tmp/libazahar-py-p16-sd2-report.md |
| laz-1600 HF fixes from the host code review (brief docs/briefs/p16-hf.md) | .claude/worktrees/p16-hf | a175e5ac97b81fa2f | opus | report in /tmp/libazahar-py-p16-hf-report.md |

C1 and SD show as "completed" while they wait for their own builds or the Mac lock; they are done only when their report file exists.

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. VS Code reload for Sonnet 5.6 (Guy 2026-12-22: "using sonnet 5.6 for all sonnets"). This session's client is 2.1.353, where `sonnet` still means 5.5; 2.1.355 is installed and gives 5.6 after
   Guy reloads the window. Tell him when C1, SD and HF have landed (he was told to wait for that word); start no sonnet lane before the reload. After it, check that a new agent's transcript says claude-sonnet-5-6.
   Then, on the merged main, the full suite once: LAZ_CORE_OLD and LAZ_CORE set as in docs/map/runners.md (the last run stopped at 32 %; test_idle_ends_the_session_and_the_holder flakes under load).
2. As each report lands: file it in docs/reviews/, book its hours row, merge the lane, drop its worktree and storage row
   (runs/p16/bin/land.py and finish.sh do it; both name a scratch folder that a reboot clears; drop the report's own /tmp storage row first).
   Merge order: C1, SD, HF, C2, P, W2, L4, QL, then the last steps in 4. SD ends with a commit named `wiring:`; wire `old4_core` in tests/python/conftest.py then.
   A refused lazpy.4 state in lane SD is a stop for Guy.
3. Start: L4, the first real Linux build in a small virtual machine (brief docs/briefs/p16-l4.md, base = main), only when no core build runs, the Mac lock is free,
   over 30 % memory is free and 15 GB of disk. C2 after C1; W2 after SD; P after HF and C2 with its answer to F5
   (a tag placed before the first frame): "no" means a host change first; then QL. Name the base commit in each dispatch.
   Once HF is on main: `make win64 test-host` on the PC, once.
4. Last steps, briefs ready: docs/briefs/p16-stepb.md (part 1 = rehearsal lane, straight after W2: no core build from main between the two),
   p16-w5a.md, p16-w5b.md, p16-e.md, p16-w6.md, p16-l3.md (any time after L4), p16-r.md. Fill in each "Fill in before dispatch" table from the lane reports.
   Order: rehearsal, W5a, W5b, step B, E with W6, R. Rehearsal tree: patches 0021, 0022, 0023, 0025 in one tree and the checked-in export lists 12 -> 21 in one edit.
   One ABI bump 11 (done), one live protocol bump 8 (lane QL), one core rebuild lazpy.5. Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. Legal conditions: docs/reviews/p16-ip-report.md.
5. Run tools/pushcheck.py after every commit that adds a brief or a report: home paths, six-group addresses and private words fail it.
6. Before any switch of the PC's shared install, tell its users first: a peer session has live sessions open there. Judge test-windows-live by its RESULT line.
   Main has local commits not pushed; no push and no release is granted for phase 16. Linux can only be proven by GitHub CI, so it needs a push grant:
   up to 5 pushes to a branch `linux-ci` (the first makes all phase 16 commits public). Ask Guy once, after the Mac and PC gates pass;
   in the same sitting ask whether the PC's shared install may switch to lazpy.5 after the review.
7. From a session that does not start in it: remove the merged worktree and branch end15, and drop its row (`storage_check.py --drop`). Worktree p16-ws goes once W2 has taken its patch.
   laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
8. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
9. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- Reload the VS Code window once told that the running lanes are in (step 1).
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1610 to 1650.
- Phase 15 plan: docs/plans/phase-15.md; as-built review: docs/reviews/p15-asbuilt.md. The release: docs/status/lazpy/5-done/1400-release-v1-5-0.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
