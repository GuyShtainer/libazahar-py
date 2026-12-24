# Legal look at core patches 0026 to 0040, before the release core is built

Read at branch p26, commit 5656aa20, 2026-12-25. Scope: the eleven patches 0026 to 0040, core/EXPORTS, core/README.md,
python/libazahar/_textures.py. Compared with the pinned Azahar source (2126.2). Read only; nothing was changed.
This is an engineering audit, not a lawyer's advice.

## Verdict: FIX FIRST

One notice in patch 0026 is untrue (A1). It is no infringement and no takedown risk: the file does carry a dated notice
naming us. But the test set for this audit is "true for that patch", and the fix costs a new core once the core is built.
No blocker of the other kinds: no foreign code found, no keys, no way round a protection, no code list, no title id.

## A. Fix BEFORE the core is built (each changes a patch checksum)

A1. core/patches/0026-lazpy-base.patch:78, notice in citra_libretro.cpp: "patch 0031 (drain of queued GPU work)". Untrue.
    lazpy_drain calls DrainAsyncOperations, which waits for the kernel's pending async operations (files, network and
    the like: kernel.h:411 AreAsyncOperationsPending). It is not a GPU drain. Patch 0031's own text (line 1) says "async work".
    Replace the line with:
    `+// Modified by libazahar-py, 2026: patch 0031 (lazpy_drain: waits for pending async operations).`

A2. The same patch, lines 300, 310 and 320, notices in rasterizer_cache.h, gl_rasterizer.cpp and vk_rasterizer.cpp:
    "(texture and render target list, physical read)". The physical read is in our own textures.cpp, not in these files.
    Minor; do it in the same edit. Replace with:
    `+// Modified by libazahar-py, 2026: patch 0030 (hooks for the texture and render target list).`
    The hunk context in patch 0030 lines 380 and 412 quotes the old line and must change too, or the patch will not
    apply with fuzz 0.

A3. Decide before the build: the core's two "must be decrypted" sentences (Azahar's citra_libretro.cpp:385 and :537).
    legal-phase-23-26.md section 2 says "Reword the core's own message with the next core build". This is that build,
    and no patch does it. The phase 25 item (line 74) still lists it. The law does not demand it, and encrypted files
    stay refused either way.
    - Way 1, host only (enough): the host already swaps the sentence at boot (host/api.c:440, host/controlsev.c:223).
      Three places still pass the raw text: the log line host/env.c:89, the reset error host/api.c:567 and the first-frame
      error host/run.c:135. Send them through the same function. No core change. Until then the sentence "the core's
      own text never reaches a user" (phase-27.md:123) is not fully true.
    - Way 2, core too: a small patch with its own dated notice and README row. The host finds the sentence by the
      word "decrypted", so the host and Python checks must learn the new sentence and keep the old ones for older cores.
    Recommended: way 1, with a line in the phase 25 item that the core text stays.

A4. Only if a part is cut: the notices of all parts stand in 0026. Cutting steps (0034) makes 0026:279 and :290 untrue
    (ptm.cpp, ptm.h). Cutting sleep (0040) makes 0026:190 and :268 untrue (applet_manager.cpp, apt.cpp). Remove those
    lines with the part, and repair the hunk context in 0027 (line 127) for a steps cut. Cheats and cycles
    change no Azahar file, so nothing is needed there.

## B. Docs and Python only (no effect on the core)

B1. python/libazahar/_textures.py:3-5 names the Azahar files and "GPLv2-or-later" but carries no copyright line. The house
    rule (legal-phase-23-26.md section 5: "keep its notice") and phase-27.md:125 ask for it, and _romfs.py and _ncch.py
    have it. Must be done before the release. Replace the first sentence of that paragraph with:

        Written from Azahar's source (2126.2, read on 2026-12-24): ``video_core/texture/texture_decode.cpp``,
        ``etc1.cpp``, ``video_core/utils.h``, ``common/color.h`` and ``renderer_software/sw_framebuffer.cpp``.
        The notices of those files stand here:

            Copyright 2014, 2017 Citra Emulator Project
            Copyright 2017-2026 Citra Emulator Project / Azahar Emulator Project
            Licensed under GPLv2 or any later version

    2026-12-24 is the day the file was committed; correct it if the source was read on another day.

B2. core/README.md:91 "Every patch hunk is GPLv2 or later, as the file it patches." Untrue since before these patches:
    0020 changes 0BSD files (dynarmic) and one GPLv3-or-later file (core.cpp), and 0013 copies an MIT class (VMA).
    Replace with: "Every patch hunk has the licence of the file it patches: GPLv2 or later for most, GPLv3 or later for
    `src/core/core.cpp`, 0BSD for dynarmic; the class copied from VMA in 0013 is MIT."

B3. core/README.md:55 "There is no 0024, on purpose". 0033, 0036, 0037 and 0039 are missing too. A reader of the published
    source should not think that patches were held back. Replace with: "The numbers 0024, 0033, 0036, 0037 and 0039 are
    unused, on purpose: no patch is missing."

B4. core/README.md:57-63 "Leaving a part of lazpy.6 out": add "and its 'Modified by' lines in patch 0026" (see A4).

B5. core/README.md:64: remove the stray work mark `<!-- p25 live: L1 -->`.

## C. The six questions

1. Notices. The script's result was repeated: 36 patches, 23 files made, 65 changed, 0 gaps. By hand: every new file has
   "Copyright 2026 libazahar-py" and "GPLv2 or any later version" (0026:85, 119, 162; 0027:10; 0028:10; 0029:167, 251;
   0030:10, 210; 0032:9; 0034:8; 0035:7; 0038:8; 0040:11, 76). Every changed file has a line for the patch that changes
   it, true except A1 and A2. The date is a year only, and the new lines leave out "Licensed GPLv2 or later, as this
   file". Both are acceptable: the year is the form accepted for 0020 to 0025, and the licence stands two lines above.
   Every Azahar file changed by 0026 to 0040 is GPLv2 or later, so the wording fits.
   Close to Azahar's code: the region list in 0030:108-116 follows GetPhysMemRegionInfo and says so. LazpyAppSend
   (0026:227) follows SendNotification and sits in the same file, under that file's notice. No copied code without credit
   was found.
2. Sources. No sign of a Nintendo SDK, a leak or a non-free project. The numbers are functional facts already in the pinned
   source: message numbers (applet_manager.h:54-67), clock rate (core_timing.h:37), memory regions (memory.cpp:900),
   battery bits (shared_page.h:41). "SleepIfShellClosed" (0040:151) is a function name in libctru (zlib licence); no libctru
   code is copied, only its behaviour described. The hash in 0030:47-51 uses the public FNV-1a constants.
   Not checked: a word-for-word comparison with the 3dbrew pages, because the site refused the request (403). The comments
   describe our own hooks and do not read like wiki text.
3. Keys and protection. Nothing. No patch touches key loading, decryption, signatures or a loader. 0007 and 0008 are the
   same as in v1.6.0; of the older patches only 0005 changed (the version text, lazpy.5 to lazpy.6). Encrypted files stay
   refused. The new physical read (0030:193) reads the emulated program's memory in four RAM regions, which is debugging.
4. Cheats, lid, battery, POWER, sleep. No legal problem. 0038 lists and switches what the user's own cheat file loaded: no
   code list, no title id, no download, nothing written. Lid, battery, POWER and sleep only change what the program is told;
   the comments say so (0027:15, 0028:14, 0040:80).
5. _textures.py. It names Azahar's source and never says "clean room", but lacks the copyright lines: B1. "Written from the
   layout that Azahar's source describes" is softer than what happened; B1's text is plainer. The ETC1 table (line 34) and
   the tile order (line 32) are facts of the format. The code is written differently from Azahar's.
6. Wording. Before the build: A1, A2 and the decision in A3. Docs and Python: B1 to B5. Not worth a new core: the comments
   that say "game" (0029:197, 0030:93, 0031:12, 0038:12, 0038:29).

## D. Seen on the way

- The p26 worktree is in the middle of a merge (README.md, STATUS.md, docs/USING.md have conflicts). The files in this scope
  equal commit 5656aa20. Finish the merge before the commit the core is built from is named.
- No home path in the patches, EXPORTS, core/README.md or _textures.py.
- The key header files were not opened.
