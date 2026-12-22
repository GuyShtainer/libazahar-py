# laz-1600: the Windows rows of phase 16 (lane pc, worktree .claude/worktrees/p16-pc, branch p16-pc from the main commit named in your dispatch)
One lane for both owed parts: `docs/briefs/p16-e.md` step 5 and `docs/briefs/p16-w6.md` step 5 (read only those two steps, and "PC load" in
`docs/briefs/p16-stepb.md`), plus the table "Still owed on the PC" in `docs/reviews/p16-r-report.md`. Where they differ, this file wins.

Standing rules: `docs/map/rules.md` (read it first). Item: `docs/status/lazpy/1-in-progress/1600-*.md`.
`<MAIN>` = the first path `git worktree list` prints. Write no home path, no user name and no address of a machine into a tracked file or the report.
Never commit on main. The main checkout is read-only, except your run folder `<MAIN>/runs/p16/pc/`.
Machine: the PC only, except step 5. Never touch WSL, never restart a driver or the PC, end only processes whose command line is in our folder.

**What is there already** (made by the main loop's gates W1 to W3, all green; its fast suite, gate 4, may still hold `pc.lock` when you start: wait for the lock, up to 60 minutes)
- On the PC `D:/lazpy/p8/p16-w/`: `repo/` (HEAD of main, host built with plain MSYS2 gcc, the six test apps in `repo/build/`), `cenv.sh` (clean environment),
  `guard.ps1` (memory guard; it stops when `guard.stop` appears), `gate.sh` (copy its functions `ready`, `py` and its lock lines; do not write your own).
- Cores: lazpy.5 `D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll` (sha256 `f5156693bae3e7c1...`), lazpy.4 `D:/lazpy/p16/core-lazpy4/azahar_lazpy_libretro.dll`.
- From the Mac: `sh runs/p8/bin/pc <local-dir> <remote-subdir> <script> [args]` (from `<MAIN>`) uploads a folder and runs a script in it under MSYS2 bash.
  Its output may appear only at the end, so run it in the background and write logs on the PC. Never inline bash through PowerShell.
- `gate.sh` is not to be run again.

**Load:** `pc.lock` held for each script and removed on EXIT; `ready` before every emulator job; one pytest at a time, one file per call, no `-n`; two emulator
copies at most on the whole machine, peers' included (`LAZ_MAX_INSTANCES=2`). No room: wait up to 45 minutes, then report.

**You own:** `tests/python/test_p16_wireless_live.py` (only the Windows branch of N9 and skips), and a Windows-only cure in a test helper if a test cannot
run there for a reason of the test. **Not yours:** `python/`, `host/`, `core/`, `docs/`, goldens, `.github/`. A product fault: write it down with its input
and log lines, do not fix it, go on with the next row.

## Steps
1. One script per row, each printing one summary line and the skips with reasons. Order and pass line:
   | Row | Command (in `repo/`, through `py`) | Pass |
   |---|---|---|
   | gate | `tests/gate_p16_c.py` (see its `--help`) with the lazpy.5 DLL | 13 rows pass, write date 2000-01-01 |
   | camera | `pytest -q -rs tests/python/test_p16_camera_live.py` | all passed; no skip for a missing core or app |
   | tags | `test_p16_nfc_live.py` | the same |
   | live | `test_p16_live_live.py`, `LAZ_CORE_OLD4` set, route a | the same |
   | states | `test_p16_state_paths_live.py` (S1 and S3 must run; S3 makes its state on the PC with lazpy.4) | passed. S3 refused = write it down, **stop**, report |
   | old states | the tests that load the states of releases v1.0.0, v1.4.0 and v1.5.0 (grep `LAZ_CORE_OLD` and "release" in `tests/python/`) | Windows states load; a Mac state refused on Windows is by design: say which case each row is |
   | wireless | `test_p16_wireless_live.py -k "n1_n9 or n2a or n2b or n6"` | passed: linked, `missing` 0, `bad` 0, equal pairs equal |
   | e2e | `tests/p11_e2e.py --phase 16 --core <dll> --out <own folder>` | equal to `tests/data/p16-golden.json`, 39/40, 1 SKIP; about 10 minutes, never more than two copies |
2. **N9 on Windows.** Its branch has never run. No socket in either worker, and the control child with one TCP and one UDP socket is seen. PowerShell's
   "nothing found" must be told apart from a real failure. Red, on the PC copy only: a UDP socket held in the worker during `net_run` turns N9 red.
3. **Drive letters and a space.** One live session by the command line in a folder such as `D:/lazpy/p8/p16-w/a b/`: `--camera`, `live do --camera-at` and
   `nfc --out` with a full `D:\` path that holds a space; then the recipe replay is equal. Look up the exact flags in `docs/USING.md`, sections 12e, 12f and live.
4. **Host C tests.** The Windows half of the Makefile builds only `build/test-host.exe`, without the tests for guest binding, `net_bind` and `net_run`
   that the Mac half has (`Makefile` lines 73 and 191 to 272). Say in the report which of those need a fake core as a shared library, and what a Windows
   target would take. Do not edit the Makefile.
5. Only if you changed a test: commit it, then on the Mac run that one file under `sh tools/maclock.sh wait pc 3600` (release after), and
   `python3 -I tools/docs_check.py`.

A run that ends in a 900 s timeout with no `host.log` never got an emulator: it waited for a free slot, because the test holds more copies than
`LAZ_MAX_INSTANCES`. That is the test's own open copies, not the product: say which are open, and never raise the cap.
A row fails: run it alone once more, then read `host.log`, the free commit and peers' copies. "Failed to allocate Stream buffer" = the graphics window is
full: look for a peer's copies, one rerun. A golden value that differs: compare the app's sha256 first, then the core's version text, then the one key.
A value that differs with equal inputs is a finding, never a reason to record again.

**Sizing.** Each row is a place where Windows runs other code (paths, processes, sockets, the compiler); the rows that only repeat shared C++ stay Mac only.

## Hand-back
Delete your run folders on the PC (not `repo/`, not the logs, not the cores). Copy the logs to `<MAIN>/runs/p16/pc/`. Report to
`/tmp/libazahar-py-p16-pc-report.md`: a table row by row with the summary line word for word, every skip with its reason, the N9 red, free RAM and commit
before and after, findings with input, commits. Reply in about 15 lines: verdict, gate lines, findings one line each, the report path.
