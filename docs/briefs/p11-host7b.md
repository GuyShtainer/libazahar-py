# laz-1104: in-memory states (L2b, p11-host7 part 2) (lane p11-host7b, worktree .claude/worktrees/p11-host7, branch p11-host7, main 56f21cd)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read the golden rules for the language you touch (`~/.claude/c-golden-rules.md`, `~/.claude/python-golden-rules.md`).
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 2 (the D rows your lane
names), section 5 "Common rules", "Load policy", and your lane's section at line 487. Read only those.
Items: `docs/status/lazpy/*/<id>-*.md` (read, never move or edit: the main loop does).
Stop rule: if the code contradicts an anchor in your lane section, stop and report. Never commit on main; commit in
the lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs and builds that need the lock take it with `sh tools/maclock.sh wait p11-host7b 3600` and
`release p11-host7b` right after; the Mac is near load 60-90 from other sessions, so do all fake-based work first and the
emulator gates last in one batch. Timing/RSS gates run only at 1-minute load under 10, else mark them "deferred to
deploy" in the report. No PC work, no Windows DLL. Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11/p11-host7b/; delete working dirs and SD images when done. Storage map: the main loop mapped your worktree
and report (docs/storage/README.md).
Setup: the worktree .claude/worktrees/p11-host7 exists (branch p11-host7, part 1 merged). First `cd` there and `git merge --ff-only main` (main 56f21cd87b). Work and commit on branch p11-host7.
  Worktree build needs two git-ignored links: `ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/vendor vendor; ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/dl dl` (without dl/ MoltenVK fails to
  load: BootError "cannot load MoltenVK"). Then `make`. Core: `LAZ_CORE=/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build-core/azahar_lazpy_libretro.dylib`.

## Steps
1. The four commits in the lane section (host/rawstate.c pure + test_rawstate.c into TEST_SRC and WIN_TEST_SRC; app
   hash cached at boot; azh_state_mem_save/free/load + exports; worker ops raw_save/raw_load, Emulator.save_raw_state /
   load_raw_state, HOST-API.md, USING 10b "In-memory states"). Planted REDs first, shown red, then fixed. ABI stays 7.
2. Leave `__init__.py` exports and USING section 20 rows to the main loop.
3. **Gate**, once: `make test-host` (expect "0 failed"), `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`,
   then under the Mac lock the lane gate (60 frames after load_raw_state equal PNG hashes and log to the file route;
   frames_run equal). 100-cycle RSS: load rule.

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-host7b-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven. Reply in about 15 lines: verdict, the gate lines, findings or open items
one line each, the report path. Hand back once, after your gate has finished (wait for your own background run).
