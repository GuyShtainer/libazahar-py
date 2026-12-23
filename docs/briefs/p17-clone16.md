# laz-1700 step 2t: fresh clones that can run the phase 16 tests (lane clone16, worktree .claude/worktrees/clone16, branch clone16 from main)

Standing rules: `docs/map/rules.md` (read it first). Read `~/.claude/shell-golden-rules.md` and `~/.claude/python-golden-rules.md` before editing.
Plan: `docs/plans/phase-17.md` row 2t. Item: `docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md`. Review it answers:
`docs/reviews/p17-review.md` B1 (its exact wording is the specification; read B1 whole).
Stop rule: if the code contradicts an anchor below, stop and report. Never commit on main; commit in the lane. The main checkout is read-only.
Machines: Mac, fast tests only. No emulator, no core build, no push, nothing on the PC. Lane docs16 runs beside you and owns the docs, README, STATUS,
USING, HOST-API, CI.md and tools/release_check.py: do not touch those.
Setup: `git worktree add -b clone16 .claude/worktrees/clone16 main`, then `ln -s <MAIN>/vendor vendor; ln -s <MAIN>/dl dl`,
`python3 -m venv .venv && .venv/bin/pip install -e . pytest numpy`, `make && make build/mic-gate`.

## Steps
1. **tools/clone_check.sh**: `--p16-apps DIR` copies testapp-camnfc, testapp-uds and testapp-sdopen (.3dsx and .elf each) into the clone's build/, after the
   fetch and build steps and before pytest, on both platforms and both routes, like `--probe-app` (:228); it refuses a DIR that lacks one of the six, naming it.
   `--old4-core PATH` sets LAZ_CORE_OLD4 in cenv.sh, like `--old-core` (:138), and refuses a path that is not a file. Check in tests/python/conftest.py (~:180-235)
   which file names, folder and variable each test reads; use those. Header text, usage line, absolute-path handling (the Windows form too) and --dry-run follow
   the existing options. If a test also needs testapp-tone in build/, say so in the report; do not add it.
2. **tests/python/test_p16_wireless_live.py:175**: start PowerShell by its full path from %SystemRoot%
   (System32\WindowsPowerShell\v1.0\powershell.exe), because the clean environment's PATH has no such folder. `git grep -n '"powershell"' -- tests tools python`:
   fix the same call in any other test that a clone runs; list the rest.
3. **tests/python/test_clone_check.py**: cases for both options (dry run prints the copy; the environment file holds LAZ_CORE_OLD4; a missing file is refused by
   name), and one for the PowerShell path that runs on the Mac. Planted faults, each RED: the copy step left out; the variable left out; a DIR lacking testapp-uds.elf accepted.
4. **docs/map/runners.md**: add the two options where clone_check's options are listed; `python3 -I tools/mkmap.py` if map_check asks.
5. **Gate**, once: `sh -n tools/clone_check.sh; .venv/bin/python -m pytest -q tests/python/test_clone_check.py; nice -n 10 .venv/bin/python -m pytest -q -m "not slow"
   tests/python > <MAIN>/runs/p17/clone16-fast.log 2>&1; python3 -I tools/map_check.py`. Expect 0 failed and OK.

## Hand-back
Full report to `/tmp/libazahar-py-clone16-report.md`: commits, gate lines word for word, each plant RED or SURVIVED, what stays unproven (the Windows side is
read, not run). Reply in about 15 lines: verdict, gate lines, open items one line each, the report path.
