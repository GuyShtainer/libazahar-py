# laz-904 part B: the PC gate of host9 on the lazpy.3 dev DLL (lane host9pc, worktree .claude/worktrees/host9pc, branch host9pc from main 664bc07)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/c-golden-rules.md` and `~/.claude/python-golden-rules.md`.
Commands: `docs/map/runners.md` (Windows PC section; `runs/p8/bin/pc` ships a folder by tar over ssh and runs its
script in MSYS2 `bash -l`). Plan: `docs/plans/phase-9.md:172` (row 904, the PC G part).
Item: `docs/status/lazpy/1-in-progress/904-the-host-calls-and-python-options-for-ex.md`. Part A's report (Mac G,
numbers to match): `/tmp/libazahar-py-host9-report.md`.
Stop rule: if the code contradicts an anchor below, stop and report. Never commit on main; commit in the lane, always
before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: PC only, one job at a time under the PC lock D:/lazpy/p8/pc.lock, scripts shipped by tar, never inline bash
through PowerShell. Never kill another session's processes. Lane folder on the PC: D:\lazpy\p9\904\.
Setup: `git worktree add -b host9pc .claude/worktrees/host9pc main`.

## Steps
1. **Ship and build.** A fresh lane clone of main 664bc07 at D:\lazpy\p9\904\ with its `cenv.sh`; `make check && make
   && make test-version && make test-host` (llvm-mingw host cc). This host accepts lazpy.3, so no `LAZ_ANY_CORE`.
   Test app: devkitARM r67.1 at C:\devkitPro-r67.1, never D:\devkitPro.
2. **Core.** `LAZ_CORE=D:\lazpy\p9\908\build-dev-r3\azahar_lazpy_dev.dll` (sha256 07eb8988...41c8fb6, 6 lazpy_
   exports, version 2126.2-lazpy.3); read it in place, never copy it into git. `LAZ_CORE_OLD` = the v1.3.0 core
   (lazpy.2) at dl/lazpy-core/ in an existing PC lane, for the live `NeedsLazpyCore` refusal.
3. **PC G**, once: `LAZ_REQUIRE_EMULATOR=1 sh <lane>/cenv.sh .venv/Scripts/python.exe -m pytest -q -rs tests/python`.
   Full output to D:\lazpy\p9\904\full.log; read it only on failure. Expect 0 failed. The leak test
   (`test_handles_live.py`) should XPASS on this DLL: report it, do not remove its strict xfail (that is 909b's).
4. **Match the Mac.** X1's frames at 0, 8 and 15 ms and with IR_RST at 20 ms, E1 (store size 4 at address 4, `pc`
   inside `probe_fault_here`, batch ends on frame 83), E2 (svc 0x11 returns 0), E3 (exit row with watch_every 1 and
   7): put the PC numbers next to part A's, and name any frame that differs.
5. **Planted REDs on the PC**, each restored after: the host drops the exact flag (X1 goes RED); the fault hook not
   armed (E1 RED). Two plants are enough; part A covered the rest on the Mac.
6. A test or tool fix needed for Windows: commit it in the lane with a one-line reason. No change under `core/`.

## Hand-back
Write the full report to `/tmp/libazahar-py-host9pc-report.md`: commits, the gate lines word for word, the Mac/PC
table, every plant RED or SURVIVED, what stays unproven (an emulator run is never a hardware pass). Reply in about
15 lines: verdict, the gate lines, findings one line each, the report path.
