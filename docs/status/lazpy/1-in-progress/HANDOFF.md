<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 16:20 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600 lane P: Python camera and tag calls (docs/briefs/p16-p.md, base 87e9d67) | .claude/worktrees/p16-p, notes in runs/p16/p/notes.md | a0e36a4eef17368bf | opus | report /tmp/libazahar-py-p16-p-report.md; code committed (tip 26a7084), its last gate runs (runs/p16/p/gate-*.log); shown "completed" while it waits |
| laz-1600 lane fix2: three small wireless fixes from the re-check (docs/briefs/p16-fix2.md, base 72e22c5) | .claude/worktrees/p16-fix2, notes in runs/p16/fix/fix2 | af2a091120c6a3902 | opus | report /tmp/libazahar-py-p16-fix2-report.md |

Finished and not merged on purpose: branch p16-w2 (wireless core patch 0023 with the review's fixes, tip 72e22c5, moves with lane fix2). It clashes with the camera patch in two list files, so
merging it stops every core build from main. Merge it right before the rehearsal lane; the version that fits is ready (docs/briefs/p16-stepb.md step 2).

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. VS Code reload for Sonnet 5.6 (Guy 2026-12-22: "using sonnet 5.6 for all sonnets"). This session's client is 2.1.353, where `sonnet` still means 5.5; 2.1.355 is installed. Guy was told at 15:09 how.
   A reload stops the two agents above: wake them with SendMessage and their ids. Then check that a new sonnet agent's transcript says claude-sonnet-5-6. Start no sonnet lane before that.
2. Land P: `git merge --no-ff --no-commit p16-p`, then runs/p16/bin/finish.sh (usage in its head; it cleans the report first and stops on a private word).
   Then fix2: `finish.sh fix2 p16-fix2 ...` for the report only; its branch p16-w2 stays unmerged and must not be deleted. A refused lazpy.4 state in any lane is a stop for Guy.
3. Then QL (docs/briefs/p16-ql.md; opus while step 1 is open) and L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md). L4 only before p16-w2 is merged, when no core build runs, the Mac lock is
   free, over 30 % memory, 4 GB of swap and 15 GB of disk are free. Held at 16:15: swap had 0.96 GB left of 21.5 and the load was 46. Name the base commit in each dispatch and fill in each "Fill in before dispatch" table.
4. Run tests/python/test_state.py once on a quiet Mac (numbers and why: laz-1600, the evidence line of 15:07). `make build/mic-gate` before any full suite; until step B the suite also needs
   LAZ_OPTIONAL_INPUTS=sdopen_app.
5. Last steps, briefs ready: docs/briefs/p16-stepb.md (part 1 = the rehearsal lane, straight after merging p16-w2: no core build from main between the two), p16-w5a.md, p16-w5b.md, p16-e.md,
   p16-w6.md, p16-l3.md (any time after L4), p16-r.md. Order: rehearsal, W5a, W5b, step B, E with W6, R. Rehearsal tree: patches 0021, 0022, 0023, 0025 in one tree and the checked-in export lists
   12 -> 21 in one edit. One live protocol bump 8 (QL), one core rebuild lazpy.5. Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. Legal conditions: docs/reviews/p16-ip-report.md.
6. Run tools/pushcheck.py after every commit that adds a brief or a report: home paths, six-group addresses and private words fail it.
7. Before any switch of the PC's shared install, tell its users first: a peer session has live sessions open there. Before the step B run on the PC, message the peer
   sessions that work there, and again when it ends: one of them builds in WSL there since 12-22 and was promised both. Judge test-windows-live by its RESULT line.
   Main has local commits not pushed; no push and no release is granted for phase 16. Linux can only be proven by GitHub CI, so it needs a push grant:
   up to 5 pushes to a branch `linux-ci` (the first makes all phase 16 commits public). Ask Guy once, after the Mac and PC gates pass;
   in the same sitting ask whether the PC's shared install may switch to lazpy.5 after the review.
8. From a session that does not start in it: remove the merged worktree and branch end15, and drop its row (`storage_check.py --drop`).
   laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
9. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
10. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- Reload the VS Code window (step 1). It blocks the sonnet lanes: L4 and the rehearsal.
- Progress page not republished since 2026-12-22 15:58: the publish was refused by the permission check at 16:18 on 12-22; it needs Guy's yes.
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Lane reports: docs/reviews/p16-*-report.md (recheck is the newest).
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
