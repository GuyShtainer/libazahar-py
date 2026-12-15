# laz-1106 + laz-1107: cheat file and keyboard text (L3b) (lane p11-bootx, worktree .claude/worktrees/p11-bootx, branch p11-bootx from main 397c44428f)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md`.
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 2 D7 and D8, section 5
"Common rules" and "Load policy", and the L3b lane section at line 512. Read only those.
Items: `docs/status/lazpy/*/1106-*.md`, `1107-*.md` (read, never move or edit: the main loop does).
Stop rule: if the code contradicts an anchor in the lane section, stop and report. Never commit on main; commit in the
lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs take the lock with `sh tools/maclock.sh wait p11-bootx 3600` and `release p11-bootx` right
after; the Mac is near load 60-90 from other sessions, so do all fake-based work first and the emulator gates last in
one batch. No PC work (D2 runs the Windows paths). Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11/p11-bootx/ (point every test's run dir there, never at runs/<other>); delete working dirs and SD images
when done. The main loop mapped your worktree and report (docs/storage/README.md).
Setup: worktree exists (`cd .claude/worktrees/p11-bootx`). Links: `ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/vendor vendor; ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/dl dl` (without dl/
every boot fails "cannot load MoltenVK"), then `make`. Core `LAZ_CORE=/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build-core/azahar_lazpy_libretro.dylib`; test
app `/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build/testapp.3dsx` + `.elf` (phase 11 app with the opt-in hooks: control keys cheatword, kbd; g_cheat_word
is in the ELF, initial 0x1A2B3C4D).

## Steps
1. The four commits in the lane section (_cheats.py + Emulator(cheats=) + run --cheats; _cfg.py block reader and
   in-place patch with save/restore; Emulator(keyboard_text=) with the state= refusal and the fresh-workdir double
   boot; USING 14a). Planted REDs first (all six in the lane section), shown red, then fixed.
2. Leave `__init__.py` exports and USING section 20 rows to the main loop.
3. **Gate**, once: `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`, then under the Mac lock every gate bullet
   of the lane section, plus tests/python/test_p11_golden.py (must still pass: a default run is unchanged).

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-bootx-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven (the Windows paths run in D2). Reply in about 15 lines: verdict, the gate
lines, findings or open items one line each, the report path. Hand back once, after your gate has finished.
