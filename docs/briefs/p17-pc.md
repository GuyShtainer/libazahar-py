# laz-1700: PC gates for release v1.6.0, plan rows 6 and 7 (lane pc17, PC only, no Mac worktree)
<!-- Row 9b (the PC fresh clone of the staged release) is dispatched separately after row 8. -->
Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`, section "On the Windows PC". Plan: `docs/plans/phase-17.md`
sections 2 and 3. Item: `docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md`. You commit nothing. Write no home path, user name or machine address into the report.
`<MAIN>` = the first path `git worktree list` prints. It is read-only, except your run folder `<MAIN>/runs/p17/pc/`.

**Stop rule:** if the code contradicts an anchor below, stop and report. A fix (tests and workflows only) is a patch file in the run folder; a product fault is
written down with its input and log lines, not fixed.
**The PC is shared: two other lanes may hold one emulator copy each, without our lock.** Count all emulator copies before each start and wait while two run. Hold `D:/lazpy/p8/pc.lock` (`mkdir`, an owner line, removed on EXIT) for each script, not for the
whole lane, so theirs can go between yours. At most two emulator copies on the whole machine, peers' included (`LAZ_MAX_INSTANCES=2`); before each emulator start free
RAM >= 2 GB + 0.6 GB per copy and free commit >= 7 GB. No room: wait up to 45 minutes, then report. Never end a process whose command line is not in your folder, never
restart the PC or a driver, never touch WSL, `D:/lazpy/build/rosalina-mcp`, `D:/lazpy/tools`, or the shared install. No recursive search over D:.
Scripts go with `sh runs/p8/bin/pc <local-dir> <remote-subdir> <script> [args]` from `<MAIN>`, in the background; output may come only at the end, so log on the PC too.
Copy `ready`, `py` and the lock lines from the PC's `D:/lazpy/p8/p16-w/gate.sh`, and use a copy of `guard.ps1` there. Check that D: has 8 GB free first.

**Inputs from the main loop (in your dispatch):** BASE = the commit to clone; DLL = the attested core under `<MAIN>/runs/p17/attested/` with its sha256.
- SRC_APP = `<MAIN>/build/testapp.3dsx` and `.elf` (3dsx sha256 f076f4a2c53f...). REL_APP = `<MAIN>/runs/release/v1.0.0/testapp.3dsx` (ba10699831f2...).
- Phase 16 apps `<MAIN>/build/testapp-{probe,camnfc,uds,sdopen}.{3dsx,elf}`; the expected sums are the "after" lines of `<MAIN>/runs/p17/main/testapps.txt`.
- On the PC already: `<MAIN>/runs/p17/pc-inputs.txt` (stock, lazpy.2 and lazpy.4 cores, fixtures v1.0.0, v1.4.0, v1.5.0). Compare every sum before use.

## Steps
1. **Ship and build.** Bundle BASE; clone it to `D:/lazpy/p17/pc/repo`; DLL at `dl/lazpy-core/azahar_lazpy_libretro.dll`; the apps in `build/`; `tools/fetch.sh --headers`; a venv with
   `pip install -e . pytest numpy`; `cenv.sh` as runners.md says (stock core set, `LAZ_CORE` = the DLL, `LAZ_CORE_OLD` = lazpy.2, `LAZ_CORE_OLD4` = lazpy.4).
   `make check` with llvm-mingw first in PATH; then plain gcc: `make && make test-version && make test-host`. Pass: `test-host ... 0 failed`.
2. **The clone-check rows that never ran on Windows.** `pytest -q -rs tests/python/test_clone_check.py tests/python/test_untar_checked.py` with the PC venv the five tests ask for
   ("no PC venv" is the skip reason; read the test for the variable or path). Pass: 0 failed, and those five run.
3. **Release rows on the attested DLL**, one file per call, no `-n`, `LAZ_REQUIRE_EMULATOR=1`:
   | Row | Command | Pass |
   |---|---|---|
   | fixtures | `test_release_fixture.py` | 3 passed |
   | gate | `tests/gate_p16_c.py` (its `--help`) | 13 passed, 0 failed |
   | camera, tags, live | `test_p16_camera_live.py`, `test_p16_nfc_live.py`, `test_p16_live_live.py` | 11; 8 + 1 skip (needs Python 3.14); 3 |
   | states | `test_p16_state_paths_live.py` | S1 and S3 run and pass |
   | wireless | `test_p16_wireless_live.py -k "n1_n9 or n2a or n2b or n6"` | 5 passed |
   | e2e | `tests/p11_e2e.py --phase 16 --core <DLL> --out <own folder>` | `39/40 PASS, 1 SKIP, 0 FAIL`, golden equal |
   | new fixture | `tools/mkfixture.py v1.6.0 --app <REL_APP>`, then `test_release_fixture.py` | rc 0 (win32, 2126.2-lazpy.5, app ba106998); 4 passed |
   Copy the new fixture to `<MAIN>/runs/p17/pc/fixture-win/v1.6.0`, and keep it on the PC beside the others.
4. **Runner simulation (row 7).** In the same clone: REL_APP as `build/testapp.3dsx`, no `build/testapp.elf`, the phase 16 and probe apps moved out of `build/`, `LAZ_CORE_OLD*` unset.
   `LAZ_LIVE_ROUTE=b LAZ_REQUIRE_EMULATOR=1 LAZ_OPTIONAL_INPUTS="probe_app camnfc_app uds_app sdopen_app old_core old4_core source_app"` (no `p16_core`: this core has it),
   then the pytest line of `.github/workflows/test-windows-live.yml` word for word, then its `tools/skips_check.py ... --list winlive` line. Pass: 0 failed, 0 errors, 0 problems,
   and the two T16 tests named in `tests/data/allowed-skips/winlive.txt:56-57` run instead of skipping.

A red row: once more alone, then `host.log`, free commit, peers' copies. "Failed to allocate Stream buffer" = another copy holds the graphics window. A golden that differs: compare
the app's sha256, then the core's version text, then the key. Never record a golden again, never loosen a bound.
**Sizing.** The release core is a new binary, so every phase 16 row runs once on it. The older slow tests are not repeated: only comments changed in the core since they passed.

## Hand-back
Keep `repo/` (row 9b compares with it), the logs and the fixture; delete your other run folders on the PC. Logs to `<MAIN>/runs/p17/pc/`. Report to `<MAIN>/runs/p17/pc-report.md`:
each row's summary line word for word, every skip with its reason, free RAM and commit before and after, findings with input. Reply in about 15 lines: verdict, gate lines, findings, the path.
