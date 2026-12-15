# laz-1110: live motion step, start flags, recipe keys (L7b) (lane p11-live2b, worktree .claude/worktrees/p11-live2b, branch p11-live2b from main ec518712b8)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md`.
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 5 "Common rules" and
"Load policy", and the L7b lane section (`grep -n "^### L7b" docs/plans/phase-11.md`). Read only those. The anchors may
have moved since L7a (live protocol 3) and motion (host ABI 8, 15-int records, `Motion` item, `run --motion`) merged:
find them by name. Items: `docs/status/lazpy/1-in-progress/1110-*.md` and `1105-*.md` (read, never move or edit).
Known from motion (1105 notes): the live recipe writes only 7 or 9 fields today; after a 15-field line, a later 7/9-field
line keeps motion in Python but resets it to neutral in the C script reader: pick one rule (keep the last motion is the
Python rule), make the recipe write 15 fields whenever motion was held, and pin it in a test.
Gyro replays only roughly (the core scales it by wall-clock frame time): gate gyro lines by sign, accel lines exactly.
Stop rule: if the code contradicts an anchor in the lane section, stop and report. Never commit on main; commit in the
lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs take the lock with `sh tools/maclock.sh wait p11-live2b 3600` and `release p11-live2b`
right after; other sessions load the Mac, so unit-test work first and the emulator gates last in one batch. No PC work.
Never kill another session's processes. Live sessions: names starting `l7b` only; stop only yours.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11/p11-live2b/ (set LAZ_P11_RUN_DIR to it for the p11 live tests); delete working dirs and SD images when done.
Setup: worktree exists (`cd .claude/worktrees/p11-live2b`). Links: `ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/vendor vendor; ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/dl dl` (never
commit them), then `make`. Core `LAZ_CORE=/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build-core/azahar_lazpy_libretro.dylib`; test app `/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build/testapp.3dsx` + `.elf`.

## Steps
1. The three commits in the L7b lane section: step `motion AX AY AZ GX GY GZ N`; `live start --motion`, `--cheats FILE`,
   `--keyboard-text TEXT`; recipe header keys `motion`, `cheats` (file copied into the session folder),
   `keyboard-text`, columns widened to the 15-field record, `_live_recipe.py` turns them into replay argv; the drain note
   says gyro replays roughly; USING 2b rows. Planted REDs first (all three in the lane section), shown red, then fixed.
2. **Gate**, once: `make check && make && make test-host`; `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`
   (a `test_parent_death` failure that passes alone is a load flake: say so); then under the Mac lock the lane section's
   gate as a slow test file tests/python/test_p11_live2b_live.py, plus the live slow files test_live_recipe_live.py,
   test_p11_live2a_live.py, test_p11_motion_live.py.

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-live2b-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, the replay hashes, what stays unproven (Windows: deploy D4). Reply in about 15 lines: verdict, the
gate lines, findings or open items one line each, the report path. Hand back once, after your gate has finished.
