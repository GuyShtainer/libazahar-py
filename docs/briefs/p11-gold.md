# laz-1100 step 0: golden digests of a default run from the phase 10 build (exit gate 4) (lane p11-gold, worktree .claude/worktrees/p11-gold, branch p11-gold from main 773860621f)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read the golden rules for the language you touch (`~/.claude/c-golden-rules.md`, `~/.claude/python-golden-rules.md`).
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 2 (design, the D rows
your lane names), section 5 "Common rules", "Load policy", and your lane's section at line 63. Read only those.
Items: `docs/status/lazpy/4-not-started/<id>-*.md` (read, never move or edit: the main loop does).
Review it answers: docs/reviews/phase-11-plan-review.md (only the findings your lane section cites).
Stop rule: if the code contradicts an anchor in your lane section, stop and report. Never commit on main; commit in
the lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs, core or test-app builds take the Mac lock with `sh tools/maclock.sh wait p11-gold 3600`
and `release p11-gold` right after; the Mac is near load 90 from other sessions, so do all fake-based work first and the
emulator gates last in one batch. Timing/RSS gates run only at 1-minute load under 10, else mark them "deferred to
deploy" in the report. No PC work, no Windows DLL. Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
<MAIN>/runs/p11/p11-gold/ (MAIN = the main checkout); delete test SD images and stage copies when done. Storage map:
docs/storage/README.md; the main loop already mapped your worktree, run folder and report.
Setup: worktree exists (`cd .claude/worktrees/p11-gold`). Build the host there with `make` as runners.md says; use the
main checkout's core (`LAZ_CORE=<MAIN>/build-core/azahar_lazpy_libretro.dylib`) and test app (`<MAIN>/build/testapp.3dsx`).

## Steps
1. Read plan section 1 gate 4 and section 7 step 0, and tests/python/test_determinism.py (how a default test-app run's
   log is read: `dh.log_of`). Define one default run: boot <MAIN>/build/testapp.3dsx with the phase 10 host and the
   main checkout's core, fixed seed as test_determinism uses, 600 frames, screenshots at frames 300 and 600.
2. Write tests/python/test_p11_golden.py (marked slow, needs the emulator) that does that run and compares: the test
   app log lines minus their time fields, and the sha256 of each PNG, against tests/data/p11-golden.json. A
   `--record`-style env switch (LAZ_P11_GOLDEN_RECORD=1) writes the JSON instead of comparing.
3. Record tests/data/p11-golden.json from the phase 10 build in your worktree (built from BASE, which is phase 10
   code) with the main checkout's test app. Run the record twice and compare: if the two records differ, find which
   field varies (time? frame count?) and exclude it with a comment, or stop and report.
4. Planted RED: change one byte of the expected JSON (or one log line), show the test fails, restore.
5. **Gate**, once, under the Mac lock: the golden test passes twice in a row against the recorded JSON; the
   Mac fast tier `nice -n 10 python3 -m pytest -q -m "not slow" tests/python` still passes (known load flakes listed).

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-gold-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven (deferred timing gates; the PC runs in deploy). Reply in about 15 lines:
verdict, the gate lines, findings or open items one line each, the report path.
