<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 21:15 (main loop, night flag still on; Guy typed at about 20:34)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600: PC gate W3 again on the new Windows core, now with the test apps' .elf files (`runs/p16/stepb/pc-gate.sh 3`, log runs/p16/stepb/pc-gate.log, started 21:14) | PC, D:/lazpy/p8/p16-w, holds pc.lock | main | - | the log ends with "== done" or "== STOPPED" |

Cores lazpy.5: Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll. Old cores: runs/p16/core-lazpy4, D:/lazpy/p16/core-lazpy4.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. W3 is right with "gate_c: 28 passed, 0 failed" (already seen once, 21:13) and phase 13 "31/32 PASS, 1 SKIP, 0 FAIL", golden equal. W1 and W2 are green (runs/p16/stepb/pc-gate-2.log): make check, 308441 host checks, 40 exports equal, 21 names, version 2126.2-lazpy.5, 0 key strings. A check that is still red with the .elf files there is a real finding: read out/e13.log on the PC. Write the result into item 1600.
2. `bash runs/p16/stepb/pc-gate.sh 4 > runs/p16/stepb/pc-gate-4.log 2>&1` in the background: the fast suite on the PC, 0 failed and only skips that skips_check knows.
3. One fresh sonnet lane with docs/briefs/p16-pc.md (all owed Windows rows: core gate, camera, tags, live, states, wireless, end to end 33 to 40, the N9 socket check, drive letters with a space). First `git worktree add -b p16-pc .claude/worktrees/p16-pc main`, link vendor, dl and build-core, a storage row for the worktree and for runs/p16/pc, and the main sha in the brief. Two emulator copies at most on the PC, never touch WSL.
4. When our PC work is done tell the peers "3DS MCP" and "3DP" once.
5. At a load under 10, still owed on the Mac: `bash runs/p16/stepb/gates.sh 1` (G1 was red only in its two load times, 3.50 and 2.74 s, limit 2.5, at load 32) and the same gate on the old core to compare; tests/python/test_state.py (6.84 s at load 50 in the full suite, its only red); the memory rows in test_reset_live.py and test_raw_state_live.py.
6. Do not publish the camnfc and uds app files: an absolute build path is inside.
7. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap (1.2 at 21:01) and 15 GB of disk are free. Then docs/briefs/p16-l3.md.
8. Final records. Legal conditions: docs/reviews/p16-ip-report.md. laz-1660 stays open for the next release: licence credits (amiitool, bimg, glslang C interface, in the Windows notices too), and p16_core off the optional inputs of macos-live.yml and test-windows-live.yml once a release has lazpy.5.
9. No push and no release is granted for phase 16. After a commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt (last: 191 commits, 0 findings). tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line; small follow-up: that run is red on "NOT A PASS".
10. Before any switch of the PC's shared install, tell its users first. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents; `sonnet` was checked today and is claude-sonnet-5-6.

## Waiting on Guy (only what blocks a step above)
- (night) May up to 5 pushes go to a public branch `linux-ci` once the Mac and PC gates pass (Linux can only be proven by GitHub CI; the first push makes all phase 16 commits public), and may the PC's shared install switch to lazpy.5 after gates and review?
  He must say it in this project's own session. Relayed by a peer at 17:33, so both still wait: on the push he picked no option and typed "Github tests? We test, its done and we push"; on the switch he picked "Yes, switch it (Recommended)".
- Not blocking: the live progress page was last published 2026-12-22 19:38 (version 1797961062-bda0); at about 20:02 the publish script came back with an approval refusal and was not run again. docs/progress.html is current; Guy approves it, or runs `~/.claude/bin/republish.sh --apply --overwrite docs/progress.html <the page URL in docs/status/README.md>`.
- Not blocking: why Windows Explorer on the PC grew to 52.8 GB twice in two days is unknown; brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md; the as-built review docs/reviews/p16-r-report.md.
- Step B: docs/briefs/p16-stepb.md (part 2 steps 9 and 10, part 3 gates, stop conditions, rollback). Lane reports: docs/reviews/p16-*-report.md.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
