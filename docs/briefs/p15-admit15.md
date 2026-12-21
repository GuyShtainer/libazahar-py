# laz-1510: live admission on Windows also checks free commit memory (lane admit15, worktree .claude/worktrees/admit15, branch admit15 from published main d9fd2c4)

**Do not start before v1.5.0 is published** (done 2026-12-22 00:56) and `d9fd2c4` above is filled with origin/main. Model: sonnet.

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read the Python golden rules. Commands: `docs/map/runners.md`. Plan: `docs/plans/phase-15.md`, sections 2 (D8-D9), 3 (tests 13, 16) and 4 (L2b).
Review it answers: `docs/reviews/p15-review.md` (all taken in the plan; do not read it unless a step is unclear).
Stop rule: the plan's line anchors were read before the release. Re-check each one first; a moved line is fine, code that
contradicts the plan is a stop and a report. Never commit on main; commit in the lane per step, always before the gate.
The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac. Pure tests need no lock; anything that starts the emulator takes the Mac lock (`tools/maclock.sh`). Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` first; stop and report below 8 GB free. All run output in ONE folder
runs/p15/admit15/ of the main checkout; delete test SD images and unpacked cores when done.
Setup: `git worktree add -b admit15 .claude/worktrees/admit15 d9fd2c4`, then link vendor, dl and build-core from the main checkout.

## Steps
1. L2b step 1: `free_commit_gb()`, its test seam, and the comparison after the RAM one. Constant: D8's
   placeholder (2 GB + 0.6 GB); the PC lane measures one session and the main loop puts that number in.
2. L2b step 2: the spawn test that also runs on the Mac must set both seams in its passing case.
3. L2b step 3: stat before the link in `_live_sd.py`, test 16, then decide on the `time.sleep(1)` in test_live_exits.py.
   It was added on 2026-12-21 for the Windows failure this step cures; keep it if anything still needs it.
4. Docs, L2b step 4: USING.md and runners.md at the lines named.
5. **Gate**, once, with a Python that has pytest (`/usr/local/bin/python3` on this Mac): the test files you touched, then
   each planted fault of section 3 for your tests, one at a time (RED, then reverted). Expect 0 failed and every fault RED.
   The fast suite is the main loop's, after the merge.

## Hand-back
Write the full report to `/tmp/libazahar-py-admit15-report.md`: commits, the gate lines word for word, every planted fault
RED or SURVIVED, what stays unproven (an emulator run is never a hardware pass). Reply in about 15 lines: verdict, the
gate lines, open items one line each, the report path.
