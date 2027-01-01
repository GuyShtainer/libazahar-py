# Top-level folders and files

- `prototype/`: the spike's one-file C host (`prototype/fe2.c`), reference only; see `prototype/README.md`.
- `host/`: the C host library `libazhost.dylib` (the `azh_*` API in `host/azhost.h`) and the `azhost` CLI
  (`host/azhost_main.c`); the pure parts are `host/version.c`, `host/crop.c`, `host/png.c` (prototypes in
  `host/azh_pure.h`); `host/options-default.txt` is the 32-key option profile.
- `Makefile` (top level): builds the host; `make check` runs the clang analyzer, `make test-version` the version
  test, `make testapp` delegates to `testapp/`.
- `testapp/`: the 3DS test app (libctru, GPLv3): corner markers, per-frame log, `control.txt` events, 2D/3D, busy
  boot; builds `build/testapp.3dsx`; `testapp/README.md`.
- `testapp-tone/`: a second 3DS test app (GPLv3): a 440 Hz tone from frame 60, for the audio capture test; `make
  testapp-tone` builds `build/testapp-tone.3dsx`; `control.txt` also makes leaks and sound faults for the memory and sound checks; `testapp-tone/README.md`.
- `testapp-probe/`: a third 3DS test app (GPLv3): reads HID and IR_RST at about 0, 8 and 15 ms after VBlank, an
  unmapped store in `probe_fault_here`, svc 0x11, all in a fixed ring the host reads; `make testapp-probe`;
  reader `tests/python/probe_ring.py`; `testapp-probe/README.md`.
- `testapp-connect/`: a small test app (GPLv3): one non-blocking TCP socket, `connect` repeated to 127.0.0.1, each
  result's errno name in an SD file; `make testapp-connect`; live test `tests/python/test_p25_connect_live.py`;
  `testapp-connect/README.md`.
- `testapp-camnfc/`: a fourth 3DS test app (GPLv3): opens `cam:u` and `nfc:u`, captures frames, reads and writes a tag app
  area under our own id; state in the global `g_camnfc`; `make testapp-camnfc`; gate `tests/gate_p16_a.py`; `testapp-camnfc/README.md`.
- `testapp-uds/`: a fifth 3DS test app (GPLv3): local wireless through `nwm::UDS`; a role file picks host or client, it sends
  numbered packets with checksums; state in the global `g_uds`; `make testapp-uds`; `testapp-uds/README.md`.
- `testapp-sdopen/`: a sixth 3DS test app (GPLv3): each button opens a new file on the SD card, in ext data or in NAND, so a test sees
  which folder a restored state writes to; `make testapp-sdopen`; `testapp-sdopen/README.md`.
- `testapp-files/`: a seventh 3DS test app (GPLv3): reads two files from its RomFS and writes a save, packed as `.cxi` and
  `.cia` for the patch and replaced-file tests; `make testapp-files`; `testapp-files/README.md`.
- `core/`: our patched Azahar libretro core: `core/PIN` (the pinned 2126.2 source), `core/patches/` 0000-0006
  (notices, memory exports, repeatable-run options, retro_run returns on error, log filter, version suffix,
  movie play), `core/options-lazpy.txt`, `core/README.md`.
- `tests/`: step gates and checkers (see `docs/map/tools.md`); `tests/test_version.c` is the host test of the
  version rule.
- `python/`: the Python package `python/libazahar/` (installed editable through `pyproject.toml`); `docs/USING.md` is
  its user guide.
- `docs/`: status folders, maps, research, the plan (once written), `docs/hours.tsv`, the generated
  `docs/progress.html`.
- `tools/`: the status and map scripts (see `docs/map/tools.md`).
- `README.md` (public, honest status), `LICENSE` (GPLv3), `CLAUDE.md` (agent guide), `.gitignore`, `.gitattributes` (LF checkouts, also on Windows),
  `pyproject.toml` (the package: editable install, wheel and sdist), `MANIFEST.in` (keeps `tests/` out of the sdist).
- Ignored, never committed: `dl/` (the downloaded Azahar libretro core and MoltenVK), `vendor/` (libretro and Vulkan
  headers), `runs/`, `live-remote-out/` (default output of
  `tools/live_remote.py`; the shots in it belong to whoever ran it), `.pytest_cache/`, `.venv/` (the editable-install venv), `roms/`, `sdmc/`, `build/` (host and
  test app output), `build-core/` (our core's build: `build.log`, `build.pid`, `build.exit`,
  `azahar_lazpy_libretro.dylib`), `.claude/` (lane worktrees under `.claude/worktrees/<lane>`).
- `examples/`: runnable examples (`quickstart.py`, the README's block; `pool_shots.py`; `memory_watch.py`, our core
  only); `examples/README.md`.
- `.github/`: CI, `.github/workflows/test.yml` (started by hand): the host build, `make test-host` and the fast
  Python tests on a macos-15 runner, Python 3.10 and 3.14; no core, no emulator.
- `STATUS.md`: what works, what is measured, what is not tested, and what is next.
- `docs/HOST-API.md`: the C host API (`azh_*`) and the `azhost` CLI, exit codes and stop reasons.
- `CITATION.cff`: what GitHub's "Cite this repository" shows; the credit is a request (README, "Free to use, free to change").
- `NOTICES.md`: generated licence notices (`tools/mknotices.py`); also inside the core's release zip.
- `core/PIN-nokeys`: the pin of the source asset (Azahar's tarball minus the drop list); `core/OPENSSL.md`: where
  the statically linked OpenSSL came from and how to rebuild it.
- `docs/release-notes/`: the release notes per tag.
- `python/libazahar/_net_router.py`: wireless packets between copies: made-up addresses, parse, delivery order; pure, no emulator.
- `tests/python/test_p16_wireless.py`: router, wireless worker ops, console ids, a copy in a link; no core needed.
- `tests/python/test_p16_slots.py`: `acquire_many`, all or nothing.
- `python/libazahar/_memuse.py`: free heap, linear memory and VRAM and their trend over a run (`memory_use`, `watch_memory`).
- `python/libazahar/_sound.py`, `_sound_cli.py`: silence, clipping and gaps in samples or a WAV (`sound`); standard library.
- `python/libazahar/wireless.py`: `Wireless`, a link of 2 to 8 copies stepped together, and `WirelessResult`.
- `tests/python/test_p16_wireless_live.py`: the link on a real core with testapp-uds; one test per row N1 to N17 of the plan.
  Its lobby state, made before A is pressed, is kept outside git with its recipe: `runs/p16/w5b/keep/`.
- `tests/python/test_paths.py`: the default core path and the `LAZ_STOCK_CORE` skips.
