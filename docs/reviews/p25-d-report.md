# Phase 25 lane D: patch 0030 (texture and target lists, physical read). Verdict: DONE, with one deviation and one design point

Branch p25-d, worktree .claude/worktrees/p25-d, tree clean, not pushed.
- f5e6d4a8 core: patch 0030, the texture and render target list and the physical read
  (one file: core/patches/0030-lazpy-textures.patch, 436 lines)

## Deviation from the brief (main to accept or flip)
`MemorySystem::GetPhysMemRegionInfo` and its `PhysMemRegionInfo` are PRIVATE (core/memory.h, the `private:` block above
`GetPhysMemRegionInfo`), so lazpy_read_phys cannot call it as section D step 4 says. I did not edit memory.h.
`InOneRegion` in lazpy/textures.cpp checks the same four regions from the public constants (VRAM, DSP RAM, FCRAM at the
New 3DS size, N3DS extra RAM, as core/memory.cpp's `memory_areas`) with the brief's 64-bit test
`addr >= start && addr + len <= end`, then uses the public `GetPhysicalPointer`. Same behaviour; the cost is that the
region list exists twice. The other way would be a public accessor in memory.h (one more edited Azahar file, which has
no "Modified by" line from 0026).

## Design point for main (built as written; L5 passes either way)
`lazpy_tex_list` gives the SHOWN list, and only `tex_frame()`, which the host calls BEFORE each retro_run, moves the
built list there. So after run N the caller sees the list of the frame before N, and right after `tex_watch(1)` (also
when the host re-sends it after a load or reset) one frame gives an EMPTY list; two are needed.
If main wants "the frame just run": in lazpy_tex_list replace `watch->lists[watch->building ^ 1]` by
`watch->lists[watch->lists[watch->building].count != 0 ? watch->building : watch->building ^ 1]`
(a frame that drew nothing still keeps the last list). Otherwise USING and lane I must say "run two frames".

## Exports added (all return int)
lazpy_tex_watch(int on), lazpy_tex_frame(void), lazpy_tex_list(uint32_t *out, uint32_t row_words, uint32_t rows,
uint32_t *dropped), lazpy_read_phys(uint32_t addr, void *out, uint32_t len).
core/EXPORTS and the .def are untouched (join).

## Behaviour the brief did not spell out
- tex_watch: on other than 0/1 -> -3; software renderer -> -6 for 0 and 1; allocation failed -> -1.
- tex_frame and tex_list while not watching -> -1.
- tex_list: null pointer, 0 words or 0 rows -> -3; a row longer than 16 words is zero past 16; returns rows written.
- `dropped` counts USES that did not fit (not distinct textures); a repeat of a listed row still counts when full.
- A repeat takes the newer viewport only; levels, stride and flipped stay from the first use.
- Fault `cube`: cube rows appear only on the frame the cube surface is new.

## Checks (word for word)
-fsyntax-only with A's flags.make, precompiled-header options left out, rc=0 and warnings=0 for each, at faults=0 and 1:
  faults=0|1 citra_libretro/lazpy/textures.cpp
  faults=0|1 video_core/renderer_vulkan/vk_rasterizer.cpp
  faults=0|1 video_core/renderer_vulkan/vk_rasterizer_cache.cpp   (instantiates rasterizer_cache.h)
  faults=0|1 video_core/renderer_opengl/gl_rasterizer.cpp
  faults=0|1 video_core/renderer_opengl/gl_rasterizer_cache.cpp
  The GL files are not part of the Mac build: checked with -DENABLE_OPENGL and externals/glad/include added.
Patch alone, `patch -p1 --forward --batch --fuzz 0` on a fresh copy of A's source: `patch alone: identical to b`
Throwaway scratch check of the list code (not committed): `list ok` (1100 adds -> 1024 rows, dropped 76; repeat adds
a use and takes the viewport; order kept; six faces six rows; stride conversion).
tools/docs_check.py: its PASS lines, ending `PASS images`.
`status_check: OK: 148 status files, 742 ledger rows each claimed once, entry file and page current`

## Unproven
- No build and no boot: linking (video_core's reference to LazPy::tex_watch), the exports in the .def (join), the
  lists' content, the fault `cube` going red (L5), read_phys on real data, speed with the list off.
- read_phys flushes the GPU outside retro_run: on OpenGL (Linux, Windows) that needs the context current there.
- GL and Windows/Linux compiles with their own flags.
- The list stays on if a game is unloaded while watching (nothing frees it but tex_watch(0)).

## Text for the docs
core/README.md patch list: `0030-lazpy-textures.patch` | The textures and render targets a frame's draws use
(lazpy_tex_watch, _frame, _list) and a read of guest memory by physical address (lazpy_read_phys); new files
citra_libretro/lazpy/textures.*, one null test per hook in the rasterizer cache and both rasterizers while off.
USING: stride is in pixels; read gives the memory as it is now, between frames only; see the design point above.

Scratch runs/p25/d/: the a, b and t source copies are deleted; syn.py, edit.py, listcheck.cpp remain (safe to delete).
