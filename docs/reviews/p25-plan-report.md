# Phase 25 plan: planner's report (laz-2500, 2026-12-24)

Written: `docs/plans/phase-25.md` (rev 1). Nothing else in the repo changed; no build, emulator, PC, agent or commit.

## Checked, and how (reading only)
- Azahar patch points: opened in the patched lazpy.5 source under `dl/azahar-src/build-src/`. Shell/battery/steps (`ptm.cpp`, `shared_page.cpp`), message slot (`applet_manager.cpp`, `apt.cpp`), voice loop and ramp (`hle.cpp`, `source.cpp`), texture lookups (`rasterizer_cache.h`), physical memory (`memory.cpp`), slider (`hid.cpp`), drain and write call (`citra_libretro.cpp`), state compression, cheats, recorder, registers, cycles.
- libctru's side: `apt.c` (sleep query, accept, wake, POWER click, close order, command 4) and `ptmu.h`.
- Host and Python anchors: branch `p20` at 62bd80b9 (bind pattern, ABI, state paths, `emulator.py`).
- Roadmap entries of phases 25 and 26, phase 21's plan as it stood (its poke list takes new kinds; no new host event is needed), phase 19's M6, build scripts, `docs/hours.tsv`.
- `python3 -I tools/docs_check.py`: all 8 PASS. `python3 -I tools/map_check.py`: OK. Run again after the last edit.

## Differences from the roadmap
- 14 small patches plus a base patch instead of 8, so that one part can be left out by deleting one file.
- The slider needs a small core export; re-reading all options would disturb camera and microphone (`docs/research/option-and-texture-facts.md`).
- Hours 8-20 instead of 37-67: from the length of single patch lanes, not from phases 13 and 16. An estimate; the plan says when to go back to the larger number.
- The core's sentence on encrypted files is replaced in the host, not patched.

## Not checked (marked [I] in the plan where it matters)
1. Whether the linker's export list takes the wildcard `_lazpy_*` and CMake the glob. Lane A proves it first.
2. Whether a lane can syntax-check with the dev tree's flags in its own source copy.
3. Whether a lazpy.5 state loads on lazpy.6 and back; whether a state saved asleep wakes in a fresh instance. Follows from what is saved; rows L6 and L2 prove it.
4. Speed cost of the hooks, gain of the cheaper drain and of lighter compression: no figures yet.
5. Phase 26's needs come from its roadmap entry; it has no plan yet.
6. Everything about a real console: when it suspends, its POWER menu, its battery bars.

## For the main session
- Add a row for `/tmp/libazahar-py-p25-plan-report.md` to `docs/storage/in-use.tsv` (I was told to write only two files).
- `docs/research/option-and-texture-facts.md` may still name the missing 0x30000000 window in `memory.py`; it is fixed there (`memory.py:35`).
- Phase 21: `back()` must be able to set controls to their value at the point; phase 25's step P3 adds the kinds after phase 21 is merged.
- Core sources, dylibs and dev trees stay out of git; the fault patch lives in `core/patches-dev/`, and the release check must refuse a core with `LAZPY_FAULT` in it (new check in `tests/gate_f2.py`, step K0).
