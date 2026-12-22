<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 20:45 (main loop, night flag still on; Guy typed at about 20:34)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600: G6, the full suite on main with core lazpy.5 (runs/p16/stepb/suite-main.sh, output runs/p16/stepb/g6.log; the three fast parts passed 434, 444, 525; the slow part since 20:37) | main checkout, Mac lock g6 | main | - | g6.log ends with "== done" |
| laz-1600: the Windows core build (runs/p16/stepb/pc-build-core.sh, log runs/p16/stepb/pc-build.log, started 20:38) | PC, D:/lazpy/p16/r5/tree, holds pc.lock | main | - | the log ends with "== done" or "failed" (about 13 min) |
| laz-1600: fix round of the as-built review, S1, S2, N1-N4, N8, N9 (brief docs/briefs/p16-rfix.md) | .claude/worktrees/p16-rfix | a5de94300fd7ab007 | sonnet | report /tmp/libazahar-py-p16-rfix-report.md |

The Mac core lazpy.5 is in build-core; the old core for peers is runs/p16/core-lazpy4.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Windows core build done: right when its log shows "tarball sha256 ok", "applied 25 patches, 0 rejects", version 2126.2-lazpy.5 and "== done". Then `bash runs/p16/stepb/pc-gate.sh 123 > runs/p16/stepb/pc-gate.log 2>&1` in the background: W1 make check and host tests, W2 the DLL (21 names, version, no key strings), W3 gate_c "28 passed, 0 failed" and phase 13 "31/32 PASS, 1 SKIP, 0 FAIL", golden equal. It checks free memory (3.8 GB RAM, 6 GB commit; the page file is only 2.7 GB since the restart at 20:36) and has a memory guard. Not run yet. Never touch WSL.
2. tests/gate_c.py could never run on Windows (pass_fds, nice, no .exe). The ported copy is runs/p16/stepb/pcgate/patch/tests/gate_c.py and goes over the shipped tree. After G6: copy it to tests/, run it on the Mac ("28 passed, 0 failed", under the Mac lock) and tests/python/test_c_checks.py, commit, delete the patch folder.
3. Then `bash runs/p16/stepb/pc-gate.sh 4` (the fast suite there), and fresh sonnet lanes for docs/briefs/p16-e.md step 5 and p16-w6.md step 5 (the N9 Windows branch has never run; its planted red is owed there). Also owed there, from the review's table: gate_p16_c.py with 13 rows, old states made by the Windows lazpy.4 core, live sessions with drive letters and a space. Two emulator copies at most on the PC. When our PC work is done tell the peers "3DS MCP" and "3DP" once.
4. While G6 runs: no merge, no test edit on main. When it ends: 0 failed and only known skips, or look at each red alone. Write its lines into item 1600.
5. Fix round reports: `git merge --no-ff --no-commit p16-rfix`, then `runs/p16/bin/finish.sh rfix p16-rfix a5de94300fd7ab007 1600 sonnet build ...` (its head comment lists the arguments). No second opus look: the review had no blocker.
6. At a load under 10, still owed: `bash runs/p16/stepb/gates.sh 1` (G1 was red only in its two load times, 3.50 and 2.74 s, limit 2.5, at load 32) and the same gate on the old core to compare; tests/python/test_state.py; the memory rows in test_reset_live.py and test_raw_state_live.py.
7. Do not publish the camnfc and uds app files: an absolute build path is inside.
8. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap (1.0 at 20:32) and 15 GB of disk are free. Then docs/briefs/p16-l3.md.
9. Final records. Legal conditions: docs/reviews/p16-ip-report.md. laz-1660 stays open for the next release: licence credits (amiitool, bimg, glslang C interface, in the Windows notices too), and p16_core off the optional inputs of macos-live.yml and test-windows-live.yml once a release has lazpy.5.
10. No push and no release is granted for phase 16. After a commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt. tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line; small follow-up: that run is red on "NOT A PASS".
11. Before any switch of the PC's shared install, tell its users first. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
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
