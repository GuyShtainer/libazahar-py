<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 03:35 (main loop, night flag still on; Guy typed last at about 20:34)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600: the last older slow tests on the PC with core lazpy.5, test_state.py and the 8 files after it (log runs/p16/stepb/pc-slow3.log) | PC D:/lazpy/p8/p16-w, script runs/p16/stepb/pcgate/slow2.sh | main | opus | its last file line, or "== STOPPED" when the PC has no room |
| laz-1600: Mac rechecks and the first Linux build, when the Mac is quiet enough (steps 1 and 2) | main checkout | main | opus | each gate has its log line |

Cores lazpy.5: Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll. Old cores: runs/p16/core-lazpy4, D:/lazpy/p16/core-lazpy4.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. At a load under 10, still owed on the Mac: `bash runs/p16/stepb/gates.sh 1` (G1 was red only in its two load times, 3.50 and 2.74 s, limit 2.5, at load 32) and the same gate on the old core to compare; tests/python/test_state.py (6.84 s at load 50 in the full suite, its only red); the memory rows in test_reset_live.py and test_raw_state_live.py.
2. First real Linux build in a small virtual machine (docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap and 15 GB of disk are free. Then part two of docs/briefs/p16-l3.md (P5, P6, the last lines of linux.txt). Nothing Linux has compiled or run.
   `runs/p16/bin/quiet.sh` (background, from 22:40, up to 5 h) ends when step 1 or 2 can start; in a new session start it again.
3. The older slow tests on the PC: passed up to test_reset_live.py (item 1600, evidence of 2026-12-23), except four files the memory guard ended with no result: test_live_recipe_live.py, test_p11_live2a_live.py, test_p11_live2b_live.py, test_raw_state_live.py. Those need about 7 GB of free commit at the start; start them with `sh runs/p8/bin/pc runs/p16/stepb/pcgate p16-w slow4.sh test_live_recipe_live test_p11_live2a_live test_p11_live2b_live test_raw_state_live` once the PC has that room (slow4.sh waits for 7 GB). The rest is in Running now: every file must end rc 0 or 5 with no "NOT ALLOWED" skip (rc 127 is the guard, not a result); go on with `sh runs/p8/bin/pc runs/p16/stepb/pcgate p16-w slow2.sh <next file>`. Never lower its limits. test_pool_live.py (three and more copies) stays out.
4. Final records. Legal conditions: docs/reviews/p16-ip-report.md. laz-1660 stays open for the next release: licence credits (amiitool, bimg, glslang C interface, in the Windows notices too), and p16_core off the optional inputs of macos-live.yml and test-windows-live.yml once a release has lazpy.5.
5. Limits that hold for all of these: SlowStop at 05:00 on 2026-12-23, fully stopped by 08:00 (Guy, relayed by a peer session; a timer is set in this session), so start no job that cannot end before then. No push and no release is granted for phase 16, and the branch linux-ci is not pushed without Guy's word. Do not publish the camnfc and uds app files (an absolute build path is inside). After a commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt (last: 215 commits, 0 findings). tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line; small follow-up: that run is red on "NOT A PASS".
6. Before any switch of the PC's shared install, tell its users first. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
Done, do not repeat: the planned Windows gates (docs/reviews/p16-pc-report.md, peers told), the Linux scripts (p16-l3-report.md), the four C tests on Windows (p16-w4-report.md).
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents; `sonnet` was checked today and is claude-sonnet-5-6.

## Waiting on Guy (only what blocks a step above)
- (night) May up to 5 pushes go to a public branch `linux-ci` once the Mac and PC gates pass (Linux can only be proven by GitHub CI; the first push makes all phase 16 commits public), and may the PC's shared install switch to lazpy.5 after gates and review?
  He must say it in this project's own session. Relayed by a peer at 17:33, so both still wait: on the push he picked no option and typed "Github tests? We test, its done and we push"; on the switch he picked "Yes, switch it (Recommended)".
- Not blocking: the live progress page was last published 2026-12-22 19:38 (version 1797961062-bda0); at about 20:02 the publish script came back with an approval refusal and was not run again. docs/progress.html is current; Guy approves it, or runs `~/.claude/bin/republish.sh --apply --overwrite docs/progress.html <the page URL in docs/status/README.md>`.
- Step 3, the PC's memory: at 03:35 5.8 GB of commit was free (of 18.9), the run needs 6 to start a file and the four recipe and leak files about 7. Programs that are not ours hold it (OneDrive 2.1 GB, Explorer 1.4, qBittorrent 0.5, Brave). If the last files find no room: Guy closes OneDrive and Brave on the PC for about an hour, or the run waits for a day the PC has room.
- Not blocking: why Windows Explorer on the PC grew to 52.8 GB twice in two days is unknown; brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its open steps 1650 and 1660 (530, 1620, 1630 and 1640 are closed in 5-done); plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md; the as-built review docs/reviews/p16-r-report.md.
- Step B: docs/briefs/p16-stepb.md (part 2 steps 9 and 10, part 3 gates, stop conditions, rollback). Lane reports: docs/reviews/p16-*-report.md.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
