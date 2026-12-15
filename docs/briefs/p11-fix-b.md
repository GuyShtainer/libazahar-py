# laz-1100 lane F part b: the reset live test, the test hook name, the ssh check race, ABI Y rows (lane p11-fix2, worktree .claude/worktrees/p11-fix2, branch p11-fix2 from main ef4b2e47a9)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md` and `~/.claude/c-golden-rules.md`. Commands: `docs/map/runners.md` (Mac section).
Plan: `docs/plans/phase-11.md` section 2 D4 (reset) and section 5 (lane F). Item: `docs/status/lazpy/1-in-progress/1100-phase-11-feature-parity.md`.
Review it answers: `docs/reviews/phase-11-as-built.md`: findings F3, F5, F7, F8, F10, F15 (each has file:line, failure
and fix; read each before its step). Not yours: F1-F2, F4, F6, F9, F11-F14 (lane p11-fix runs beside you and owns
python/libazahar/memory.py, emulator.py, _cli.py, docs/USING.md and the test files those findings name: do not edit them).
Stop rule: if the code contradicts a finding's anchor, stop and report that finding, go on with the rest. Never commit on
main; commit in the lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac, one emulator job at a time under the Mac lock (`sh tools/maclock.sh wait p11-fix2 3600` ... `release p11-fix2`). Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
<MAIN>/runs/p11/p11-fix2/ (MAIN = /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py); set
LAZ_P11_RUN_DIR to it for every pytest run. Storage map: docs/storage/README.md.
Setup: `git worktree add -b p11-fix2 .claude/worktrees/p11-fix2 main`; symlink dl/ and build-core/ from MAIN if the build needs them.

## Steps
1. **F5** host/api.c:461: rename the hook to LAZ_TEST_RESET_MESSAGE (as the other LAZ_TEST_* hooks); update
   docs/HOST-API.md:129 and every reader. Put the one USING line it needs (if any) in your report; the main loop adds it.
2. **F15** python/libazahar/_abi.py:1 docstring says ABI 8; add the accel Y and gyro Y offsets to the layout table on
   both sides (C export and Python) so check_layout catches a Y slip; plant a wrong Y offset: RED.
3. **F3, F7, F8**: commit tests/python/test_reset_live.py (slow; reads the Mac lock rule above) as the review's F3 fix
   says: shot right after reset refused with HostError code AZH_E_ORDER; N frames after reset give the same guest log
   as a fresh boot; with LAZ_TEST_RESET_MESSAGE set, BootError then every call refused (DEAD); host.log grows by under
   20 lines after domains(); 10 resets stay under +50 MB RSS (skip that part only when load is high, as test_pool_live
   does). Plant faults (e.g. skip the guard in api.c): RED. runs/p11/p11-host7/gate.py is outside git: leave it; say
   in the report that it can go.
4. **F10** tests/live_ssh_check.py:126: poll gone() every 1 s for up to 15 s before raising; a unit test with a fake
   tasklist that answers "running" twice then "No tasks": passes; one that never clears: fails after the bound.
5. **Gate**, once, at the end: `make check && make && make test-host` (expect `0 failed`); `python3 -m pytest -q -m "not slow" tests/python`
   (expect 0 failed); under the Mac lock with LAZ_REQUIRE_EMULATOR=1 and LAZ_CORE=<MAIN>/build-core/azahar_lazpy_libretro.dylib
   (LAZ_HOST = the worktree's new build/libazhost.dylib): test_reset_live.py, test_reset_probe.py, test_p11_live2a_live.py,
   test_raw_state_live.py. Full output to a log under runs/p11/p11-fix2/; read it only on failure.

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-fix-b-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven (the PC runs the DLL: the main loop rebuilds it there in deploy D4). Reply in
about 15 lines: verdict, the gate lines, findings or open items one line each, the report path. Hand back once.
