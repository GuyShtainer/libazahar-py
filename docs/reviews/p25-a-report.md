# Phase 25 lane A: base patch, export list, version, Mac dev build. Verdict: DONE

Branch p25-a (worktree .claude/worktrees/p25-a), tree clean, not pushed:
- 0f07b384 core/EXPORTS, tools/core_exports.py, core/patches/0026-lazpy-base.patch
- f88c008c version lazpy.6 (0005, PIN, PIN-nokeys, core/README.md)
- 33a23857 readers of the list, fault-switch refusal, old5_core fixture, tests

## Kept lazpy.5 core
runs/p25/core-lazpy5/azahar_lazpy_libretro.dylib, sha256 35053e45168a4019409a7bd33262cf119b7e295a7a53c9b47e66341cc2d09297
(same as build-core; -lazpy.5, 21 lazpy_, 25 retro_).

## Test lines (word for word)
- `20 passed in 131.54s (0:02:11)`  (tests/python/test_build_core_linux.py)
- `release_check self-test: 75 of 75 cases passed`
- `PASS exports: the .def of the patch series exports the 21 names of core/EXPORTS`
- `status_check: OK: 148 status files, 742 ledger rows each claimed once, entry file and page current`
- `map_check: OK: 160 files read, 26 top-level entries and 38 scripts covered, generated lists current`
- docs_check: rc 0. sh -n clean on the four shell scripts; shellcheck: only two info notes on old lines of build-core-win64.sh.
- All 26 patches on a fresh unpack: `patch --fuzz 0`, 0 rejects (again in the build: `applied 26 patches, 0 rejects`).
- --patch with two probe names added: hunk rewritten, applied at fuzz 0, both names at the end of the .def; restored.

## Build
2026-12-24 22:13:51 to 22:31:34, `build rc=0`, lock released (`free`). Log: runs/p25/devcore-mac/lane-a-build.log.
Core: runs/p25/devcore-mac/build-core/azahar_lazpy_libretro.dylib (24,809,296 bytes); unstripped one in build/bin/Release/.
- version string `-lazpy.6`
- nm -gU: 25 _retro_, 21 _lazpy_, 46 symbols in all; `core_exports.py --compare` rc 0
- `PASS symbols.ours the 25 retro_* names plus the 21 lazpy_* names`
  (gate_f2.symbol_findings called directly; `gate_f2.py --only symbols` needs a stock core, none here)
- gate_f2.keyblob_findings on this build: 0 findings (includes the new fault-bytes check)
- CMakeFiles/citra_libretro_common.dir/lazpy/hooks.cpp.o is in the link; LazPy::AppUnread/AppSend and
  AppletManager::LazpyAppSend/LazpyAppUnread are in the unstripped dylib.
- fault.h + hooks.h compile with -fsyntax-only at LAZPY_FAULTS 0 and 1 (`faults=0 ok`, `faults=1 ok`).

## Planted fault (lazpy_fault taken out of core/EXPORTS)
RED:   `FAIL exports: the .def of the patch series against core/EXPORTS: extra: lazpy_fault`
RED:   `FAIL symbols.ours azahar_lazpy_libretro.dylib: extra ['_lazpy_fault'], missing []`
GREEN after undo: `PASS exports: the .def of the patch series exports the 21 names of core/EXPORTS`
                  `PASS symbols.ours the 25 retro_* names plus the 21 lazpy_* names`

## For lanes B to E
- Source: runs/p25/devcore-mac/dl/azahar-src/build-src/azahar-unified-source-2126.2 (all of 0000..0026 applied).
- The fault macro takes a bare word, not a string: `LAZPY_FAULT(mix)`, read from env `LAZPY_FAULT=mix,other`.
  `-DLAZPY_FAULTS=1` on the command line works (fault.h has #ifndef). Include "citra_libretro/lazpy/fault.h".
- LazPy::AppUnread/AppSend take no lock: an export holds the kernel's HLE lock itself; the hooks already run inside a
  service call.
- In flags.make the flags variable is `CXX_FLAGSarm64` (not `CXX_FLAGS`); CXX_DEFINES and CXX_INCLUDES as usual.
- "Modified by" lines of all parts are in (hle.cpp/h and source.h/cpp are under audio_core/hle/). Add none.
- Nobody but 0026 may touch libretro.osx.def: core_exports.py ignores changes to it in later patches.
  The join adds names to core/EXPORTS and runs `--patch`.

## Differs from the brief / added
- tools/core_exports.py also has `--compare` (names on stdin), used by the three build scripts.
- tools/core_exports.py added to tools/build-files.txt, mkrelease.sh's archive and release_check's required list.
- release_check: win_def_count_findings is now win_def_check_findings (the script must compare, no number);
  new row "3 no fault switch (Windows)".
- core-win64.yml's load test reads core/EXPORTS. test-linux.yml needed no change.

## Open
- Not run: the CI workflows, the real Linux and Windows builds (Linux script tested with stub tools only),
  devcore-win64.sh, mkrelease.sh, any boot of the new core, the whole suite.
- old5_core has no user yet, so no test has run it (lane F or the join).
- No docs/storage/in-use.tsv row added for this /tmp report (not in my file list). Status item, hours row, handoff:
  main session.
- release_check now expects lazpy.6 (RELEASE_REV); fetch.sh still pins the lazpy.5 release until the next release.
