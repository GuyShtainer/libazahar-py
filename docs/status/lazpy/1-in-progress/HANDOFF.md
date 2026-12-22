<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 19:48 (main loop, night mode on)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600: step B gates G2 to G5 on the new Mac core (background task bsxc4pgs3, Mac lock name gates; logs runs/p16/stepb/g/; G1 is green but for its load time, see step 2) | repo root | main | opus | the task prints `== done` |
| laz-1600: lane e part two, Mac half: end-to-end checks 39 and 40, the golden (brief docs/briefs/p16-e.md, report /tmp/libazahar-py-p16-e2-report.md) | .claude/worktrees/p16-e2 from 2f9e699 | a547f4f5954ca9ec5 | sonnet | it reports |
| laz-1620: lane w6, Mac half: wireless in USING, README, STATUS, the Windows branch of N9 (brief docs/briefs/p16-w6.md, report /tmp/libazahar-py-p16-w6-report.md) | .claude/worktrees/p16-w6 from 2f9e699 | a6dc812218d79c627 | sonnet | it reports |

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. Done 19:45: core lazpy.5 is in build-core (sha256 and checks in laz-1600). The old core for peers is runs/p16/core-lazpy4.
2. The gates G1 to G5: `bash runs/p16/stepb/gates.sh` in the background (takes the Mac lock, the first red stops; one gate alone: its number as argument; logs runs/p16/stepb/g/). A refused lazpy.4 state is a stop for Guy. NOTICES.md is done. G1 at 19:46: only its two load times were red (3.50 and 2.74 s, limit 2.5, load 32): rerun `gates.sh 1` once at a load under 10, and once on the old core to compare.
3. G6, the full suite on main with the new core: `bash runs/p16/stepb/suite-main.sh` in the background (logs runs/p16/stepb/g6-*.log). Make every test app there first (why: laz-1600, lessons). With a load under 10 also run tests/python/test_state.py and the two memory rows (test_reset_live.py, test_raw_state_live.py); still owed.
4. PC half of step B: needs over 6 GB of free virtual memory there (see Waiting on Guy; read-only check: runs/p16/bin/pccommit.ps1 over ssh). Tell the peer session with the WSL job before the PC build and when done. Never touch WSL.
5. Lanes e2 and w6 do the Mac halves now (rows above); both take the Mac lock in turn. Merge each with runs/p16/bin/finish.sh. Their PC halves (p16-e.md step 5, p16-w6.md step 5) wait for step 4 and need fresh agents. Do not publish the camnfc and uds app files: an absolute build path is inside.
6. Then docs/briefs/p16-r.md (the as-built review), then the final records. Legal conditions: docs/reviews/p16-ip-report.md.
7. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap and 15 GB of disk are free. Then docs/briefs/p16-l3.md.
   Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents. `sonnet` should mean Sonnet 5.6: check that the first new sonnet agent's transcript says claude-sonnet-5-6 before starting more.
8. Fast suite on the PC: runs/p16/bin/pcfast through runs/p8/bin/pc. tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. After every commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt.
9. Main has local commits not pushed; no push and no release is granted for phase 16. Before any switch of the PC's shared install, tell its users first: live sessions are open there. Judge test-windows-live by its RESULT line.
10. laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
11. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-up: the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- The PC's Windows Explorer holds 52.8 GB of memory commit (pid 17284; 2 of 63.9 GB virtual left at 18:44; cause unknown, second time in two days). It is Guy's program: ask him to restart it (Task Manager, Windows Explorer, Restart) or the PC. It blocks step B's PC half.
- (night) May up to 5 pushes go to a public branch `linux-ci` once the Mac and PC gates pass (Linux can only be proven by GitHub CI; the first push makes all phase 16 commits public), and may the PC's shared install switch to lazpy.5 after gates and review?
  He must say it in this project's own session. Relayed by a peer at 17:33, so both still wait: on the push he picked no option and typed "Github tests? We test, its done and we push"; on the switch he picked "Yes, switch it (Recommended)".
- Not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Step B: docs/briefs/p16-stepb.md (part 2 steps 9 and 10, part 3 gates, stop conditions, rollback). Lane reports: docs/reviews/p16-*-report.md.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
