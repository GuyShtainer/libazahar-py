# laz-1110: live batch parity: until, drag, do --audio, threads, live protocol number (L4) (lane p11-live, worktree .claude/worktrees/p11-live, branch p11-live from main 773860621f)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read the golden rules for the language you touch (`~/.claude/c-golden-rules.md`, `~/.claude/python-golden-rules.md`).
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 2 (design, the D rows
your lane names), section 5 "Common rules", "Load policy", and your lane's section at line 440. Read only those.
Items: `docs/status/lazpy/4-not-started/<id>-*.md` (read, never move or edit: the main loop does).
Review it answers: docs/reviews/phase-11-plan-review.md (only the findings your lane section cites).
Stop rule: if the code contradicts an anchor in your lane section, stop and report. Never commit on main; commit in
the lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs, core or test-app builds take the Mac lock with `sh tools/maclock.sh wait p11-live 3600`
and `release p11-live` right after; the Mac is near load 90 from other sessions, so do all fake-based work first and the
emulator gates last in one batch. Timing/RSS gates run only at 1-minute load under 10, else mark them "deferred to
deploy" in the report. No PC work, no Windows DLL. Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
<MAIN>/runs/p11/p11-live/ (MAIN = the main checkout); delete test SD images and stage copies when done. Storage map:
docs/storage/README.md; the main loop already mapped your worktree, run folder and report.
Setup: worktree exists (`cd .claude/worktrees/p11-live`). Build the host there with `make` as runners.md says; use the
main checkout's core (`LAZ_CORE=<MAIN>/build-core/azahar_lazpy_libretro.dylib`) and test app (`<MAIN>/build/testapp.3dsx`).

## Steps
1. The four commits in the lane section. Planted REDs first, then fixed.
2. Leave USING section 20 rows to the main loop. Do not touch D:\lazpy\live or any PC session.
3. **Gate**, once: `nice -n 10 python3 -m pytest -q -m "not slow" tests/python` and tests/python/test_p11_live_steps.py
   with the fake holder; then under the Mac lock the one live drag test and the until test from the lane section
   (live slow tests need `LAZ_CORE=<MAIN>/build-core/azahar_lazpy_libretro.dylib`).

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-live-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven (deferred timing gates; the PC runs in deploy). Reply in about 15 lines:
verdict, the gate lines, findings or open items one line each, the report path.
