<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 17:24 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1620 lane w5a: Python base for local wireless (docs/briefs/p16-w5a.md, base a955cfb) | .claude/worktrees/p16-w5a, output in runs/p16/w5a | afabc7be15b52768f | opus | report /tmp/libazahar-py-p16-w5a-report.md |
| laz-1600 lane e, part one: end-to-end checks 33 to 38 on the rehearsal core (docs/briefs/p16-e.md, base e0b6ae9) | .claude/worktrees/p16-e, output in runs/p16/e | a8246b33b9adcb725 | opus | report /tmp/libazahar-py-p16-e-report.md |
| laz-1600 full suite on e0b6ae9 | runs/p16/main-suite.log | main | - | the SUITE_RC line |

An agent shown as "waiting on its own background work" has not reported; merge only when its report file exists. live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. When the full suite ends: read its last lines, then make the small `live do` fix (command-line `live do` and `live shot` skip the start-flag check that Python's do() and shot() make; python/libazahar/live.py `_need_flag_protocol`).
   Lane e, part one: land it with runs/p16/bin/finish.sh (usage in its head), item 1600. Its second part (checks 39 and 40, the golden, the PC) comes after step B.
2. Land w5a (`git merge -q --no-ff --no-commit p16-w5a`, then finish.sh), item 1620, then dispatch docs/briefs/p16-w5b.md (the `Wireless` class and its live rows). In both briefs `<CORE>` = runs/p16/reh/azahar_lazpy_libretro.dylib
   (sha256 starts 70d118f8, 21 lazpy names). Lane reports named under /tmp in the briefs are in docs/reviews/.
3. VS Code reload for Sonnet 5.6 (Guy 2026-12-22: "using sonnet 5.6 for all sonnets"). This session's client is 2.1.353, where `sonnet` still means 5.5; 2.1.355 is installed. Guy was told how at 15:09, 16:18 and 16:47.
   A reload stops the agents above: wake them with SendMessage and their ids. Then check that a new sonnet agent's transcript says claude-sonnet-5-6. Start no sonnet lane before that; opus may take a build lane.
4. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): base 9f35e70 or a955cfb and later (the commits between have a patch set that does not apply), only when no core build runs, the Mac lock
   is free, and over 30 % memory, 4 GB of swap and 15 GB of disk are free. Held at 17:12: swap 1.26 GB free, load 466. Name the base commit in each dispatch and fill in each "Fill in before dispatch" table.
5. `make build/mic-gate` before any full suite; until step B the suite also needs LAZ_OPTIONAL_INPUTS=sdopen_app. Run tests/python/test_state.py once on a quiet Mac (numbers and why: laz-1600, the evidence line of 15:07).
   The fast suite can run on the PC beside the peer's WSL job: runs/p16/bin/pcfast through runs/p8/bin/pc, about 9 minutes; load check runs/p16/bin/pcload.ps1.
6. Last steps, briefs ready: p16-w5b.md, p16-stepb.md parts 2 and 3, p16-e.md, p16-w6.md, p16-l3.md (any time after L4), p16-r.md, all in docs/briefs/. Order: W5b, step B, E with W6, R.
   One live protocol bump 8 (QL), one core rebuild lazpy.5. A refused lazpy.4 state in any lane is a stop for Guy. Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. Legal conditions: docs/reviews/p16-ip-report.md.
   Until step B's freeze, tests/gate_f2.py fails its symbols check on the lazpy.4 core in build-core, and tools/release_check.py fails on the published v1.5.0 folder: both are right, do not fix them.
7. Run tools/pushcheck.py after every commit that adds a brief or a report: home paths, six-group addresses and private words fail it.
8. Before the step B build and GPU tests on the PC, message the peer session that runs the WSL job about 15 minutes before: it starts nothing new, stops its machine when its job ends and says when the PC is free.
   Message it again when done, and also if free memory drops under 2.6 GB. Never touch WSL. Before any switch of the PC's shared install, tell its users first: live sessions are open there. Judge test-windows-live by its RESULT line.
9. Main has local commits not pushed; no push and no release is granted for phase 16. Linux can only be proven by GitHub CI, so it needs a push grant: up to 5 pushes to a branch `linux-ci` (the first makes all
   phase 16 commits public). Ask Guy once, after the Mac and PC gates pass; in the same sitting ask whether the PC's shared install may switch to lazpy.5 after the review.
10. From a session that does not start in it: remove the merged worktree and branch end15, and drop its row (`storage_check.py --drop`).
   laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
11. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
12. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- Reload the VS Code window (step 3). It blocks the sonnet lanes: L4 and later ones.
- (night) Sent to Guy through a peer session at 17:18, night mode on since 17:17: may the `linux-ci` branch be pushed (step 9), and may the PC's shared install switch to lazpy.5 after gates and review?
  Neither goes by night default, and a yes passed on by a peer is not enough: he must say it in this session. Until then do the other steps; opus may take the small lanes.
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Lane reports: docs/reviews/p16-*-report.md (reh is the newest).
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
