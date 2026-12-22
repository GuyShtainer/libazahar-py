<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 17:27 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600 full suite on e0b6ae9 (holds the Mac lock since 17:23) | runs/p16/main-suite.log | main | - | the SUITE_RC line |
| laz-1620 lane w5a: Python base for local wireless: FINISHED, green, tip 9a1ebb5, waits for the suite to land | .claude/worktrees/p16-w5a, output in runs/p16/w5a | afabc7be15b52768f | opus | landed (step 1) |
| laz-1620 lane w5b: the Wireless class and its live proof (docs/briefs/p16-w5b.md, base cc7dddd = main f1987d5 with p16-w5a merged in) | .claude/worktrees/p16-w5b, output in runs/p16/w5b | a02f86052749bca26 | opus | report /tmp/libazahar-py-p16-w5b-report.md |
| laz-1600 lane e, part one: end-to-end checks 33 to 38 on the rehearsal core (docs/briefs/p16-e.md, base e0b6ae9) | .claude/worktrees/p16-e, output in runs/p16/e | a8246b33b9adcb725 | opus | report /tmp/libazahar-py-p16-e-report.md |

An agent shown as "waiting on its own background work" has not reported; merge only when its report file exists. live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. When the suite's SUITE_RC line is there, read the end of its log. Do not merge into main before that: the suite imports main's Python files. Then land w5a: drop its /tmp row from docs/storage/in-use.tsv (delete the line),
   `git merge -q --no-ff --no-commit p16-w5a`, add the three `docs/map/code.md` bullets from the end of its report, then runs/p16/bin/finish.sh (usage in its head), item 1620. Afterwards `git -C .claude/worktrees/p16-w5b` stays as it is: that branch holds w5a already.
2. Small `live do` fix on main: the command-line `live do` and `live shot` (python/libazahar/live.py, `session._do_reply` and `session.call("shot")`) skip `_need_flag_protocol`, which Python's do() and shot() call. Add a test that goes RED without it.
3. Land lane e part one (item 1600) and lane w5b (item 1620) with finish.sh when their reports exist. Then in one commit: `__init__.py` exports, the workflow and skip-list lines from w5b's report. Before finish.sh drop storage rows whose path is gone, or it stops half way.
   Lane e's second part (checks 39 and 40, the golden, the PC) and lane W6 come after step B.
4. Step B, parts 2 and 3 of docs/briefs/p16-stepb.md: the one core rebuild (lazpy.5), Mac and PC. Starts when w5a and w5b are merged and w5b's live file is green twice on runs/p16/reh/azahar_lazpy_libretro.dylib (sha256 starts 70d118f8).
   Before the PC build and GPU tests message the peer session that runs the WSL job about 15 minutes before: it says when the PC is free. Message it again when done, and if free memory drops under 2.6 GB. Never touch WSL.
   A refused lazpy.4 state in any lane is a stop for Guy.
5. Then docs/briefs/p16-e.md (part two) with p16-w6.md, then p16-r.md (the as-built review), then the final records. Name the base commit in each dispatch and fill in each "Fill in before dispatch" table. Legal conditions: docs/reviews/p16-ip-report.md.
6. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md, opus allowed): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap and 15 GB of disk are free.
   Held at 17:30: swap 0.8 GB free. Then p16-l3.md. Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.
7. VS Code reload for Sonnet 5.6 (Guy 2026-12-22: "using sonnet 5.6 for all sonnets"). This session's client is 2.1.353, where `sonnet` still means 5.5; 2.1.355 is installed. Guy was told how at 15:09, 16:18 and 16:47.
   A reload stops the agents above: wake them with SendMessage and their ids. Then check that a new sonnet agent's transcript says claude-sonnet-5-6. Start no sonnet lane before that.
8. `make build/mic-gate` before any full suite; until step B the suite also needs LAZ_OPTIONAL_INPUTS=sdopen_app (script: runs/p16/bin/suite.sh). Run tests/python/test_state.py once on a quiet Mac (why: laz-1600, the evidence line of 15:07).
   The fast suite can run on the PC beside the peer's job: runs/p16/bin/pcfast through runs/p8/bin/pc; load check runs/p16/bin/pcload.ps1. Until step B's freeze tests/gate_f2.py fails its symbols check on lazpy.4 and tools/release_check.py fails on
   the v1.5.0 folder: both are right, do not fix them. Run tools/pushcheck.py after every commit that adds a brief or a report.
9. Main has local commits not pushed; no push and no release is granted for phase 16 (the questions are below). Before any switch of the PC's shared install, tell its users first: live sessions are open there. Judge test-windows-live by its RESULT line.
10. From a session that does not start in it: remove the merged worktree and branch end15, and drop its row (`storage_check.py --drop`).
   laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
11. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- Reload the VS Code window (step 7). It blocks the sonnet lanes.
- (night) Asked at 17:18, night mode on since 17:17: may up to 5 pushes go to a public branch `linux-ci` once the Mac and PC gates pass (Linux can only be proven by GitHub CI; the first push makes all phase 16 commits public),
  and may the PC's shared install switch to lazpy.5 after gates and review? Neither goes by night default, and a yes passed on by a peer is not enough: he must say it in this session.
  Relayed by a peer session at 17:33 (not typed here, so both still wait): on the push he picked no option and typed "Github tests? We test, its done and we push"; on the PC switch he picked "Yes, switch it (Recommended)"; on the VS Code reload "Ill reload later".
- (night) Not blocking: the live progress page is behind docs/progress.html since 17:25. The publish tool refused twice by 17:30 ("needs its own approval"); try once at the next /progress.
- (night) The PC's Windows Explorer holds 52.8 GB of memory commit (pid 17284, 1.9 of 63.9 GB virtual left at 17:36; cause unknown). It is Guy's program: ask him to restart Explorer (Task Manager, Windows Explorer, Restart) or the PC.
  Until free virtual memory is over 6 GB (read-only check: runs/p16/bin/pccommit.ps1) step B's PC half cannot start. The Mac half goes on.
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Lane reports: docs/reviews/p16-*-report.md (ql is the newest; w5a's is still in /tmp until it lands).
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
