# Scripts

- `tools/`: `mkprogress.py` (writes `docs/progress.html` and the lists in `docs/status/README.md`), `status_check.py`
  (items, handoff rows, hours rows), `mkmap.py` (writes `docs/map/gen/`), `map_check.py` (paths in docs exist, every
  top-level entry and script folder is mapped), `storage_check.py` (every scratch path in `docs/storage/` maps, 30 GB
  cap; in the pre-commit hook).
- `tools/check-obinary.sh`: every `open(` in `host/` must carry `O_BINARY` (0 on POSIX; Windows CRLF-translates without
  it); prints `check-obinary: ok N open() sites` or the offending lines and exits 1. Run by `make check` and
  `make test-host` on Windows.
- `tools/pc/` (`devcore-win64.sh pkgs|src|configure|build`): the native MSYS2 MINGW64 dev build of the core on the PC (laz-908a;
  LTO off, no strip, link map, MSYS2's OpenSSL; a dev helper, never the release path). Takes the PC lock per job.
- `tools/win/` (`live_pc.py`, `stage_live.py`): the PC side of live sessions (laz-1003): the launcher the ssh call runs, and the
  stager that copies a commit's python to `D:\lazpy\live\<sha10>` and checks host/core hashes (`stage: ok sha=...`).
  The Mac side is `tools/live_remote.py --config runs/p10/l2/remote.json put|start|do|copy-sd|stop` (config ignored).
- `tools/build-core.sh`: verifies (or fetches) the pinned Azahar tarball, unpacks it with `tools/untar_checked.py`,
  applies `core/patches/` with `--fuzz 0`, configures, and with `--build` or `--detach` builds
  `build-core/azahar_lazpy_libretro.dylib`. `tools/untar_checked.py` pre-scans a tar.xz, refuses unsafe members,
  then extracts with `filter="data"` (Python 3.12+).
- `tools/build-core-linux.sh`: the Linux x86-64 core, `build-core/azahar_lazpy_libretro.so` (gcc-12, Ninja, static OpenSSL):
  `--configure-only`, `--build`, `--detach`; refuses a core with wrong exports, extra libraries, an RPATH, key data, a
  build path or a wrong version. Tested with stub tools by `tests/python/test_build_core_linux.py`; built for real by `test-linux.yml`.
- `.github/workflows/test-linux.yml`: jobs host and core-live on ubuntu-24.04 (lavapipe); skip lists
  `tests/data/allowed-skips/linux.txt` and `linuxlive.txt` (`skips_check.py --list linux|linuxlive`). Started by hand.
- `tools/maclock.sh take|release <lane>|status`: phase 9's Mac lock (a `mkdir` lock in the main checkout's
  `runs/p9/mac.lock`, holder lane and time inside); `tests/maclock_test.sh` tests it (planted RED: `MACLOCK_PLANT_RED=1`).
- `tools/pushcheck.py --needles -`: the p9 push check: stop-list files, commits `base..head` scanned for home paths,
  other emails, MAC and private IPv4 addresses and the private words (read from stdin only, never echoed), the
  no-reply identity, `status_check --strict-handoff`; prints PASS, FAIL or MANUAL per part; tested by
  `tests/python/test_pushcheck.py`.
- `tools/fetch.sh`: MoltenVK and headers (no flag), or the parts named (`--moltenvk --headers --lazpy-core --testapp
  --host`), sha256-pinned; our core, the test app and the prebuilt host come from the release (`LAZ_RELEASE_BASE`
  overrides its URL). `tools/fetch-mesa.sh`: the pinned MSYS2 Mesa (lavapipe) packages for the Windows emulator CI.
- `tools/mknotices.py`: writes `NOTICES.md` from the link line, the `.o.d` dependency files and the licence texts;
  exits 1 on an unknown path, component or notice.
- `tools/linux_needs.py`: what a released Linux binary needs of the system (NEEDED, newest GLIBC and GLIBCXX), read
  from the file; exit 1 when newer than the guide says. `core-linux.yml` and `host-bin.yml` run it.
- `tools/linux_released.sh`: the steps of `linux-released.yml` in a clean system: install the wheel and fetch, the
  planted missing Vulkan loader, doctor and one picture.
- `tools/mkhostnotices.sh`: writes the Windows host zip's `NOTICES.md` from the MSYS2 licence texts of what the host
  links statically (zlib, winpthreads, the mingw-w64 runtime, libgcc).
- `tools/mkrelease.sh <tag>`: stages the release assets deterministically in `runs/release/<tag>/`
  (`--host-artifact-win DIR`, `--host-artifact-mac DIR` add the prebuilt host zips).
- `tools/release_check.py <dir>`: the release's machine checks (`--skip-pins`, `--pre-push`, `--plant-red`).
- `tests/gate-a.sh <app.3dsx>`: step A's gate (8 checks in a temporary fresh copy; `KEEP=1` keeps it).
- `tests/gate-b.sh`: step B's gate (`RUNNER=fe2` default, or `RUNNER=azhost`); one PASS/FAIL line per check.
- `tests/gate_c.py`: step C's gate (scenarios a1, a2, b-f: frame-exact input, touch, circle pad, stops, raw shots,
  SD seeding; 28 checks); `tests/checks_c.py` its checkers, `tests/testapp_log.py` the test app's log parser.
- `tests/python/`: step D's pytest suite. Fast (no emulator): inputs, errors, the map, the worker client against
  `tests/python/fakeworker.py`, the ABI check. Slow (`slow` marker, needs the core and `build/testapp.3dsx`): C's
  checks through Python, crashes and stalls, the 200,000-frame batch, savestates and state boot (`runs/d-pytest/`,
  times in `runs/d-pytest/state-times.txt`). `conftest.py` has the fixtures (`host_paths`, `stock_core`,
  `lazpy_core`) and the core header line; `d_helpers.py` the shared boot and log helpers. Every crash test leaves a
  Python crash report in ~/Library/Logs/DiagnosticReports.
- `python/libazahar/`: the package: `emulator.py` (Emulator), the worker and its client, the ABI and map readers,
  paths, inputs, results, errors. `docs/USING.md` is the user guide.
- `tests/host/`: the pure host modules' unit tests, built by `make test-host`.
- `tests/check_testapp.py`: `markers`, `log` and `event` checks on the test app's output; exports
  `read_png_rgba(path)`, a filter-0 PNG decoder (import it with the absolute `tests/` path; `-I` drops the script
  folder from `sys.path`). Copied from Gen3D on 2026-11-12 (3DPlatinum's design).
- `tools/docs_check.py`: step H's gate over the docs: README numbers against their sources, the example and steps
  blocks, links, forbidden claims, the first paragraph; `--plant-red`, `--emit-steps`.
- `tools/clone_check.sh`: the fresh-clone check (clone, the README's steps and build blocks, the quickstart, the
  full pytest); `--dry-run` prints the steps, `--no-build` takes the README's no-compiler route (`fetch.sh --host`).
