<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 18:42 (main loop, night mode on)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
The main loop runs two scripts in the background since 18:25 and 18:41; the second waits for the first one's Mac lock.

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1620 lane w5b, the Wireless class, branch tip 13b6a01: `runs/p16/w5b/gate.sh` (gate.log; reds, fast suite and live run 1 done, live run 2 and the p13, p15 live files left) | .claude/worktrees/p16-w5b; draft report runs/p16/w5b/report-final.md | main | opus | live run 2 and p13, p15 green |
| laz-1620 `runs/p16/w5b/fixcheck.sh`: the corrected N14 and N3 tests green, their planted faults red | the fixed files are in runs/p16/w5b/fix-tree/tests/python (test_p16_wireless_live.py, test_p16_slots.py), not committed | main | opus | 2 green, 2 RED (fixgreen-*.log, fixred-*.log) |

Ready and not merged: branch p16-freeze, tip 39ce476 (.claude/worktrees/p16-freeze, on top of 13b6a01): lazpy.5 in the pins and the release check, and an old core now fails the live tests.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. When both scripts are done and right: copy the two fixed test files from fix-tree into the p16-w5b worktree, commit them there, run test_p16_slots.py once more, delete fix-tree. If the session died, run either script again with bash in the background.
2. Land w5b (item 1620): fill in RESULT_FIX and RESULT_GATE in the draft report, copy it to /tmp/libazahar-py-p16-w5b-report.md. Put its agent id a02f86052749bca26 in the first row above (and take out the second row), take out its partial hours row, merge with `--no-ff --no-commit`,
   add the code map rows (wireless.py, the live test file; the kept lobby state in runs/p16/w5b/keep), then runs/p16/bin/finish.sh.
3. Then the full suite on main: `make build/mic-gate`, `bash runs/p16/bin/suite.sh` in the background (takes the Mac lock). Never merge into main while it runs: it imports main's Python files.
4. Part two of lane e uses the app files in runs/p16/e/apps (apps.sha256 beside them). testapp-sdopen there was rebuilt in main; its .3dsx is byte-identical to the lane one. Do not publish the camnfc and uds ones: an absolute build path is inside.
5. p16-freeze: merge the new p16-w5b tip into it, run the fast suite there (the host build and its tests are green, logs runs/p16/stepb/freeze-*.log), then merge it.
6. Step B, the rest of part 2 (steps 8 to 10) and part 3 (gates G1 to G6) of docs/briefs/p16-stepb.md: both lazpy.4 cores are kept in runs/p16/core-lazpy4 (copy the .dll to the PC's D:/lazpy/p16/core-lazpy4 before any build there), warn the peer sessions once, then the Mac build `nice -n 10 sh tools/build-core.sh --build` under the lock.
   The PC half needs over 6 GB of free virtual memory there (see Waiting on Guy; read-only check: runs/p16/bin/pccommit.ps1 over ssh). Tell the peer session with the WSL job before the PC build and when done. Never touch WSL.
   A refused lazpy.4 state in any lane is a stop for Guy.
7. Then docs/briefs/p16-e.md (part two: checks 39 and 40, the golden, the PC) with p16-w6.md, then p16-r.md (the as-built review), then the final records. Name the base commit in each dispatch and fill in each "Fill in before dispatch" table. Legal conditions: docs/reviews/p16-ip-report.md.
8. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap and 15 GB of disk are free. Then p16-l3.md.
   Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. After the restart `sonnet` should mean Sonnet 5.6 (extension 2.1.355): check that the first new sonnet agent's transcript says claude-sonnet-5-6 before starting more.
9. Run tests/python/test_state.py once on a quiet Mac (why: laz-1600, the evidence line of 15:07). Fast suite on the PC: runs/p16/bin/pcfast through runs/p8/bin/pc. Until step B's freeze tests/gate_f2.py fails its symbols check on lazpy.4 and
   tools/release_check.py fails on the v1.5.0 folder: both are right, do not fix them. After every commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt.
10. Main has local commits not pushed; no push and no release is granted for phase 16 (questions below). Before any switch of the PC's shared install, tell its users first: live sessions are open there. Judge test-windows-live by its RESULT line.
11. laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
12. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- The PC's Windows Explorer holds 52.8 GB of memory commit (pid 17284; 2 of 63.9 GB virtual left at 18:17; cause unknown, second time in two days). It is Guy's program: ask him to restart it (Task Manager, Windows Explorer, Restart) or the PC. It blocks step B's PC half.
- (night) May up to 5 pushes go to a public branch `linux-ci` once the Mac and PC gates pass (Linux can only be proven by GitHub CI; the first push makes all phase 16 commits public), and may the PC's shared install switch to lazpy.5 after gates and review?
  He must say it in this project's own session. Relayed by a peer at 17:33, so both still wait: on the push he picked no option and typed "Github tests? We test, its done and we push"; on the switch he picked "Yes, switch it (Recommended)".
- Not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Lane reports: docs/reviews/p16-*-report.md; lane w5b's is under runs/p16/w5b/.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
