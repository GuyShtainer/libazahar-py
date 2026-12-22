<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 16:34 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600 lane QL: camera and tags on the command line and in live sessions, protocol 8, docs (docs/briefs/p16-ql.md, base ef0c101) | .claude/worktrees/p16-ql, output in runs/p16/ql | aedc716d436caa6f8 | opus | report /tmp/libazahar-py-p16-ql-report.md |
| laz-1600 lane reh: all phase 16 core patches in one tree, export lists 12 to 21, first build as lazpy.5, proofs B1-B5 (docs/briefs/p16-stepb.md part 1, base 20fdd3c) | .claude/worktrees/p16-reh, tree in runs/p16/reh, logs in runs/p16/stepb | a2c49a7632ef6955d | opus | report /tmp/libazahar-py-p16-reh-report.md |

Build no core from main until lane reh lands: patch 0023 is merged as it was written, against a tree without the camera and tag patches, so the patches on main do not apply as a set.

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Land QL: `git merge --no-ff --no-commit p16-ql`, then runs/p16/bin/finish.sh (usage in its head; it cleans the report first and stops on a private word), then the full suite once (step 5).
2. Land reh the same way with branch p16-reh, fast suite once, then fill `<CORE>` = runs/p16/reh/azahar_lazpy_libretro.dylib into docs/briefs/p16-w5a.md and p16-w5b.md and dispatch W5a.
   A refused lazpy.4 state in any lane is a stop for Guy.
3. VS Code reload for Sonnet 5.6 (Guy 2026-12-22: "using sonnet 5.6 for all sonnets"). This session's client is 2.1.353, where `sonnet` still means 5.5; 2.1.355 is installed. Guy was told how at 15:09 and 16:18.
   A reload stops the two agents above: wake them with SendMessage and their ids. Then check that a new sonnet agent's transcript says claude-sonnet-5-6. Start no sonnet lane before that; opus may take a build lane.
4. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): base 9f35e70 (before patch 0023), only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap
   and 15 GB of disk are free. Held at 16:33: memory 31 % free, swap 1.26 GB free, load 44. Name the base commit in each dispatch and fill in each "Fill in before dispatch" table.
5. `make build/mic-gate` before any full suite; until step B the suite also needs LAZ_OPTIONAL_INPUTS=sdopen_app. The full suite has not run since the camera, tag and Python merges: once after QL.
   Run tests/python/test_state.py once on a quiet Mac (numbers and why: laz-1600, the evidence line of 15:07).
6. Last steps, briefs ready: p16-w5a.md, p16-w5b.md, p16-stepb.md parts 2 and 3, p16-e.md, p16-w6.md, p16-l3.md (any time after L4), p16-r.md, all in docs/briefs/. Order: W5a, W5b, step B, E with W6, R.
   One live protocol bump 8 (QL), one core rebuild lazpy.5. Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. Legal conditions: docs/reviews/p16-ip-report.md.
7. Run tools/pushcheck.py after every commit that adds a brief or a report: home paths, six-group addresses and private words fail it.
8. Before any switch of the PC's shared install, tell its users first: a peer session has live sessions open there. Before the step B run on the PC, message the peer
   sessions that work there, and again when it ends: one of them builds in WSL there since 12-22 and was promised both. Judge test-windows-live by its RESULT line.
   Main has local commits not pushed; no push and no release is granted for phase 16. Linux can only be proven by GitHub CI, so it needs a push grant:
   up to 5 pushes to a branch `linux-ci` (the first makes all phase 16 commits public). Ask Guy once, after the Mac and PC gates pass;
   in the same sitting ask whether the PC's shared install may switch to lazpy.5 after the review.
9. The publishing tool refused the progress page twice at 16:29. Guy's yes is standing: run the republish command of docs/status/README.md again with every save, and do not ask him.
10. From a session that does not start in it: remove the merged worktree and branch end15, and drop its row (`storage_check.py --drop`).
   laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
11. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
12. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- Reload the VS Code window (step 3). It blocks the sonnet lanes: L4 and later ones.
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Lane reports: docs/reviews/p16-*-report.md (fix2 is the newest).
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
