# laz-1100: the live-test teardown on Windows (lane p11-winreap, worktree .claude/worktrees/p11-winreap, branch p11-winreap from main HEAD)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md`.
Commands: `docs/map/runners.md` (the Windows PC section, line ~119 on; the final D4 brief docs/briefs/p11-d4-final.md
shows how a repo copy is shipped and run; its logs are in runs/p11/d4f/). Item: `docs/status/lazpy/1-in-progress/1100-*.md`.
Stop rule: if the code contradicts an anchor below, stop and report. Never commit on main; commit in the lane per
step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: PC only, one job at a time under the PC lock, scripts shipped by tar, never inline bash through PowerShell.
The PC is shared: never kill a process you did not start (another session runs live sessions there). Mac work is
editing only (another lane holds the Mac emulator).
Disk: all local output in ONE folder <MAIN>/runs/p11/winreap/; PC work folder D:\lazpy\p8\p11-winreap, left with logs
only. Storage map: docs/storage/README.md. Setup: `git worktree add -b p11-winreap .claude/worktrees/p11-winreap main`.

## The bug (measured in the final PC check, main 05b43d3157, 2026-12-15)
`tests/python/test_live_teardown.py::test_a_stopping_holder_and_its_child_are_killed` fails 4 of 4 on the PC and
passes on the Mac. Line ~42 `assert holder.pid in signalled and set(kids) <= set(signalled)`: signalled holds only the
holder; `liveproc.descendants()` listed one extra pid (two in the full run). The test came with lane F (eff4684); it
never ran on the PC before. Same suite: a real-session holder from `test_d_wait_timeout_is_exit_120` was left running
after the run (the D4 agent killed it, it was its own). Code: tests/python/liveproc.py `descendants` (~51, Windows
branch uses `process_table()` from tests/python/test_windows_windows.py ~69, a toolhelp snapshot), `reap` (~72);
tests/python/test_live_session.py `_reap_sessions` (~46).

Lead to check first (inference, not proven): on Windows `th32ParentProcessID` is not cleared when a parent exits, and
pids are reused, so a toolhelp walk can list unrelated processes whose stale parent pid matches; `os.kill` on one we
may not open raises OSError and is skipped. That is also a SAFETY bug: the teardown could kill another program's
process. A second lead: a venv `python.exe` on Windows is a launcher that runs the real interpreter as its child.

## Steps
1. **Find the cause on the PC.** A short probe script (runs/p11/winreap/, not committed) that starts the same fake
   holder, prints the snapshot rows for the holder's tree (pid, parent, exe name, creation time) and what `reap` does
   with each pid (killed / OSError and its winerror).
2. **Fix** so `descendants` on Windows lists only real descendants: a child counts only when it was created after its
   parent (GetProcessTimes creation time, or another check that holds against pid reuse); keep the macOS branch as is.
   If `reap` must skip a pid it cannot kill, the test must say which and why rather than pass silently. Fix the leaked
   `test_d_wait_timeout_is_exit_120` holder if it shares the cause; if not, find why its teardown missed it.
   Pin it: a planted fault (drop the creation-time check) goes RED on the PC, then is removed.
3. **Gate**, once, on the PC: test_live_teardown.py and test_live_session.py alone (expect 0 failed), then the full
   PC suite as in p11-d4-final.md (ship testapp-probe.3dsx/.elf too; the 2 LAZ_CORE_OLD errors may stay, list them).
   Afterwards list every process your run left running (none may be yours). On the Mac: the fast suite per
   runners.md (expect 0 failed). Full output to logs in runs/p11/winreap/; read them only on failure.

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-winreap-report.md`: the cause with the probe rows, commits, the gate
lines word for word, every planted fault RED or SURVIVED, processes left. Reply in about 15 lines: verdict, the gate
lines, findings one line each, the report path.
