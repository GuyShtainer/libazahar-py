# laz-1109 + test app hooks: title info and the opt-in test app hooks (L3a) (lane p11-app, worktree .claude/worktrees/p11-app, branch p11-app from main 773860621f)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read the golden rules for the language you touch (`~/.claude/c-golden-rules.md`, `~/.claude/python-golden-rules.md`).
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 2 (design, the D rows
your lane names), section 5 "Common rules", "Load policy", and your lane's section at line 415. Read only those.
Items: `docs/status/lazpy/4-not-started/<id>-*.md` (read, never move or edit: the main loop does).
Review it answers: docs/reviews/phase-11-plan-review.md (only the findings your lane section cites).
Stop rule: if the code contradicts an anchor in your lane section, stop and report. Never commit on main; commit in
the lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs, core or test-app builds take the Mac lock with `sh tools/maclock.sh wait p11-app 3600`
and `release p11-app` right after; the Mac is near load 90 from other sessions, so do all fake-based work first and the
emulator gates last in one batch. Timing/RSS gates run only at 1-minute load under 10, else mark them "deferred to
deploy" in the report. No PC work, no Windows DLL. Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
<MAIN>/runs/p11/p11-app/ (MAIN = the main checkout); delete test SD images and stage copies when done. Storage map:
docs/storage/README.md; the main loop already mapped your worktree, run folder and report.
Setup: worktree exists (`cd .claude/worktrees/p11-app`). Build the host there with `make` as runners.md says; use the
main checkout's core (`LAZ_CORE=<MAIN>/build-core/azahar_lazpy_libretro.dylib`) and test app (`<MAIN>/build/testapp.3dsx`).

## Steps
1. The three commits in the lane section (title.py + TitleInfo + Emulator.title; the `info` subcommand + USING 2a;
   the opt-in hooks cheatword / kbd / motion in testapp/source). Planted REDs first, then fixed.
2. Build the test app with `make testapp` under the Mac lock (runners.md line ~11). Do not copy it into the main
   checkout: deploy D1 does. The golden test file tests/python/test_p11_golden.py comes from lane p11-gold on main;
   if it is not on main yet when you gate, run your "no key = no hook" check by comparing a default run's log of your
   new app against the main checkout's build/testapp.3dsx (log lines minus time, PNG hashes) and say so.
3. Leave `__init__.py` exports and USING section 20 rows to the main loop.
4. **Gate**, once: `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`, then the lane gate (title of
   build/testapp.3dsx is "lazpy test app"; each hook logs when its key is set; default run unchanged).

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-app-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven (deferred timing gates; the PC runs in deploy). Reply in about 15 lines:
verdict, the gate lines, findings or open items one line each, the report path.
