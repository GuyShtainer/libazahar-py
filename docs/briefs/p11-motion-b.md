# laz-1105: motion, Python and CLI (L5b) (lane p11-motion part 2, worktree .claude/worktrees/p11-motion, branch p11-motion at af8c696; L5a and L5b merge into main together)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md`.
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 2 D6 (motion), section 5
"Common rules" and "Load policy", and the L5b lane section (`grep -n "^### L5b" docs/plans/phase-11.md`). Read only those.
Item: `docs/status/lazpy/1-in-progress/1105-*.md` (read, never move or edit: the main loop does). L5a (host side, ABI 8,
the branch's 4 commits 181dfc5..af8c696) is the base: its report `/tmp/libazahar-py-p11-motion-a-report.md` says what the host now takes.
The plan's line anchors may have moved: find them by name. No host C change in this lane; if one is needed, stop and report.
Stop rule: if the code contradicts an anchor in the lane section, stop and report. Never commit on main; commit in the
lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs take the lock with `sh tools/maclock.sh wait p11-motion 3600` and `release p11-motion`
right after; other sessions load the Mac, so do unit-test work first and the emulator gates last in one batch. No PC
work (deploy D3 runs on the PC later). Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11/p11-motion/; delete working dirs and SD images when done. The main loop mapped your worktree.
Setup: worktree exists (`cd .claude/worktrees/p11-motion`); the dl link is there, check vendor too; if missing: `ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/vendor vendor; ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/dl dl` (without dl/
every boot fails "cannot load MoltenVK"; never commit the links), then `make`. Core `LAZ_CORE=/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build-core/azahar_lazpy_libretro.dylib`;
test app `/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build/testapp.3dsx` + `.elf` (phase 11 app: its opt-in `motion` hook logs the guest's accel and gyro).

## Steps
1. The three commits in the L5b lane section: `Motion` input item, neutral accel (z -1000, as L5a's held record) in
   `Held`, record packing to 15 ints; `Emulator(motion=True)` adds `citra_enable_motion=enabled`, `run --motion`,
   `parse_script` takes 7, 9 or 15 fields; positional `Held` use in `_live_steps.py` fixed; USING row 6b (with "gyro is
   scaled by host frame time and is not repeatable"). Unit tests for each. Also make main's tests green at ABI 8:
   the 3 stride failures L5a left (test_exact_args x2, test_inputs::test_held_after_an_early_stop) and
   tests/python/test_p11_golden.py ("input record 1: frame is outside 1..frames"); a golden that then differs only in
   expected ways (record size) is re-recorded only with the reason written in the report. Planted REDs first (all three in the lane
   section), shown red, then fixed.
2. **Gate**, once: `make check && make && make test-host`; `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`;
   then under the Mac lock the lane section's gate (`motion=True` with a held `Motion`: accel exact, gyro by sign and
   non-zero only: the core scales gyro by wall-clock frame time, so unpaced runs see 0.01-0.09x (L5a finding 2); the band
   is NOT a gate here, measure it once with a 16 ms per-frame pace and report the ratio; the scale pin is item 1115; with no motion argument tests/python/test_p11_golden.py passes; a 9-field script still runs), as a slow test
   file tests/python/test_p11_motion_live.py.

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-motion-b-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, the accel and gyro numbers, what stays unproven. Reply in about 15 lines: verdict, the gate lines,
findings or open items one line each, the report path. L5a's report: findings 3 (input limits) and 4 (commits
that do not build alone) need no work here. Hand back once, after your gate has finished.
