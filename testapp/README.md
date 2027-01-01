libazahar-py test app: a small 3DS homebrew (`build/testapp.3dsx`) that draws exact corner markers, logs one line per frame to `sdmc:/testapp/log.txt`, and obeys `sdmc:/testapp/control.txt`.
Licence: GPLv3 or later (our own code, glyphs and shader; nothing copied from the devkitPro examples).
Build: `PATH=/opt/devkitpro/devkitARM/bin:/opt/devkitpro/tools/bin:$PATH make -C testapp` (output `../build/testapp.3dsx`).
Stencil self-test: `stencil=N` in control.txt (N = 1..4) skips the normal loop. It fills a 128 x 128 depth+stencil (D24S8) target, draws one 100 x 80 quad that writes stencil 0x80, copies the depth buffer back with a GX TextureCopy and logs one `stencil v=<a|b|d> n80=... n00=... nff=... nother=... bbox=x0,y0,x1,y1 dq=... dbad=...` line per readback (a = first use, d = second readback in the same process, b = a dummy draw first). N: 1 = a then d, 2 = b, 3 and 4 = the same with an EQUAL/INCR stencil test (counts `n01`). Good result: `n80=8000 n00=8384 nff=0 nother=0 bbox=10,20,109,99 dq=8000 dbad=0`. Driven by `tests/python/test_stencil_live.py`.
Explorer keys (laz-4100; without them nothing changes):
- `rooms=N` (1..8, with `draw=2d`): N rooms, each with its own background colour on both screens (red, green, blue, olive, purple, teal, light grey, grey); markers and counter as usual. A newly pressed A goes on to the next room, only from 400 frames after entering the room shown; each entry logs `room f=<frame> v=<room>`. In the last room A does nothing.
- `load=N` (1..100000): every frame N thousand rounds of plain arithmetic (xorshift, the result kept so the compiler cannot drop it).
- `flip=K` (1..1000000, with `draw=3d`): the top scene (triangle and counter) changes only every K frames and a counter on the bottom screen every 2K; all draw calls are still made every frame.
- `fast=1`: `osSetSpeedupEnable(true)` at start.

Console limits and times (phase 54; each measures once, at boot, and leaves 32-bit words in memory that the log line `words name=<name> addr=0x... n=<count>` points at; word 0 is 0x600D0054 when complete; the word lists are the enums of `source/limits.c` and `source/times.c`):
- `limits=1`: threads, events, mutexes, semaphores and timers until refused (at most 64), then 300 rounds of make and close, 40 failed semaphores and 40 failed threads, and the count again.
- `core1=1`: the processor limit at the start, a thread on core 1 without it, with 30, and the limit back to 0.
- `svcinfo=1`: `qtm:u`, `ac:u` and `laz:none` through both `srv` calls, and `svcGetSystemInfo(0x10001)` before and after asking for speed.
- `sdtime=1`: the ticks of writing and reading 4 KB, 64 KB and 1 MB, of a 5 KB file and its stat, of a write of 0 bytes and of a refused write.
- `wakes=1`: two timed waits that another thread ends, one that runs out, one that never sleeps; a read of 1 MB from a 10-byte file and one at its end; last, an open on an archive handle that does not exist.
- `gputime=1`: the ticks of a cleared frame with 1,000 to 20,000 triangles, 1,000 draw calls or 1 to 16 full screens, of fills and copies, and of a clear, a draw and a copy sent at once.
- `mix=F` (turns `draw=3d` on): after frame F a draw of 200,000 triangles is sent and, without waiting, a 64 KB file is written. The word `mix` holds 1 while the draw runs, 2 while the write does.

Phase 56 (word lists: the enums of `source/pixels.c`, `cycles.c` and `handover.c`):
- `pixels=1`: at boot, one frame per scene of known covered area, each scene's drawing time in ticks and, for one or two triangles, the pixels drawn; and the ticks of a 4 KB cache clean.
- `bigdraw=1..8`: every frame a heavy drawing instead of the 2D or 3D scene. `1`: one draw of 20,000 triangles, 8 instructions a vertex. `2`: 100 draws of 1,000 through a shader of 100 instructions. `3`: the same draws, 8 instructions. `4`, `5`, `6`: as 1, 2, 3 with a matrix that turns each frame. `7`: the draws of 2 and 3 in turn in one command list, the short shader first. `8`: one draw of 1,000 triangles (4,500 pixels), then one triangle sent vertex by vertex.
- `cycles=1`: at boot, the ticks of seven loops in assembly (chained and apart MUL and VMLA, loads in a chain, a free LightLock, a wait across a loop's edge), then 2,000,000 passes of the chained MUL.
- `cmdwords=1` (phase 58, `source/cmdwords.c`): at boot, a command list of 16 words that jumps after 6 words to a list of 12, so the GPU reads 18 words in 2 lists.
- `handover=1`: at boot, the ticks of GetSystemTick, SleepThread(0), SignalEvent and WaitSynchronization, of 200 round trips with a thread on core 0 and on core 1 (limit 30), and of a sleep of 100 ms.

Phase 67 (`source/cardwork.c`, `source/starve.c`):
- `reads=N:SIZE` (N * SIZE at most 2 MB): at boot, one file of 2 MB is made; then, between the functions `reads_begin` and `reads_end`, one open, N reads of SIZE bytes at scattered places, one read of the same number of bytes and a close. The words of `g_reads`: opens, reads, bytes, the ticks of the N reads, the ticks of the one read.
- `starve=F`: from frame F a thread at the main thread's priority - 1, on the same core, loops for ever in `starve_forever`, so the main thread gets no more time.
- `poll=1`: a thread at the main thread's priority + 1, on the same core, sleeps 0.1 ms over and over.

## control.txt
One `key=value` a line, at most 16 lines of at most 64 bytes. A bad line is skipped and logged as `control error line=N`.

Basic keys:
- `draw=2d|3d` (default 2d).
- `break_at=F`: `svcBreak` at frame F (log `break f=F v=...`); the app goes on if the system lets it.
- `exit_at=F`: the app leaves after frame F (log `exit f=F v=...`).
- `ready_at=F`: one event line at frame F.
- `boot_frames=N` (1..10000): N frames of busy boot before the frame loop, then a `booted` line.
- `home=1`: HOME is not allowed; a press is logged as `home_rejected=1 frame=N`. `home=2`: HOME is allowed; an APT hook logs `suspend frame=N` and `restore frame=N`.
- `bp=1`: at frame 120 the app calls its breakpoint targets (ARM, Thumb, a system-call site, a loop) and logs a `bp` line. `bp=2`: also a thread on core 1 that calls its own target every 10 frames while the main thread spins at frame 130.
- `hang=N`: see the call-log keys below (it needs `home`, `bp`, `watch` or `sys`).

Keys that fail on purpose or add load (they need no other key; without them the app draws and logs what it did):
- `abort=F` (1..1000000): at frame F the log gets `abort frame=F`, then `crash_abort` reads address 0.
- `undef=F` (1..1000000): `undef frame=F`, then `crash_undef` runs an undefined instruction. With both on one frame the read comes first.
- `spin=F` (1..1000000): `spin frame=F`, then the main thread loops for ever in `spin_forever`; no further frame.
- `uploads=N` (1..16): N textures of 512 x 512 RGBA8, every word rewritten and flushed each frame, each drawn 64 x 64 on the top screen. It turns `draw=3d` on. It is slow on purpose: an app frame takes more than one VBlank.
- `jump=F:TITLEID` (16 hex digits): at frame F the log gets `jump frame=F`, the app asks APT to start that SD title (`APT_PrepareToDoApplicationJump` and `APT_DoApplicationJump`, so no HOME Menu is needed) and the system replaces it.
- `origin=F` (F at least 10): writes of known kinds on the frames F-8 to F-1 (second mapping, system call, STREX, file read, STM and three stores, a bad pointer stored and copied), a read through that pointer at F, a fatal error at F+1 (`origin.c`; the words are global symbols `origin_*`).
- `rewrite=1`: every frame a function is written into the heap, made visible to the processor and called.
- `align=F:MODE+MODE+...` (`source/align.c`): from frame F one mode a frame. `ld`, `st`: `ldrexd` or `strexd` at an address 4 past a multiple of 8. `add`, `atomic`: the compiler's 64-bit atomic add or load there. `loop`: from then on 20,000 good 64-bit atomic adds every frame. `plain`: `ldrd` and `strd` there. `cond`: a skipped `ldrexd` there, a branch not taken and a good one. `w`, `h`: word and halfword exclusives. The word list `align` holds the addresses, the status register of `st`'s `strexd`, the result of `add` and the number of modes run.
- `ask=F`: at frame F the app asks once which processor core it is on (system call 0x11) and reads the battery level from `ptm:u`, then logs `ask f=N core=C rc=R level=L`.

## log.txt
The first line is `start addr_global=0x... addr_heap=0x... size=32 mode=2d|3d break_at=N exit_at=N ready_at=N boot_frames=N hooks=a,b,...`: the addresses of the two copies of the frame record, its size, and the keys that are on beyond those four and `draw`.

Each frame writes `f=... v=... s=... t=... k=... tx=... ty=... td=... cx=... cy=...`: the app's frame number, the VBlank count, the system tick, `osGetTime` in milliseconds, the held keys (hex), the touch position, whether the screen is touched, and the circle pad.

Build variants of the same source, `make -C testapp VARIANT=...`, each to its own files:
- `shift` (`build/testapp-shift.3dsx`): after every 50th frame the loop lets one VBlank pass, so the frame counter falls behind the plain app's.
- `changed` (`build/testapp-changed.3dsx`): **the cube quad** (`draw=3d` with `cube=1`) is 20 pixels further right (x 60..124, not 40..104). Nothing else differs.
- `moved` (`build/testapp-moved.3dsx`): with `draw=3d`, the four markers of the top screen are 20 pixels further right (the two at the right edge leave the screen). Nothing else differs. It is the change to see after a state load: a state of a scene with a cube map can stop core lazpy.8 (`cube=1`).
- `irrst=1`: the app calls `irrstInit()` itself and logs `irrst rc=XXXXXXXX` once; when it succeeded, every frame also logs `irrst f=N zl=0 zr=0 cx=0 cy=0`, read from ir:rst (not from hid). For checking what an Old 3DS refuses.

System keys (the lid, battery, steps, 3D slider and sleep checks; without them nothing changes):
- `sys=N` (1..1000000): every N frames one line `sys f=120 shell=1 batt=5 chg=1 adp=1 steps=0 count=0 slider=0 page=17 answer=51`: PTM's lid (1 = open), battery level, charging, adapter, total steps and "counting" (255 = the call failed), the 3D slider in thousandths, the shared page's battery byte (hex), and what `sys_answer()` returned (hex). Once at start: `sys_start addr_answer=0x001xxxxx`, the address of `sys_answer()` (ARM code that returns 0x51; a test may change the constant). The app also logs `sleep frame=N` and `wake frame=N` (from its APT hook; N = the last frame that ran) and `exit frame=N` when the system told it to close.
- `sys_refuse=1`: `aptSetSleepAllowed(false)` at start.
- `sys_allow_at=N`: `aptSetSleepAllowed(true)` at frame N.
- `cube=1` (with `draw=3d`): every frame of the 3D scene also draws a 64 x 64 quad at x 40..104, y 88..152 (from the screen's bottom) with a cube map of six 8 x 8 RGBA8 faces, one colour each, in face order +X red, -X green, +Y blue, -Y yellow, +Z magenta, -Z cyan (in memory each texel is the bytes A B G R: the red face repeats `ff 00 00 ff`). The quad shows the +Z face. The texture list gives the face addresses.
- `view=1` (with `draw=3d`): every frame of the 3D scene also draws 14 textured quads of 32 x 16, one per texture format, and two plain quads at two depths. Each texel covers one pixel (nearest filter, clamped), and the first row of a texture's memory is meant to be the quad's top row. No depth test or depth write for the 14; the app's alpha blend applies to them.
- `busy=N`, `badcall=N`, `hang=N` (the call log, lazpy.7): they act only while one of `home`, `bp`, `watch` or `sys` is on. `busy=N`: from frame N a second thread on the main thread's core sleeps 0.1 ms over and over (a system call each time). `badcall=N`: at frame N one `svcSendSyncRequest` on handle 0 and one on a session of its own whose other side is closed; then one request to `ptm:u` with a command it does not have (7FF) and the system calls 0x04 and 0xFF, which nothing handles; then it starts a thread below the main thread's priority that sleeps 1234567 ns once and spins until the app ends. It logs `badcall f=N none=<result> closed=<result> unknown=<result word of the third request>`. `hang=N`: at frame N the main thread logs `hang frame=N` and waits for an event nobody signals; the app draws no further frame.
  The bytes come from one xorshift32 (13, 17, 5) seeded with 2463534242, started once and running on across the 14 textures in format order, 4 bytes per step, low byte first (`source/texfill.h`). In ETC1 and ETC1A4 colour words in the differential mode whose second colour would leave 0..31, bit 33 is cleared.
  Places on the top screen, in screen coordinates (top left corner, y from the top):

| Format id | Name | x | y |
|---|---|---|---|
| 0 | RGBA8 | 280 | 184 |
| 1 | RGB8 | 316 | 184 |
| 2 | RGB5A1 | 352 | 184 |
| 3 | RGB565 | 280 | 164 |
| 4 | RGBA4 | 316 | 164 |
| 5 | IA8 | 352 | 164 |
| 6 | RG8 | 280 | 144 |
| 7 | I8 | 316 | 144 |
| 8 | A8 | 352 | 144 |
| 9 | IA4 | 280 | 124 |
| 10 | I4 | 316 | 124 |
| 11 | A4 | 352 | 124 |
| 12 | ETC1 | 280 | 104 |
| 13 | ETC1A4 | 316 | 104 |

  The two depth quads are 32 x 32 at screen y 58: x = 280 (vertex z 0.25, orange) and x = 316 (z 0.75, blue). They are drawn with depth test GEQUAL and depth write. **The one at x = 280 is meant to be nearer**: its depth values are larger than those at x = 316, and both differ from the cleared background (0).
