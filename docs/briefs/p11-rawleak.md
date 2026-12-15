# laz-1100: find and fix the raw-state memory leak (lane p11-rawleak, worktree .claude/worktrees/p11-rawleak, branch p11-rawleak from main HEAD)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read the golden rules for the language you touch (`~/.claude/c-golden-rules.md`, `~/.claude/python-golden-rules.md`).
Commands: `docs/map/runners.md` (Mac section). Item: `docs/status/lazpy/1-in-progress/1100-*.md`.
Stop rule: if the code contradicts an anchor below, stop and report. Never commit on main; commit in the lane per
step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only, one emulator job at a time under the Mac lock (`sh tools/maclock.sh wait p11-rawleak 3600`,
`release p11-rawleak` after each job). Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
<MAIN>/runs/p11/rawleak/; delete test SD images and unpacked cores when done. Storage map: docs/storage/README.md.
Setup: `git worktree add -b p11-rawleak .claude/worktrees/p11-rawleak main`.

## The bug (measured on main 722605d, Mac, 2026-12-15)
`tests/python/test_raw_state_live.py::test_raw_cycles_do_not_leak` (line ~73) fails: peak RSS grows 276.6, 467.8 and
415.1 MB over 100 `emu.load_raw_state(emu.save_raw_state())` cycles (limit 20 MB), about 4 MB per cycle. When the
raw-state lane L2b merged (e608d66) the same test measured 10.6 MB. The test skips at a 1-minute load of 10 or more,
so it never ran between e608d66 and now. Commits since e608d66 that touch host/ or the Python emulator layer:
`git log --oneline e608d66..main -- host/ python/libazahar/` (motion 181dfc5 3a822fe 3609ad1; memory domains
52a594b f624096; lane F 2d42016 fd78dbc; also lane F part a merge c3d32de touched host/state.c).

## Steps
1. **Measure first, cheaply.** Write a small script (runs/p11/rawleak/probe.py, not committed) that runs the same
   cycle loop and prints RSS after every 10 cycles, so one run tells steady growth from a one-time jump. Run it on
   main. Then check whether the core changed: which core file the suite used (conftest / LAZ_CORE) against the one
   L2b used (1104 item Evidence).
2. **Bisect** between e608d66 (good, 10.6 MB) and main with the probe (build the host in the worktree per runners.md
   at each step; `git bisect` in the worktree is fine). If e608d66 itself leaks now, the cause is the core or the
   environment, not our code: say so and look at the save/load path (host/state.c `azh_state_mem_*`, the Python
   `save_raw_state` / `load_raw_state` in python/libazahar/emulator.py) for a buffer kept per call.
3. **Fix** at the cause (free the buffer, drop the cache, stop keeping a ctypes copy...). Keep the test's 20 MB limit.
   Plant a fault that brings the leak back and show the test RED, then remove it.
4. **Gate**, once, at a 1-minute load under 10 (wait for it; the test skips otherwise and a skip is not a pass):
   `make test-host` (expect `0 failed`), then the fast suite and
   `pytest tests/python/test_raw_state_live.py -m slow -s` per runners.md. Expect the growth line under 20 MB.
   Full output to logs in runs/p11/rawleak/; read them only on failure.

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-rawleak-report.md`: the cause (commit and file:line), commits, the
gate lines word for word, the probe numbers before/after, every planted fault RED or SURVIVED, whether C changed
(then the PC DLL needs a rebuild). Reply in about 15 lines: verdict, the gate lines, findings one line each, the
report path.
