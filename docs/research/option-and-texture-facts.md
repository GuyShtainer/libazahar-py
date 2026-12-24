# Phase 25/26 facts (source reading only; nothing built or run), 2026-12-24

What was built from this (on `main`, core lazpy.6): the slider got its own export (`lazpy_slider`, patch
0032, any 0..100); texture and target lists and a read by physical address (`lazpy_read_phys`) are patch 0030. The
linear heap bug noted below is fixed on `main` (laz-1901). Run since, on a Mac with the test app: one slider value,
the lists and the read (`docs/USING.md` sections 12o and 12p). The rest of this file is as it was read before the build.

Marks: [R file:line] = read; [I] = inferred. Paths: A: = dl/azahar-src/unpacked/azahar-unified-source-2126.2/src/ ;
B: = patched tree dl/azahar-src/build-src/azahar-unified-source-2126.2/src/ ; L: = projects/_reference/libctru/libctru/ ;
other paths are relative to libazahar-py. Line numbers are A: unless marked B:.

## Q1. Re-reading options while an app runs

Path [R A:citra_libretro/citra_libretro.cpp:227-231]: when the frontend reports an update (GET_VARIABLE_UPDATE,
A:citra_libretro/environment.cpp:161), retro_run calls ParseCoreOptions(), System::ApplySettings(), UpdateLayout().
It does not call UpdateSettings() (input bindings, touch device). Our host always answers false [R host/env.c:187-189],
and azh_set_option is refused after boot [R host/api.c:420-430].

| Group | Re-apply does | Can change run or sound with unchanged value? | Where |
|---|---|---|---|
| Option parse | copies values into Settings; also sets stretching off, frame limit 0 | no | core_settings.cpp:1130+ [R] |
| Storage ("LibRetro Default") | CreateDir + SetUserPath with the same path | no [I] | core_settings.cpp:1074; common/file_util.cpp:935-942 [R] |
| Our patch options | plain copies; home/exact_watch read only while powered off; camera_name forced to "lazpy", flip 0 | no [I] | core/patches 0002, 0016, 0020, 0021 [R] |
| Layout (swap_screen) | overwrites it (would undo an L3 swap) | picture only [I] | citra_libretro.cpp ~240-270 [R] |
| Sound output | destroys and creates the sink, sets stretcher rate | no [I]: LibRetroSink has no state, frames are pushed straight to it | dsp_interface.cpp:20-28; libretro_sink.h:22-26 [R] |
| Stretching | stores a bool (stays false) | no | dsp_interface.cpp:35-37 [R] |
| Sound engine, CPU JIT | nothing: read only at boot | no | core.cpp:601-644 [R] |
| CPU clock | sets the timer scale factor | no | core.cpp:861; core_timing.cpp:46-50 [R] |
| Pad / APT / IR input | sets reload flags; input device objects are rebuilt at the next poll | no guest effect [I]; devices are stateless | core.cpp:866-881; hid.cpp:707, B:hid.cpp:121-167; applet_manager.cpp:1797; extra_hid.cpp:283 [R] |
| Motion (our default off) | factory "motion_emu" is never registered (only LibRetro::Input::Init, citra_libretro.cpp:89), so each reload makes a zero device and logs an error | no [I], but a log line | core/frontend/input.h:84-95 [R] |
| Camera | sets a reload flag THAT IS SAVED IN STATES; at the app's next capture the camera object is destroyed and recreated | **state bytes change**; same fed picture expected [I], lazpy camera's per-object state not checked | cam.cpp:32, 191, 1166-1167 [R] |
| Microphone | sets a change flag THAT IS SAVED IN STATES; while the app samples, the mic is closed and recreated | **yes**: with frontend input the new mic rewinds our fed audio to the start, buffered samples lost. With input "none" no audible effect | mic_u.cpp:180-182, 372-386, 404, 526-527; host/mic_cb.c open_mic_cb [R]; effect [I] |
| Renderer | recomputes layout, clear colour, picks a presentation pipeline; surface cache cleared only if filter/scale/custom textures changed | no | core.cpp:851-857; renderer_vulkan.cpp:731-745, 1016-1023; rasterizer_cache.h:104-124 [R] |
| Region / language | copy; language applies only until the preferred region is chosen | no | cfg.cpp:414-419, 1141-1150 [R] |
| Plugin loader (PLGLDR) | overwrites enabled / allow-change with settings values | **yes, rare**: undoes a guest's own IPC change [I] | core.cpp:891-895; plgldr.cpp:201-207 [R] |
| Layout geometry | SetGeometry, layout; OpenGL clear | no | B:libretro_window.cpp ~295-327; host/env.c:149-160 [R] |
| 3D slider | copies factor_3d | no (see below) | core_settings.cpp:1026-1027 [R] |

(core.cpp:841-849 GDB is compiled out in our build [I from our earlier patches]; nothing else in ApplySettings.)

### Slider verdict: give it its own small export
- HID's pad tick copies Settings factor_3d/100 into HID shared memory and the kernel shared page every time
  [R hid.cpp:315-316; event hid.cpp:673; rate about 234 Hz, hid.h]. So setting the one value is enough; it takes
  effect at the next tick with no re-apply [I]. video_core does not read factor_3d [I, grep].
- The options path is not clean for this: camera and mic flags enter states, a sampling app's fed audio restarts,
  PLGLDR values are overwritten.
- The option only allows 0..100 in steps of 10 [R core_settings.cpp:560-573]; an own export can take any 0..100.
- The host never signals "updated", so nothing later re-parses over the exported value [I]. It is not restored by a
  state load (the next tick rewrites shared memory from Settings): "host wins" [I].

## Q2. Physical texture address to the app's virtual address

Texture register: 28-bit field, physical = field x 8 [R video_core/pica/regs_texturing.h:73-78].

| Area (physical) | virtual = | Who has it | Source |
|---|---|---|---|
| VRAM 0x18000000, 6 MiB | p + 0x07000000 | all 3dsx; CIA/CXI if exheader maps it | L:include/3ds/os.h:59-61; core/memory.cpp:962-985 [R] |
| FCRAM linear, new window (p from 0x20000000) | p + 0x10000000 (0x30000000, 256 MiB) | kernel version >= 0x22C | kernel/process.cpp:291-303, 380-412; os.h:70-72 [R] |
| FCRAM linear, old window (p < 0x28000000) | p - 0x0C000000 (0x14000000, 128 MiB) | kernel version < 0x22C | same; os.h:47-49 [R] |
| QTM RAM (New 3DS) 0x1F000000, 4 MiB | p - 0x00800000 (0x1E800000) | only if the exheader asks; top 128 KiB never | os.h:51-53; kernel/memory.cpp:110-165 [R] |
| FCRAM as normal heap (0x08000000) | **no rule**: blocks mapped piecewise | n/a | kernel/process.cpp:305-345; kernel/memory.cpp:193+ [R] |
| DSP RAM 0x1FF00000 | same number | 3dsx: two read-only 32 KiB windows at 0x1FF50000, 0x1FF70000 | os.h:63-65; process.cpp:209-222 [R] |

- libctru's osConvertVirtToPhys tries new linear, VRAM, old linear, DSP, QTM, IO and returns 0 otherwise
  [R L:source/os.c:20-36]. libctru has no physical-to-virtual function [I, from os.h:158,165].
- Care: physical 0x1F000000 is QTM RAM, virtual 0x1F000000 is VRAM [R os.h].
- The allocators: normal heap at 0x08000000, linear by the kernel's choice, VRAM allocator at 0x1F000000
  [R L:source/system/allocateHeaps.c ~64-69; source/allocator/vram.cpp:19-23].

### Which linear window an app gets
- One only; Azahar maps no alias [R process.cpp:380-412]. Kernel version < 0x22C -> 0x14000000, else 0x30000000.
- .3dsx: forced to 0x23A -> new window [R process.cpp:209-222]. CIA/CXI: exheader kernel-version descriptor
  [R process.cpp:197-202; loader/ncch.cpp:221-226]; none -> 0 -> old [R process.h:168]. ELF path not checked.
- From outside: no host call reports it. Either probe both candidates (p+0x10000000 and p-0x0C000000) and take the
  mapped one, or read the exheader. From inside: svcGetProcessInfo type 20 gives 0x20000000 - window base
  [R kernel/svc.cpp:1976-1977].

### Physical addresses with no virtual address in the app, and what we can read
- FCRAM not linear-allocated by this process (free, other regions, or heap/code/stack pages, which have only
  non-linear addresses), QTM when unmapped (every 3dsx) and its reserved tail, IO, DSP outside the windows,
  AXI WRAM, MPCore [I].
- Our calls (core patch 0001 lazpy_read_memory; host/mem.c ~150-215; python/libazahar/memory.py) read only virtual
  addresses of the current process, -2 if a page is unmapped. No physical read exists. So the above are unreadable
  today except heap-backed FCRAM by its heap address, with no way to find that address from p [I].
- A read of a rasterizer-cached page flushes the GPU surface first [R core/memory.cpp ~174-240].
- Simplest cover for phase 26 [I]: one export that reads by physical address (core has GetPhysicalPointer /
  GetPhysMemRegionInfo, core/memory.cpp:897-938: VRAM, DSP, FCRAM, New 3DS extra); it would need the same GPU flush.

### SURPRISE (likely bug, read not run)
python/libazahar/memory.py:29-36 `_WINDOWS` probes linear only at 0x14000000-0x1C000000 and its comment (line 30)
calls 0x30000000 a duplicate alias. It is not: apps with kernel >= 0x22C, including every .3dsx and testapp
(linearAlloc: testapp stencil.c:60-61, scene3d.c:53), have their linear heap ONLY at 0x30000000. So domains()'s
"linear" is probably empty and the default search() probably skips the linear heap. An explicit read of 0x3xxxxxxx
works. tests/python/test_memory_search.py:262-265 uses a fake window, so no test would see it.

## Texture formats (A:video_core/pica/regs_texturing.h:86-99)

Bytes per 8x8 tile from texture_decode.cpp:19-55; decode from texture_decode.cpp:74-212 and common/color.h:65-157 [R].

| id | line | name | bpp | tile bytes | stored bytes of one texel |
|---|---|---|---|---|---|
| 0 | 86 | RGBA8 | 32 | 256 | A, B, G, R |
| 1 | 87 | RGB8 | 24 | 192 | B, G, R |
| 2 | 88 | RGB5A1 | 16 | 128 | LE u16: R 15-11, G 10-6, B 5-1, A 0 |
| 3 | 89 | RGB565 | 16 | 128 | LE u16: R 15-11, G 10-5, B 4-0 |
| 4 | 90 | RGBA4 | 16 | 128 | LE u16: R 15-12, G 11-8, B 7-4, A 3-0 |
| 5 | 91 | IA8 | 16 | 128 | byte0 alpha, byte1 intensity |
| 6 | 92 | RG8 (HILO8) | 16 | 128 | byte0 G, byte1 R; B 0, A 255 |
| 7 | 93 | I8 | 8 | 64 | intensity; A 255 |
| 8 | 94 | A8 | 8 | 64 | alpha; RGB 0 |
| 9 | 95 | IA4 | 8 | 64 | high nibble intensity, low alpha |
| 10 | 96 | I4 | 4 | 32 | even Morton index = low nibble, odd = high |
| 11 | 97 | A4 | 4 | 32 | same nibble order; RGB 0 |
| 12 | 98 | ETC1 | 4 | 32 | four 8-byte blocks |
| 13 | 99 | ETC1A4 | 8 | 64 | four 16-byte blocks: alpha 8, colour 8 |

Layout [R]:
- 8x8 tiles, row-major; a texel's index in the tile interleaves bits x0,y0,x1,y1,x2,y2 (x in the lowest bit)
  (video_core/utils.h:11-16). One row of tiles follows the previous by the stride (texture_decode.cpp:68).
- ETC1: the four 4x4 blocks of a tile are ordered left then right in the first half, then left then right in the
  second (index = x/4 + 2*(y/4)). Each block is a little-endian u64. ETC1A4: the 8 alpha bytes come first, 4 bits
  per texel, nibble index x*4 + y.
- ETC1 colour u64 (video_core/texture/etc1.cpp:28-117): bits 0-15 modifier magnitude, 16-31 sign, texel index
  4x+y; bit 32 flip (halves stacked vertically in y instead of side by side), bit 33 differential; 34-36 table of
  the second half, 37-39 of the first. Differential: base R/G/B at 59-63 / 51-55 / 43-47, signed deltas at
  56-58 / 48-50 / 40-42. Individual: R 60-63, 56-59; G 52-55, 48-51; B 44-47, 40-43. Modifier table etc1.cpp:17-26:
  (2,8) (5,17) (9,29) (13,42) (18,60) (24,80) (33,106) (47,183).
- Orientation: y counts rows from the start of memory. The software rasterizer samples memory row (height-1-t)
  [R video_core/renderer_software/sw_rasterizer.cpp:552-559, upstream comment: bottom to top; it marks ETC as
  unchecked]. So t = 0 is the LAST row in memory. Which way up an app's art looks depends on its own UVs [I].
- The decoder's `disable_alpha` debug mode gives other channels for IA8/IA4/A8/A4; ignore it for dumps.
