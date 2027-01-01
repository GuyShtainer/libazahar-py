# Commands

Checks (before every commit):
```
python3 -I tools/mkmap.py && python3 -I tools/mkprogress.py && python3 -I tools/status_check.py --strict-handoff && python3 -I tools/map_check.py
```

Build and gate the host and the test app (devkitARM first in PATH for the 3DS build):
```
make check && make && make test-version          # check = tools/check-obinary.sh (O_BINARY on every host open) + clang analyze; then build/libazhost.dylib, build/azhost, the version test
PATH=/opt/devkitpro/devkitARM/bin:/opt/devkitpro/tools/bin:$PATH make testapp   # build/testapp.3dsx
tests/gate-a.sh build/testapp.3dsx               # step A's gate
RUNNER=azhost tests/gate-b.sh                    # step B's gate through azhost (default runner fe2 needs LAZ_STOCK_CORE)
build/azhost run <app.3dsx> --sys runs/x/sys --out runs/x/out --frames 600 --shot 300,600
make test-host                                   # pure host modules, seconds: "test-host: 307743 checks, 0 failed"
build/azhost layout                              # the ABI table, also checked by the check target
make testapp testapp-tone                        # the apps of the phase 25 system checks (keys sys=, sys_refuse=1, sys_allow_at=, cube=1; tone app: voices=2, leak=, cache=, pieces=, hold=, sound=, silent=, loud=, late=)
make test-sleep-rule                             # patch 0040's sleep rule in C++; set AZ_SRC to the patched source
python3 -I tools/core_exports.py --check         # the .def of patch 0026 matches core/EXPORTS (--patch rewrites it)
python3 -m pytest -q tests/python/test_p25_controls.py   # the system controls in Python and in rewind, no emulator
```

Step C's gate, a few minutes, needs our core and build/testapp.3dsx; run it in the background and wait on the rc file
(delete runs/c-gate.rc first; `--only a1,b,...` picks scenarios, `--plant-red` must fail a1/a2):
```
rm -f runs/c-gate.rc; PATH=/opt/devkitpro/devkitARM/bin:/opt/devkitpro/tools/bin:$PATH nice -n 10 python3 -I tests/gate_c.py > runs/c-gate.log 2>&1
```
Expect "gate_c: 28 passed, 0 failed". azhost's per-batch summary field is `wall_ms_mean`. A guest exit or guest
error ends azhost with exit code 10 or 11; a break stop continues the run.
`--core <dylib>` runs it on another core (our core: `build-core/azahar_lazpy_libretro.dylib`).

Step F2's gate, our patched core against the stock one, a few minutes; wait until the 1-min load is under 10 for its
r2 timing (`--only keyblob,symbols` needs no emulator; `keyblob_findings()` is the release check's import):
```
nice -n 10 python3 -I tests/gate_f2.py --ours build-core/azahar_lazpy_libretro.dylib --stock "$LAZ_STOCK_CORE" > runs/f2-gate.log 2>&1
```
Expect no FAIL lines; RECORD lines carry sizes, hashes and timings.

Step G's guest-memory gate (both cores; one Emulator at a time, never under `tools/hold_slot.py`):
```
LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python/test_memory_live.py
```
Expect "6 passed", 0 skipped.

A release's state fixture (once per release, at V7; outside git), then the check every later 1.x release runs:
```
nice -n 10 python3 -I tools/mkfixture.py v1.0.0       # runs/release-fixtures/v1.0.0/: state, test app, fixture.json
# --app PATH: use that test app (a source-built testapp.3dsx) instead of build/testapp.3dsx; app_sha256 is that app's
LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python/test_release_fixture.py
```

The Python package and step D's tests (the slow ones run one Emulator at a time):
```
make && make "build/mic-gate"   # before the full suite: mic-gate is out of date after every host build, and three microphone tests then refuse to start
python3 -m venv .venv && .venv/bin/pip install -e .          # the Python package (editable install only)
nice -n 10 python3 -m pytest -q -m "not slow" tests/python  # fast tests, no emulator: "49 passed"
nice -n 10 runs/p22/venv/bin/python -m pytest -q tests/python/test_p22_disasm.py   # has capstone; without it the disassembly test is a skip
LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python   # step D's gate, about 70 s: "69 passed", 0 skipped
LAZ_CORE=build-core/azahar_lazpy_libretro.dylib LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q tests/python/test_c_checks.py   # C's checks on our core: "10 passed"
LAZ_TEST_PLANT_RED=1 LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q tests/python/test_state.py -k test_state_boot   # must FAIL: "lines differ"
LAZ_CORE_OLD=runs/p9/core-lazpy2/azahar_lazpy_libretro.dylib LAZ_CORE=build-core/azahar_lazpy_libretro.dylib LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q tests/python/test_exact_inputs_live.py tests/python/test_state_cores_live.py   # both need an old lazpy.2 core too
build/azhost run <app.3dsx> --frames N --save runs/x.state   # a state from the command line (--state boots one; not gated in D)
```
`LAZ_REQUIRE_EMULATOR=1` turns a missing host, core or app into a failure; `LAZ_CORE` picks the core (the header
line prints its kind); the debug-text check c4 uses the stock core and skips unless `LAZ_STOCK_CORE` names one. In a worktree, link MAIN's
dl/lazpy-core/azahar_lazpy_libretro.dylib (the released core, from `tools/fetch.sh --lazpy-core`) into its own build-core/ first;
MAIN's build-core/ can be versions behind. Never run tools/build-core.sh there.

NEVER in MAIN's own build-core/ (other projects use it, rules.md): set `LAZ_ROOT=<own tree>`.
Our patched core (detached, nice'd; `--configure-only` stops after the patches and configure):
```
nice -n 10 tools/build-core.sh --detach         # build-core/azahar_lazpy_libretro.dylib, build-core/build.exit
# "PCH file ... built from a different branch" = Apple's compiler was updated since (2026-12-29): cmake --build build-core/build --target clean, then build again
```

Build the spike's prototype (from the repo root; headers in `vendor/`, ignored):
```
mkdir -p build && cc -O2 -I vendor -I vendor/include -o build/fe2 prototype/fe2.c -framework OpenGL -lz
```

Fetch first: `tools/fetch.sh` (MoltenVK and headers; sha256-checked); the prototype runs Azahar's own core, `$LAZ_STOCK_CORE`. Run it (any core option as `OPT_<key>=value`):
```
MVK_LIB=dl/moltenvk/MoltenVK/MoltenVK/dynamic/dylib/macOS/libMoltenVK.dylib OPT_citra_graphics_api=Vulkan \
  build/fe2 "$LAZ_STOCK_CORE" <app.3dsx> <sysdir> <outdir> <seconds> <shot frames, comma list>
```
The core's SD folder is `<sysdir>/Azahar/sdmc/`. Azahar's own core (`LAZ_STOCK_CORE`, opt-in) is not downloaded by any script; spike 1 names where it came from: `docs/research/spike-1-headless-core.md`.

Step H's docs gate and the examples (each example with `nice -n 10`; `LAZ_CORE` picks a core):
```
python3 -I tools/docs_check.py                    # README numbers, the example and steps blocks, links, claims (step H's gate)
.venv/bin/python examples/quickstart.py           # prints "quickstart ok"
sh tools/clone_check.sh --repo "$PWD" --branch main --out runs/clone --release-base "file://$PWD/runs/release/v1.11.0"   # the fresh clone (I2)
```

clone_check's optional inputs, which a fresh clone cannot make (its header says what each does): `--release-base`,
`--stock-core`, `--fixture`, `--old-core`, `--app-dir`, `--probe-app`; for phase 16, `--p16-apps DIR` (testapp-camnfc,
testapp-uds and testapp-sdopen, `.3dsx` and `.elf` each, and testapp-files `.cia` and `.elf`, all eight; `make
testapp-files` makes the last two) and `--old4-core PATH` (the kept lazpy.4 core).

Step I's release tools (the README route fetches our core and the test app; `LAZ_STOCK_CORE` adds the core-comparison tests):
```
tools/fetch.sh --moltenvk --headers --lazpy-core --testapp   # our core (default path dl/lazpy-core/) and the test app
tools/mkrelease.sh v1.11.0                                   # stage the release in runs/release/v1.11.0/ (about 100 s)
python3 -I tools/release_check.py runs/release/v1.11.0        # the release checks (--skip-pins before I2, --pre-push before a push, --plant-red)
python3 -I tools/mknotices.py --link <link.txt> --deps build-core/build --tree <build-src tree> --src <unpacked tree> --inputs build-core/build.inputs --openssl dl/openssl-src/openssl-3.6.5.tar.gz --sysarch dl/sysarch-src/citra_system_archives-f470e0c.tar.gz --ofl dl/font-licences/Montserrat-v4.001-OFL.txt --unifont dl/font-licences/unifont-10.0.05-notice.txt --newlib dl/newlib-licence/COPYING.NEWLIB-4.6.0 > NOTICES.md
LAZ_STOCK_CORE=<Azahar's own core> .venv/bin/python -m pytest -q tests/python   # adds the core-comparison tests; unset, they skip
```

## On the Mac in phase 9 (one job at a time, shared with other sessions)

- The Mac lock: `sh tools/maclock.sh take <lane>` before any Mac emulator run, core build or G gate; `release <lane>`
  after; `status` shows the holder. The lock is the folder `runs/p9/mac.lock` in the MAIN checkout (found through
  `git rev-parse --git-common-dir`, so every worktree shares it); the holder's lane and time are in `holder`. A held lock
  makes `take` exit 1 and print the holder. Lanes use `sh tools/maclock.sh wait <lane> [MAX_S]` (phase 11): it retries
  every 30 s up to MAX_S (default 3600), so parallel lanes queue instead of failing. Test: `sh tests/maclock_test.sh`
  ("maclock_test: 15 cases passed";
  `MACLOCK_PLANT_RED=1` must fail).
- A lane worktree builds and boots only with two git-ignored links to the main checkout: `ln -s <MAIN>/vendor vendor;
  ln -s <MAIN>/dl dl`. Without dl/ every boot fails with BootError "cannot load MoltenVK" (phase 11 L2a's first gate, 2026-12-15).
- Where Mac runs go: builds and tests in the lane's worktree (link the released core in, as above); the dev core
  tree is `runs/p30/devcore-mac` in the main checkout (one owner at a time); records under `runs/p9/<step>/` (ignored).
- The Mac dev core tree (`runs/p30/devcore-mac`) needs its own copies of `dl/azahar-src/src-nokeys.tar.xz` (`cp -c`),
  `core/` and `tools/` (build-core.sh runs `tools/untar_checked.py` from LAZ_ROOT; without it the unpack is refused).
  Build: `LAZ_ROOT=<tree> LAZ_CORE_PIN=<tree>/core/PIN-nokeys LAZ_CORE_PATCHES=<tree>/core/patches LAZ_CORE_LTO=OFF
  sh <tree>/tools/build-core.sh --build` under the Mac lock: about 27 minutes (2026-12-03); the unstripped dylib is
  `build-core/build/bin/Release/azahar_libretro.dylib`. Incremental: `cmake --build <tree>/build-core/build --target
  citra_libretro -j 4`.
- Pins for the phase: `openssl@3` 3.6.5 is `brew pin`ned until 911.7's last pre-push check (`brew list --pinned`);
  `brew unpin openssl@3` only after it. devkitARM on the Mac is recorded in `runs/p9/901/preflight.txt`; the probe app
  is built on the PC (r67.1), not here.
- The push check before every `git push origin p9` (plan section 4), private words on stdin only, never in a file:
  `<list-on-stdout> | python3 -I tools/pushcheck.py --needles - --base origin/main --out runs/p9/push-<n>.txt`.
  Its tests: `python3 -m pytest -q tests/python/test_pushcheck.py` ("13 passed").

## On the Windows PC (phase 7 on; every 3DS build, test and emulator run while the Mac was busy with other work)

The PC is shared with other projects. Before each emulator start: free RAM >= 2 GB + 0.9 GB per copy and free commit headroom >= 2 GB + 0.6 GB,
at most two copies, one job of ours at a time. A live session counts as a copy. `Failed to allocate Stream buffer` in the
logs probably means the graphics card's shared memory (BAR1) is full: stop a copy. Access, toolchains and the shared runners: the toolkit's docs/pc-worker/HANDOFF.md.
- MSYS2 lives at D:\lazpy\tools\msys64. A lane's clone gets a `cenv.sh` wrapper that starts every command with a
  clean environment: Python 3.10 first in PATH, then MINGW64, and `LAZ_STOCK_CORE` set.
- Phase 9 lanes live under D:\lazpy\p9\<step>\ (901's preflight under D:\lazpy\p9\901\), shipped the same way (tar over ssh,
  the script run with MSYS2 `bash -l`, never inline bash through PowerShell; the PC has no `cmp`). Every PC job of phase 9
  still takes the one shared lock D:/lazpy/p8/pc.lock; read-only checks do not. Phase 9's push check and the Mac lock are
  in the Mac section below.
- Phase 8 lanes live under D:\lazpy\p8\<step>\. The helper `runs/p8/bin/pc <dir> <step> <script>` is outside git. It
  uploads a folder with tar over ssh and runs its script in MSYS2 bash -l.
- A PC job that must outlive the Mac: `runs/p8/bin/pc-detach <dir> <step> <script>` starts it through WMI, outside ssh.
  Output: D:/lazpy/p8/<step>/detached.out, last line `DETACHED-RC n`. wsl.exe works in it with
  `export MSYS2_ARG_CONV_EXCL='*'`; without it MSYS2 rewrites /mnt/... paths. Use `set -o pipefail`, or a pipe hides the failure.
- In a lane: `make check && make && make test-version && make test-host`. Only `make check` takes llvm-mingw (MSYS2 has no
  `clang`); `make`, `make test-version` and `make test-host` need the plain MSYS2 mingw64 gcc (with llvm-mingw first the
  link fails: `ld.lld: undefined symbol pthread_equal`, D2 2026-12-15). `make check` runs with llvm-mingw's bin first on PATH (a copy of `cenv.sh` whose PATH starts
  `/d/lazpy/tools/llvm-mingw-20261104-ucrt-x86_64/bin:`). A lane refresh keeps `vendor/` or reruns `tools/fetch.sh --headers`. For the test app, use
  devkitARM r67.1 at C:\devkitPro-r67.1, never D:\devkitPro (r68). Then
  `sh <lane>/cenv.sh .venv/Scripts/python.exe -m pytest -q -rs tests/python` with `LAZ_REQUIRE_EMULATOR=1`.
- Our Windows core: dl/lazpy-core/azahar_lazpy_libretro.dll, from `tools/fetch.sh --lazpy-core` (until 911 that is still
  v1.3.0's lazpy.2 core). Its exports: lazpy_movie_play, lazpy_read_memory, lazpy_threads, lazpy_write_memory; the
  lazpy.3 core adds lazpy_exact_inputs and lazpy_fault; the phase 13 core (0020) adds lazpy_break, lazpy_stop,
  lazpy_step, lazpy_regs, lazpy_set_reg and lazpy_watch; the phase 16 core adds lazpy_camera_frame (0021), lazpy_nfc_place,
  lazpy_nfc_remove, lazpy_nfc_state and lazpy_nfc_read (0022), lazpy_net_enable, lazpy_net_take, lazpy_net_put and
  lazpy_net_state (0023): 21 in all.
- CI: test-windows.yml runs on push. test.yml, macos-live.yml and core-win64.yml run only on manual dispatch.

- CI: test-windows.yml runs on push. test.yml, macos-live.yml, core-win64.yml, test-linux.yml, core-linux.yml, host-bin.yml
  and linux-released.yml (the released Linux files in Debian 13, Fedora 45 and Ubuntu 24.04) run only on manual dispatch.
lock, needs core lazpy.5 and the four test apps in build/):
```
nice -n 10 python3 tests/p11_e2e.py --phase 16 --core build-core/azahar_lazpy_libretro.dylib --out runs/e2e-16
```
Expect "E2E golden: equal to tests/data/p16-golden.json (6 entries)" and "E2E: 39/40 PASS, 1 SKIP, 0 FAIL". `--phase 13`
and `--phase 12` run the older sets; `--only 39` picks one check.
