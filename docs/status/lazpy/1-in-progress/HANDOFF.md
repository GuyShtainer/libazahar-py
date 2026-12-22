<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 17:43 (main loop, stopped for a VS Code restart)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
Nothing runs. Three branches hold work that is not merged; all are committed and clean. A peer session passed on Guy's word at 17:40: "Lets tell all session to stop, learn handoff and progress."; he restarts VS Code and starts the work again himself.

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1620 lane w5a, FINISHED and green: the Python base for wireless, tip 9a1ebb5 | .claude/worktrees/p16-w5a; report /tmp/libazahar-py-p16-w5a-report.md, copy runs/p16/w5a/report.md | afabc7be15b52768f | opus | landed (step 2) |
| laz-1620 lane w5b, HALF DONE: the Wireless class, tip 0e6d5d6 (holds w5a too). 55 fast tests pass; the 16 live tests never ran | .claude/worktrees/p16-w5b; brief docs/briefs/p16-w5b.md; report runs/p16/w5b/report-partial.md | a02f86052749bca26 | opus | live file green twice, report in /tmp |
| laz-1600 lane e part one, HALF DONE: checks 33 to 38, tip abc1f49. Fast suite 1337 passed; the checks never ran on an emulator | .claude/worktrees/p16-e; brief docs/briefs/p16-e.md; report runs/p16/e/report-partial.md | a8246b33b9adcb725 | opus | both runs green, report in /tmp |

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Full suite on main: runs/p16/main-suite.log. If it has a SUITE_RC line, read the end of it. If not, it was cut by the restart at about 86 % with no failure so far: run `bash runs/p16/bin/suite.sh` in the background (about 40 min, takes the Mac lock;
   `make build/mic-gate` first; if a stale lock is left, `sh tools/maclock.sh status`). Do not merge into main while it runs: it imports main's Python files. It needs LAZ_OPTIONAL_INPUTS=sdopen_app until step B (the script sets it).
2. Land w5a: delete its /tmp line from docs/storage/in-use.tsv, `git merge -q --no-ff --no-commit p16-w5a`, add the three `docs/map/code.md` bullets from the end of its report, then runs/p16/bin/finish.sh (usage in its head; it now works from any session), item 1620.
   Extra paths: python/libazahar/{_net_router,_cfg,_client,_host,_slots,_worker,emulator,errors}.py tests/python/{test_p16_wireless,test_p16_slots,fakeworker}.py. If /tmp was cleared, copy the report back from runs/p16/w5a/report.md first. The p16-w5b branch holds w5a already.
3. Finish lane w5b and lane e part one: one opus agent each (or wake the old ones with SendMessage if this same session goes on). Both need the Mac lock, so they take turns. Give the agent its brief, its partial report and its worktree.
   w5b: `sh runs/p16/w5b/go1.sh` in the background, then reds.py, then the gate (exact commands in the partial report). e: `bash runs/p16/e/runs.sh quick r1 r2 mac1 mac2 p13 > runs/p16/e/runs.log 2>&1`; keep its build folder, do not commit tests/data/p16-golden.json.
   Do not publish the camnfc and uds test apps built in lane e: their files contain an absolute build path.
4. Small `live do` fix on main: the command-line `live do` and `live shot` (python/libazahar/live.py, `session._do_reply` and `session.call("shot")`) skip `_need_flag_protocol`, which Python's do() and shot() call. Add a test that goes RED without it (model: tests/python/test_p12_live.py:113-124).
5. Land e (item 1600) and w5b (item 1620) with finish.sh. Then in one commit: `__init__.py` exports `Wireless` and `WirelessResult`, the workflow `LAZ_OPTIONAL_INPUTS` lines and skip-list lines from w5b's report. Before finish.sh drop storage rows whose path is gone, or it stops half way.
6. Step B, parts 2 and 3 of docs/briefs/p16-stepb.md: the one core rebuild (lazpy.5), Mac and PC. Starts when w5a and w5b are merged and w5b's live file is green twice on runs/p16/reh/azahar_lazpy_libretro.dylib (sha256 starts 70d118f8).
   The PC half needs over 6 GB of free virtual memory there (see Waiting on Guy; read-only check: runs/p16/bin/pccommit.ps1 over ssh). At 17:36 the peer session with the WSL job left the PC to us; still tell it before the build and when done. Never touch WSL.
   A refused lazpy.4 state in any lane is a stop for Guy.
7. Then docs/briefs/p16-e.md (part two: checks 39 and 40, the golden, the PC) with p16-w6.md, then p16-r.md (the as-built review), then the final records. Name the base commit in each dispatch and fill in each "Fill in before dispatch" table. Legal conditions: docs/reviews/p16-ip-report.md.
8. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap and 15 GB of disk are free. Then p16-l3.md.
   Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. After the restart `sonnet` should mean Sonnet 5.6 (extension 2.1.355): check that the first new sonnet agent's transcript says claude-sonnet-5-6 before starting more.
9. Run tests/python/test_state.py once on a quiet Mac (why: laz-1600, the evidence line of 15:07). Fast suite on the PC: runs/p16/bin/pcfast through runs/p8/bin/pc. Until step B's freeze tests/gate_f2.py fails its symbols check on lazpy.4 and
   tools/release_check.py fails on the v1.5.0 folder: both are right, do not fix them. After every commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt.
10. Main has local commits not pushed; no push and no release is granted for phase 16 (questions below). Before any switch of the PC's shared install, tell its users first: live sessions are open there. Judge test-windows-live by its RESULT line.
11. From a session that does not start in it: remove the merged worktree and branch end15, and drop its row (`storage_check.py --drop`).
   laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
12. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- The PC's Windows Explorer holds 52.8 GB of memory commit (pid 17284; 1.9 of 63.9 GB virtual left at 17:36; cause unknown, second time in two days). It is Guy's program: ask him to restart it (Task Manager, Windows Explorer, Restart) or the PC. It blocks step B's PC half.
- (night) May up to 5 pushes go to a public branch `linux-ci` once the Mac and PC gates pass (Linux can only be proven by GitHub CI; the first push makes all phase 16 commits public), and may the PC's shared install switch to lazpy.5 after gates and review?
  He must say it in this project's own session. Relayed by a peer at 17:33, so both still wait: on the push he picked no option and typed "Github tests? We test, its done and we push"; on the switch he picked "Yes, switch it (Recommended)".
- Not blocking: the live progress page may be behind docs/progress.html (the publish tool refused twice at 17:30, "needs its own approval"). brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Lane reports: docs/reviews/p16-*-report.md; the three branches above have theirs under runs/p16/.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
