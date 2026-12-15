# laz-1100 lane F part a: Python and docs fixes from the phase 11 as-built review (lane p11-fix, worktree .claude/worktrees/p11-fix, branch p11-fix from main ef4b2e47a9)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md`. Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md`
section 5 (lane F). Item: `docs/status/lazpy/1-in-progress/1100-phase-11-feature-parity.md`.
Review it answers: `docs/reviews/phase-11-as-built.md`: findings F1, F2, F4, F6, F9, F11, F12, F13, F14 (each has its
file:line, failure and fix; read each finding before its step). Not yours: F3, F5, F7, F8, F10, F15 (lane p11-fix2 runs
beside you and owns host/, tests/live_ssh_check.py, a new tests/python/test_reset_live.py, python/libazahar/_abi.py and
docs/HOST-API.md: do not edit those).
Stop rule: if the code contradicts a finding's anchor, stop and report that finding, go on with the rest. Never commit on
main; commit in the lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac, one emulator job at a time under the Mac lock (`sh tools/maclock.sh wait p11-fix 3600` ... `release p11-fix`). Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
<MAIN>/runs/p11/p11-fix/ (MAIN = /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py); set
LAZ_P11_RUN_DIR to it for every pytest run. Storage map: docs/storage/README.md.
Setup: `git worktree add -b p11-fix .claude/worktrees/p11-fix main`; symlink dl/ and build-core/ from MAIN if the build needs them (as earlier lanes did).

## Steps (each pinned by a unit test with a planted fault that goes RED, then restored)
1. **F1** memory.py:35: "stack" in the default search windows; fake-probe test that a value only in the stack is found.
2. **F2** memory.py:351/:372: stop at `limit`: pass the room left into `_find`, slice early (numpy and bytes paths);
   test that a 32 MiB all-zero domain with limit 10 returns 10 and `truncated` without building every hit (bound
   the time or count calls, not RSS).
3. **F14** memory.py:25/:358: a bytes pattern longer than the overlap on a domain over one chunk must never ask for a
   read over the host cap (the review's fix); fake test.
4. **F4** emulator.py:751: `load_raw_state` drops the domain cache after a good load; extend the fake test.
5. **F12** _cli.py:88-90: make Python match host/input.c:309 (the review's rule: after a 9- or 15-field line, a shorter
   line resets motion and C-stick to neutral as C does); unit test with lines 15 then 7.
6. **F13**: a fake-core unit test that a raw-state save drains exactly once (a planted double drain goes RED).
7. **F6** tests/python/test_p11_app_live.py:31, test_p11_motion_live.py:37/:111: default output under runs/p11/<lane name>
   (an existing storage row) or pytest tmp_path when LAZ_P11_RUN_DIR is unset.
8. **F9** tests/python/test_live_session.py:42 and test_live_cli.py:42 teardowns: kill every listed holder pid still
   running whatever its state, plus its descendants; a listing failure is reported, not swallowed.
9. **F11** docs/USING.md:768: reword so docs_check passes (no forbidden word); `python3 -I tools/docs_check.py` all PASS.
10. **Gate**, once, at the end: `make check && make && make test-host` (expect `0 failed`); `python3 -m pytest -q -m "not slow" tests/python`
   (expect 0 failed); under the Mac lock with LAZ_REQUIRE_EMULATOR=1 and LAZ_CORE=<MAIN>/build-core/azahar_lazpy_libretro.dylib:
   test_p11_mem_live.py, test_memory_live.py, test_p11_motion_live.py, test_p11_app_live.py, test_raw_state_live.py, test_live_session_live.py.
   Full output to a log under runs/p11/p11-fix/; read it only on failure.

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-fix-a-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven. Reply in about 15 lines: verdict, the gate lines, findings or open items one
line each, the report path. Hand back once.
