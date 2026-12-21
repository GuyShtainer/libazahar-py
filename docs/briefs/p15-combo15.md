# laz-1500: the `combo` live step and live protocol 7 (lane combo15, worktree .claude/worktrees/combo15, branch combo15 from published main d9fd2c4)

**Do not start before v1.5.0 is published** (done 2026-12-22 00:56) and `d9fd2c4` above is filled with origin/main. Model: sonnet.

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read the Python golden rules. Commands: `docs/map/runners.md`. Plan: `docs/plans/phase-15.md`, sections 2 (D1-D5), 3 (tests 1-7) and 4 (L1).
Review it answers: `docs/reviews/p15-review.md` (all taken in the plan; do not read it unless a step is unclear).
Stop rule: the plan's line anchors were read before the release. Re-check each one first; a moved line is fine, code that
contradicts the plan is a stop and a report. Never commit on main; commit in the lane per step, always before the gate.
The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac. Pure tests need no lock; anything that starts the emulator takes the Mac lock (`tools/maclock.sh`). Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` first; stop and report below 8 GB free. All run output in ONE folder
runs/p15/combo15/ of the main checkout; delete test SD images and unpacked cores when done.
Setup: `git worktree add -b combo15 .claude/worktrees/combo15 d9fd2c4`, then link vendor, dl and build-core from the main checkout.

## Steps
1. Do L1 steps 1-3 of section 4 in order: the step and its parser, protocol 7, then the tests that pin protocol 6.
   The closing grep of step 3 must print nothing.
2. Docs, L1 step 4: only the `combo` row, the notes of D1 and the protocol paragraph of USING.md. Another lane edits
   other USING.md rows at the same time, so do not reflow the file.
3. Write tests 1-6 and test 7. Test 7 needs the probe test app and the emulator: write it and check that it collects.
   The main loop runs it after the merge.
4. **Gate**, once, with a Python that has pytest (`/usr/local/bin/python3` on this Mac): the test files you touched, then
   each planted fault of section 3 for your tests, one at a time (RED, then reverted). Expect 0 failed and every fault RED.
   The fast suite is the main loop's, after the merge.

## Hand-back
Write the full report to `/tmp/libazahar-py-combo15-report.md`: commits, the gate lines word for word, every planted fault
RED or SURVIVED, what stays unproven (an emulator run is never a hardware pass). Reply in about 15 lines: verdict, the
gate lines, open items one line each, the report path.
