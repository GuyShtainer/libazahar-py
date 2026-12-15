# laz-1105: motion, host side (L5a) (lane p11-motion, worktree .claude/worktrees/p11-motion, branch p11-motion from main 77c560abb8)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/c-golden-rules.md`.
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 2 D6 (motion), section 5
"Common rules" and "Load policy", and the L5a lane section (`grep -n "^### L5a" docs/plans/phase-11.md`). Read only those.
Items: `docs/status/lazpy/*/1105-*.md` (read, never move or edit: the main loop does).
Since the plan: main is at host ABI 7 (reset, quiet probe, in-memory states `azh_state_mem_*`), so this lane takes the
ABI from 7 to 8. The plan's line anchors may have moved: find them by name. Python and CLI motion are L5b, not here:
this lane changes no python/ file except the ABI constant rows the layout check needs (`python/libazahar/_abi.py`),
and if the layout check needs those, say so in the report.
Stop rule: if the code contradicts an anchor in the lane section, stop and report. Never commit on main; commit in the
lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs take the lock with `sh tools/maclock.sh wait p11-motion 3600` and `release p11-motion`
right after; the Mac was at load 2-3 at launch (18:3x) but other sessions load it, so do unit-test work first and the emulator gates last in
one batch. No PC work (deploy D3 builds the DLL). Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11/p11-motion/; delete working dirs and SD images when done. The main loop mapped your worktree.
Setup: worktree exists (`cd .claude/worktrees/p11-motion`). Links: `ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/vendor vendor; ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/dl dl` (without dl/
every boot fails "cannot load MoltenVK"; never commit the links), then `make`. Core `LAZ_CORE=/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build-core/azahar_lazpy_libretro.dylib`;
test app `/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build/testapp.3dsx` + `.elf` (phase 11 app: its opt-in `motion` hook logs the guest's accel and gyro).

## Steps
1. The three commits in the L5a lane section (sensor interface answered from a poll-time copy; record 9 to 15 ints,
   ABI 8, neutral accel z -1000 in the initial held record, C script reader takes 7, 9 or 15 fields, api.c constant
   rows; tests/host/test_motion.c and HOST-API.md). Planted REDs first (all four in the lane section), shown red,
   then fixed.
2. **Gate**, once: `make check && make && make test-host`; `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`
   (the Python side must stay green at ABI 8: if the layout check fails, fix only the constant rows); then under the
   Mac lock the lane section's azhost gate (15-field script with citra_enable_motion=enabled: accel exact, gyro sign,
   non-zero, 0.2x-5x of the 60 Hz value; a 7-field script runs as before) and tests/python/test_p11_golden.py.

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-motion-a-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, the accel and gyro numbers, what stays unproven. Reply in about 15 lines: verdict, the gate lines,
findings or open items one line each, the report path. Hand back once, after your gate has finished.
