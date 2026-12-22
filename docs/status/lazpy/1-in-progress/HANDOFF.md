<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 18:51 (main loop, night mode on)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600: the full suite on main + lazpy.5 pins, with the rehearsal core (runs/p16/stepb/suite-freeze.sh; logs sf-*.log beside it) | .claude/worktrees/p16-freeze, tip b572ebc | main | opus | it prints "== done" |

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Read the suite's result. Green (test_state_boot under load is the known exception): merge p16-freeze into main by hand (named paths, evidence in laz-1600, hours row, storage row and worktree removed). Never merge into main while a suite imports main's files.
2. Step B step 9 of docs/briefs/p16-stepb.md: warn the peer sessions once, then `nice -n 10 sh tools/build-core.sh --build` in the repo root, in the background, under the lock tools/maclock.sh, with no other build or emulator run beside it (30 to 45 min).
3. Step 10 (identity, NOTICES.md through tools/mknotices.py), then the gates G1 to G6 of part 3. Both lazpy.4 cores are kept in runs/p16/core-lazpy4, the Windows one also on the PC in D:/lazpy/p16/core-lazpy4. A refused lazpy.4 state in any lane is a stop for Guy.
4. The PC half needs over 6 GB of free virtual memory there (see Waiting on Guy; read-only check: runs/p16/bin/pccommit.ps1 over ssh). Tell the peer session with the WSL job before the PC build and when done. Never touch WSL.
5. Part two of lane e uses the app files in runs/p16/e/apps (apps.sha256 beside them). Do not publish the camnfc and uds ones: an absolute build path is inside.
6. Then docs/briefs/p16-e.md (part two: checks 39 and 40, the golden, the PC) with p16-w6.md, then p16-r.md (the as-built review), then the final records. Name the base commit in each dispatch and fill in each "Fill in before dispatch" table. Legal conditions: docs/reviews/p16-ip-report.md.
7. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap and 15 GB of disk are free. Then p16-l3.md.
   Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. After the restart `sonnet` should mean Sonnet 5.6 (extension 2.1.355): check that the first new sonnet agent's transcript says claude-sonnet-5-6 before starting more.
8. Run tests/python/test_state.py once on a quiet Mac (why: laz-1600, the evidence line of 15:07). Fast suite on the PC: runs/p16/bin/pcfast through runs/p8/bin/pc. Until step B's freeze tests/gate_f2.py fails its symbols check on lazpy.4 and
   tools/release_check.py fails on the v1.5.0 folder: both are right, do not fix them. After every commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt.
9. Main has local commits not pushed; no push and no release is granted for phase 16 (questions below). Before any switch of the PC's shared install, tell its users first: live sessions are open there. Judge test-windows-live by its RESULT line.
10. laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
11. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- The PC's Windows Explorer holds 52.8 GB of memory commit (pid 17284; 2 of 63.9 GB virtual left at 18:17; cause unknown, second time in two days). It is Guy's program: ask him to restart it (Task Manager, Windows Explorer, Restart) or the PC. It blocks step B's PC half.
- (night) May up to 5 pushes go to a public branch `linux-ci` once the Mac and PC gates pass (Linux can only be proven by GitHub CI; the first push makes all phase 16 commits public), and may the PC's shared install switch to lazpy.5 after gates and review?
  He must say it in this project's own session. Relayed by a peer at 17:33, so both still wait: on the push he picked no option and typed "Github tests? We test, its done and we push"; on the switch he picked "Yes, switch it (Recommended)".
- Not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Lane reports: docs/reviews/p16-*-report.md.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
