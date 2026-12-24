libazahar-py files test app: a `.cxi` and a `.cia` with a RomFS (`a.txt`, `b.txt`) and 128K of save data, for the tests of patches and replaced files. At the start it mounts its RomFS and keeps it open, reads both files, formats its save data and writes `save.txt`; each A press reads `b.txt` again. It draws one clear colour. Results are in the global `g_files`; `k_built` is a word for a patch to change.

`g_files`: u32 `magic` (0x454C4946), `frame`, `built`, `reads` (files read: 2 after the start, 1 more per A press), `save_result` (0 = the save was written); char `a[16]`, `b[16]`.

Build: `make testapp-files` in the repository's root gives `build/testapp-files.elf`, `.cxi` and `.cia`. It needs devkitARM and makerom (`LAZ_MAKEROM=/path/to/makerom`, else `makerom` on the PATH). No built pack is committed. Licence GPLv3 or later.
