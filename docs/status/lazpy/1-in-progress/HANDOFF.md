<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 20:38 (main loop, night flag still on; Guy typed at about 20:34)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600: G6, the full suite on main with core lazpy.5 (runs/p16/stepb/suite-main.sh, output runs/p16/stepb/g6.log) | main checkout, Mac lock g6 | main | - | g6.log ends with "== done" |
| laz-1600: the as-built review on the Mac state (brief docs/briefs/p16-r.md, A = 5cfb22f, B = main at 20:33; report /tmp/libazahar-py-p16-r-report.md) | read-only | a10680bc272a66992 | opus | it reports |
| laz-1600: the Windows core build (runs/p16/stepb/pc-build-core.sh, log runs/p16/stepb/pc-build.log) | PC, D:/lazpy/p16/r5/tree | main | - | the log ends with "== done" or "failed" (about 13 min) |

Lanes e2 and w6 are merged (Mac halves). The Mac core lazpy.5 is in build-core; the old core for peers is runs/p16/core-lazpy4.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. The PC is back (restarted 20:36 on Guy's word, that one restart only): 11.6 of 18.5 GB virtual free, display OK, page file only 2.7 GB, so check runs/p16/bin/pccommit.ps1 before each job. The peers "3DS MCP" and "3DP" were told at the build's start; tell them once when our PC work is done.
2. PC half of step B (docs/briefs/p16-stepb.md, part 2 step 9): the build row above (commit 87cd326). Right when the log shows "tarball sha256 ok", "applied 25 patches, 0 rejects", version 2126.2-lazpy.5 and "== done". Under 4 GB of free RAM use `build 2` in runs/p16/stepb/pcbuild/build.sh. Never touch WSL. Then gates W1 to W3 (part 3).
3. Then fresh sonnet lanes for docs/briefs/p16-e.md step 5 and p16-w6.md step 5 (the N9 Windows branch has never run; its planted red is owed there), and the fast suite there (runs/p16/bin/pcfast through runs/p8/bin/pc). Two emulator copies at most on the PC.
4. While G6 runs: no merge, no test edit on main. When it ends: 0 failed and only known skips, or look at each red alone. Write its lines into item 1600.
5. When the review reports: land it with `runs/p16/bin/finish.sh r - a10680bc272a66992 1600 opus review ...` (its head comment lists the arguments), rule on each finding, fix round by sonnet lanes; a second opus look only on a blocker's fix. A core fix means a new core build on both machines, so prefer Python or the host.
6. At a load under 10, still owed: `bash runs/p16/stepb/gates.sh 1` (G1 was red only in its two load times, 3.50 and 2.74 s, limit 2.5, at load 32) and the same gate on the old core to compare; tests/python/test_state.py; the memory rows in test_reset_live.py and test_raw_state_live.py.
7. Do not publish the camnfc and uds app files: an absolute build path is inside.
8. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap (1.0 at 20:32) and 15 GB of disk are free. Then docs/briefs/p16-l3.md.
9. Final records. Legal conditions: docs/reviews/p16-ip-report.md. laz-1660 stays open for the next release notes (licence credits: amiitool, bimg, glslang C interface).
10. No push and no release is granted for phase 16. After a commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt. tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line; small follow-up: that run is red on "NOT A PASS".
11. Before any switch of the PC's shared install, tell its users first. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents; `sonnet` was checked today and is claude-sonnet-5-6.

## Waiting on Guy (only what blocks a step above)
- (night) May up to 5 pushes go to a public branch `linux-ci` once the Mac and PC gates pass (Linux can only be proven by GitHub CI; the first push makes all phase 16 commits public), and may the PC's shared install switch to lazpy.5 after gates and review?
  He must say it in this project's own session. Relayed by a peer at 17:33, so both still wait: on the push he picked no option and typed "Github tests? We test, its done and we push"; on the switch he picked "Yes, switch it (Recommended)".
- Not blocking: the live progress page was last published 2026-12-22 19:38 (version 1797961062-bda0); at about 20:02 the publish script came back with an approval refusal. docs/progress.html is current.
- Not blocking: why Windows Explorer on the PC grew to 52.8 GB twice in two days is unknown; brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Step B: docs/briefs/p16-stepb.md (part 2 steps 9 and 10, part 3 gates, stop conditions, rollback). Lane reports: docs/reviews/p16-*-report.md.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
