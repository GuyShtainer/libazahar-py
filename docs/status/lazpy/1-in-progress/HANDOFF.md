<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 22:41 (main loop, night flag still on; Guy typed last at about 20:34)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600: lane w4, the four fake-core C tests on Windows and Linux (docs/briefs/p16-w4.md) | .claude/worktrees/p16-w4, branch p16-w4 from 8b79136; the PC, compile only | a4c89de02bdecd525 | sonnet | report /tmp/libazahar-py-p16-w4-report.md |
| laz-1600: Mac rechecks and the first Linux build, when the Mac is quiet enough (steps 3 and 5) | main checkout | main | opus | each gate has its log line |

Cores lazpy.5: Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll. Old cores: runs/p16/core-lazpy4, D:/lazpy/p16/core-lazpy4.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. The Windows half of phase 16 is done (item 1600, 21:33 to 21:56; docs/reviews/p16-pc-report.md) and the peers are told. Do not repeat it.
2. Lane l3 part one is merged (docs/reviews/p16-l3-report.md): the Linux build script and workflow exist, and nothing Linux has run. The branch linux-ci is not pushed without Guy's word.
   When lane w4 hands back: read its diff, merge with --no-ff --no-commit, land with `runs/p16/bin/finish.sh w4 p16-w4 <agent id> 1600 sonnet build ...`.
3. At a load under 10, still owed on the Mac: `bash runs/p16/stepb/gates.sh 1` (G1 was red only in its two load times, 3.50 and 2.74 s, limit 2.5, at load 32) and the same gate on the old core to compare; tests/python/test_state.py (6.84 s at load 50 in the full suite, its only red); the memory rows in test_reset_live.py and test_raw_state_live.py.
4. Do not publish the camnfc and uds app files: an absolute build path is inside.
5. `runs/p16/bin/quiet.sh` (background, up to 5 h) ends when steps 3 or 5 can start. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap (1.0 at 22:39) and 15 GB of disk are free. Then part two of docs/briefs/p16-l3.md (P5, P6, the last lines of linux.txt).
6. Final records. Legal conditions: docs/reviews/p16-ip-report.md. laz-1660 stays open for the next release: licence credits (amiitool, bimg, glslang C interface, in the Windows notices too), and p16_core off the optional inputs of macos-live.yml and test-windows-live.yml once a release has lazpy.5.
7. No push and no release is granted for phase 16. After a commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt (last: 208 commits, 0 findings). tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line; small follow-up: that run is red on "NOT A PASS".
8. Before any switch of the PC's shared install, tell its users first. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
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
