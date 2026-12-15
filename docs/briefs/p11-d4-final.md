# laz-1100 deploy D4 (final): the phase 11 DLL from main on the PC and the full suite there (lane p11-d4f, no worktree, main 05b43d3157)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Commands:
`docs/map/runners.md` (Windows PC section: llvm-mingw make line, cenv.sh, the PC lock). Plan: `docs/plans/phase-11.md`
section 5 "Deploy steps", D4 bullet only. You change no tracked repo file and commit nothing.
Machines: PC only, one job at a time under the PC lock (D:\lazpy\p8\pc.lock) through `runs/p8/bin/pc <dir> p11-d4f <script>`
(tar over ssh, MSYS2 bash -l; never inline bash through PowerShell; the PC has no `cmp`). Work in D:\lazpy\p8\p11-d4f.
Before each emulator start: free RAM >= 2 GB + 0.6 GB per copy, at most two copies of ours at once. Another tool may run
live sessions on the PC: never touch D:\lazpy\live\sessions, D:\lazpy\live\code or any process you did not start.
Patterns to copy (outside git, read them): /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p10/f2/bin/up.sh (ship a tree + test app), /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p10/f2/pcsh/
(cenv.sh, slow.sh with LAZ_HOST/LAZ_CORE and the venv python), /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p10/dll/job.log (phase 10's DLL job output).
Run output: /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11/d4f/ only (scripts and logs); never write PC addresses, user names or key paths into tracked files.

## Steps
1. Ship `git archive 05b43d3157` plus /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build/testapp.3dsx and testapp.elf (the phase 11 app; do not rebuild it) to
   D:\lazpy\p8\p11-d4f\repo; vendor headers via `tools/fetch.sh --headers` there. Under the lock:
   `make check && make && make test-version && make test-host` with llvm-mingw first on PATH. Expect `0 failed` (test-host and test-savedrain).
2. Layout gate: with LAZ_HOST at the new build/libazhost.dll, `check_layout` (python/libazahar/_abi.py) passes and the
   host reports ABI 8 and the layout has 172 rows. Copy the DLL to a NEW folder D:\lazpy\live\host\05b43d3157\libazhost.dll (never overwrite a file);
   print its full sha256.
3. PC tests, `LAZ_REQUIRE_EMULATOR=1`, LAZ_HOST = that new DLL, LAZ_CORE = the lazpy.3 core slow.sh uses: the FULL
   suite, slow included (`python -m pytest -q tests/python`, no -m filter), output under D:\lazpy\p8\p11-d4f with
   LAZ_P11_RUN_DIR set there. The RSS gates skip above load 10; report whether they ran. New since D3 and never run on
   Windows: test_reset_live.py, the C fake-core test build/test-savedrain (step 1's `make test-host` runs it: report its
   line), the live test teardowns that now kill every listed holder (count fake holders left after the suite: zero).
   A failure that passes on one rerun is a load flake: say so. A failure on every run: the error word for word and
   whether the same test passes on the Mac; do not fix code.
4. Ship build/libazhost.dll inside the repo copy too (the last PC check forgot it: 16 errors). Known load-sensitive
   test: test_live_exits.py::test_k_a_source_changed_while_the_sd_was_built_fails_the_start (phase 10; failed 3 of 4
   PC runs at 19:30-20:40 under heavy load, passed in D3 and on the Mac). If it fails, rerun it alone 3 times and report
   each result and the PC load (Get-CimInstance Win32_Processor LoadPercentage) at the time.
5. Clean up: delete D:\lazpy\p8\p11-d4f except its logs (copy those to runs/p11/d4f/ first; keep the new host folder).
   Count leftover python, fakeholder and azhost processes of yours on the PC: zero.

## Hand-back
Full report to `/tmp/libazahar-py-p11-d4f-report.md`. Reply in about 12 lines: verdict, the test-host line, the layout
gate line, the DLL's PC path and full sha256, the step-3 pytest summary lines word for word (with any flake), what is left. Hand back once, after everything has finished; never end a turn while a run is going.
