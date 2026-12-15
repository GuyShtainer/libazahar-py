# laz-1110: live verbs for domains, search, reset, title (L7a) (lane p11-live2, worktree .claude/worktrees/p11-live2, branch p11-live2 from main 35a65efe6f)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md`.
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 2 D2-D4 (domains, search, reset) and D10 (lane boundaries),
section 5 "Common rules" and "Load policy", and the L7a lane section (`grep -n "^### L7a" docs/plans/phase-11.md`). Read only those.
Items: `docs/status/lazpy/*/1110-*.md` (read, never move or edit: the main loop does).
What landed since the plan: `Memory.domains()/domain()/search()` and `SearchResults.narrow()` (python/libazahar/memory.py,
USING 12a); `Emulator.reset()` (USING 10b); `title_info()` (python/libazahar/title.py); live protocol 2 (L4). The plan's
line anchors may have moved by a few lines: find them by name.
Stop rule: if the code contradicts an anchor in the lane section, stop and report. Never commit on main; commit in the
lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs take the lock with `sh tools/maclock.sh wait p11-live2 3600` and `release p11-live2` right
after; the Mac is near load 60-90 from other sessions, so do all fake-based work first and the emulator gates last in
one batch. No PC work. Never kill another session's processes; never touch the PC or any live session you did not start.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11/p11-live2/ (point every test's run dir and live session root there); stop every live session you start
and delete working dirs and SD images when done. The main loop mapped your worktree and report (docs/storage/README.md).
Setup: worktree exists (`cd .claude/worktrees/p11-live2`). Links: `ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/vendor vendor; ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/dl dl` (without dl/
every boot fails "cannot load MoltenVK"; never commit the links), then `make`. Core `LAZ_CORE=/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build-core/azahar_lazpy_libretro.dylib`;
test app `/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build/testapp.3dsx` + `.elf` (phase 11 app; g_cheat_word at 0x00122000, initial 0x1A2B3C4D).

## Steps
1. The three commits in the L7a lane section: `live domains` and `live search` (results kept in the holder between
   calls, with a narrow form); `live reset NAME [--shot]` (SD snapshot like a state segment, new recipe segment,
   --shot after one frame); title in session.json and `live list`, USING 2b rows. Bump the live protocol number if
   the status reply gains fields an older client must refuse (follow L4's rule). Planted REDs first (all three in the
   lane section), shown red, then fixed.
2. Leave `__init__.py` exports and USING section 20 rows to the main loop.
3. **Gate**, once: `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`, then under the Mac lock: a live session
   searches (finds g_cheat_word's value at 0x00122000), narrows, resets; `live recipe` replays to the same PNG hashes,
   including across the reset; plus tests/python/test_p11_golden.py (must still pass).

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-live2a-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven. Reply in about 15 lines: verdict, the gate lines, findings or open items
one line each, the report path. Hand back once, after your gate has finished.
