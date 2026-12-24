# laz-2300 phase 23, lane L: the live rows (2026-12-24)

Verdict: V1 and V2 pass on the Mac and on the Windows PC. Both planted faults went RED on the Mac. No product bug, no product change.

## Commit (branch p23-l, not pushed)
dcbf3e3a test: the core boots a patched, modded .cia and its state loads elsewhere (laz-2300)
  tests/python/test_p23_live.py (new, marked slow), tests/python/conftest.py (fixture files_app, in CORE_FIXTURES),
  files_app added to LAZ_OPTIONAL_INPUTS in test-linux.yml, macos-live.yml, test-windows-live.yml.
Before it: tools/docs_check.py (last lines PASS) and status_check --strict-handoff (OK).

## Checks without an emulator (runs/p23/L/precheck.py, on D's packs; sha256 equal to runs/p23/D)
write_program equals D's .cxi: True 86016
romfs(): (73728, 12288); a.txt 15 b'file a original', b.txt 15 b'file b original'
k_built at 0x10f000 size 4; code[0xf000] = 11111111; code 73728 bytes
g_files at 0x111b08 size 52
The .cxi's code is compressed (exheader flag 1, section 41632 bytes, unpacked 73728), so V1 boots a rebuilt copy of a compressed program.

## Mac (core published lazpy.5, sha256 0451569ebd73, from runs/p19/cxi/core via LAZ_CORE; lock p23-L, released each time)
green:  tests/python/test_p23_live.py::test_v1_v2_a_patched_and_modded_cia_boots_and_its_state_loads_elsewhere PASSED
        1 passed, 1 warning in 6.80s
again after both faults undone: PASSED, 1 passed, 2 warnings in 10.82s
(warnings: LoadWarning, the Mac was loaded by other sessions, 49.9 on the first run)

## Planted faults (Mac; undone with git checkout, tree clean)
V1, _ncch.write keeps the old RomFS offset: RED
  E  AssertionError: Files(magic=1162627398, frame=28, built=572662306, reads=2, save_result=0, a=b'file a patched!\x00', b=b'file b original\x00')
  1 failed, 1 warning in 3.56s
V2, second Emulator without mods=, LAZ_STATE_ANY_APP=1: RED
  E  AssertionError: Files(magic=1162627398, frame=33, built=572662306, reads=2, save_result=0, a=b'file a patched!\x00', b=b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00')
  1 failed, 2 warnings in 9.72s
For the fault runs only, the worker also got rule 5's signal handlers (temporary, undone); no crash happened.

## Windows PC (tree C:/lazpy/w/p23-l at dcbf3e3a; host and core copied from D:/lazpy/p8/p19/{host,core}, read only)
start 22:02:21: RAM 8726 MB, commit 10219 MB free, copies 0
core=...\build-core\azahar_lazpy_libretro.dll kind=lazpy
tests/python/test_p23_live.py::test_v1_v2_a_patched_and_modded_cia_boots_and_its_state_loads_elsewhere PASSED
1 passed in 3.54s;  guard: quiet
First .cxi boot on Windows: it works (the untouched-.cxi fallback was not needed).

## Cleanup
C:/lazpy/w/p23-l removed (Test-Path False); PC lock absent; Mac lock free; no process of mine left on the PC.
runs/p23/L holds only logs and scripts (52K). My memory guard script looked for its stop file one folder above the tree's;
I made that file by hand and the guard ended.

## Stays unproven
- Faults were not run on Windows. Linux and the CI workflows were not run.
- Not booted: a .3ds or .3dsx with patch=, code.bin or code.bps, IPS on a whole file, a plain untouched .cxi on its own.
- No real console, no packer but makerom 0.19.0.
- The fast suite and the whole suite were not run here.

## For the main session
- This worktree (and MAIN) has no dl/lazpy-core: live tests need LAZ_CORE set (or build-core linked, which is the dev core 35053e45, not the published one used here).
- Storage: this report is a new /tmp/libazahar-py-* file and needs its row in docs/storage/in-use.tsv (docs/ is yours). runs/p23 has its row.
- Text for the docs: a .cxi boots on Windows as well as on the Mac (docs/research/cxi-boot.md says "Not tried: Windows").
