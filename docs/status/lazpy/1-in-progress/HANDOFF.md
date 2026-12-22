<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 20:02 (main loop, night mode on)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now

| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600: lane e part two, Mac half: end-to-end checks 39 and 40, the golden (brief docs/briefs/p16-e.md, report /tmp/libazahar-py-p16-e2-report.md) | .claude/worktrees/p16-e2 from 2f9e699 | a547f4f5954ca9ec5 | sonnet | it reports |
| laz-1620: lane w6, Mac half: wireless in USING, README, STATUS, the Windows branch of N9 (brief docs/briefs/p16-w6.md, report /tmp/libazahar-py-p16-w6-report.md) | .claude/worktrees/p16-w6 from 2f9e699 | a6dc812218d79c627 | sonnet | it reports |

The Mac core lazpy.5 is in build-core; its gates G2 to G5 are green (laz-1600, evidence). The old core for peers is runs/p16/core-lazpy4.
live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. When a lane reports: read its report, look at its diff, then `git merge --no-ff --no-commit p16-<lane>` on main and runs/p16/bin/finish.sh (its head comment lists the arguments; lane names e2 and w6). Lane w6 hands over skip-list lines for N3 on Windows: wire them in the merge. Do not publish the camnfc and uds app files: an absolute build path is inside.
2. After both merges, G6: `bash runs/p16/stepb/suite-main.sh` in the background (logs runs/p16/stepb/g6-*.log). Do not merge or edit tests while it runs. The guest apps in build/ were current at 20:00; make them again if an app's source changed.
3. At a load under 10, still owed: `bash runs/p16/stepb/gates.sh 1` (G1 was red only in its two load times, 3.50 and 2.74 s, limit 2.5, at load 32) and the same gate on the old core to compare; tests/python/test_state.py; the memory rows in test_reset_live.py and test_raw_state_live.py.
4. The as-built review, docs/briefs/p16-r.md (opus, once): it wants the PC halves of e and w6 first. If the PC is still blocked when step 2 is green, take it on the Mac state and say so in its table; the PC rows then get a short check of their own.
5. PC half of step B (docs/briefs/p16-stepb.md, part 2 step 9 and part 3): needs over 6 GB of free virtual memory there (1.9 at 20:01; read-only check: runs/p16/bin/pccommit.ps1 over ssh). Tell the peer session with the WSL job before the PC build and when done. Never touch WSL. Then fresh agents for p16-e.md step 5 and p16-w6.md step 5, and the fast suite there (runs/p16/bin/pcfast through runs/p8/bin/pc).
6. L4 (first real Linux build in a small virtual machine, docs/briefs/p16-l4.md): only when no core build runs, the Mac lock is free, and over 30 % memory, 4 GB of swap (0.9 at 20:01) and 15 GB of disk are free. Then docs/briefs/p16-l3.md.
7. Final records. Legal conditions: docs/reviews/p16-ip-report.md. laz-1660 stays open for the next release notes (licence credits: amiitool, bimg, glslang C interface).
8. No push and no release is granted for phase 16. After a commit that adds a brief or a report run tools/pushcheck.py with runs/p16/bin/needles.txt. tools/release_check.py fails on the v1.5.0 folder: right, do not fix it. Judge test-windows-live by its RESULT line; small follow-up: that run is red on "NOT A PASS".
9. Before any switch of the PC's shared install, tell its users first: live sessions are open there. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check. If the macOS save-state leak check fails again, find the cause; do not raise the limit.
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents; `sonnet` was checked today and is claude-sonnet-5-6.

## Waiting on Guy (only what blocks a step above)
- The PC's Windows Explorer holds 52.8 GB of memory commit (pid 17284; the same at 18:44 and 20:01, 1.9 of 63.9 GB virtual left; cause unknown, second time in two days). It is Guy's program: ask him to restart it (Task Manager, Windows Explorer, Restart) or the PC. It blocks step 5.
- (night) May up to 5 pushes go to a public branch `linux-ci` once the Mac and PC gates pass (Linux can only be proven by GitHub CI; the first push makes all phase 16 commits public), and may the PC's shared install switch to lazpy.5 after gates and review?
  He must say it in this project's own session. Relayed by a peer at 17:33, so both still wait: on the push he picked no option and typed "Github tests? We test, its done and we push"; on the switch he picked "Yes, switch it (Recommended)".
- Not blocking: the live progress page is not republished since 2026-12-22 19:38 (version 1797961062-bda0). At about 20:02 the publish script came back with an approval refusal and was not run again. docs/progress.html is current; Guy approves it, or runs `~/.claude/bin/republish.sh --apply --overwrite docs/progress.html <the page URL in docs/status/README.md>`.
- Not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1620 to 1660; plans docs/plans/phase-16-a.md and phase-16-b.md; rulings docs/briefs/p16-rev.md.
- Step B: docs/briefs/p16-stepb.md (part 2 steps 9 and 10, part 3 gates, stop conditions, rollback). Lane reports: docs/reviews/p16-*-report.md.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
