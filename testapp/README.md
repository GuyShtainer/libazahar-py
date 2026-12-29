libazahar-py test app: a small 3DS homebrew (`build/testapp.3dsx`) that draws exact corner markers, logs one line per frame to `sdmc:/testapp/log.txt`, and obeys `sdmc:/testapp/control.txt`.
Licence: GPLv3 or later (our own code, glyphs and shader; nothing copied from the devkitPro examples).
Build: `PATH=/opt/devkitpro/devkitARM/bin:/opt/devkitpro/tools/bin:$PATH make -C testapp` (output `../build/testapp.3dsx`).
Stencil self-test: `stencil=N` in control.txt (N = 1..4) skips the normal loop. It fills a 128 x 128 depth+stencil (D24S8) target, draws one 100 x 80 quad that writes stencil 0x80, copies the depth buffer back with a GX TextureCopy and logs one `stencil v=<a|b|d> n80=... n00=... nff=... nother=... bbox=x0,y0,x1,y1 dq=... dbad=...` line per readback (a = first use, d = second readback in the same process, b = a dummy draw first). N: 1 = a then d, 2 = b, 3 and 4 = the same with an EQUAL/INCR stencil test (counts `n01`). Good result: `n80=8000 n00=8384 nff=0 nother=0 bbox=10,20,109,99 dq=8000 dbad=0`. Driven by `tests/python/test_stencil_live.py`.
Explorer keys (laz-4100; without them nothing changes):
- `rooms=N` (1..8, with `draw=2d`): N rooms, each with its own background colour on both screens (red, green, blue, olive, purple, teal, light grey, grey); markers and counter as usual. A newly pressed A goes on to the next room, only from 400 frames after entering the room shown; each entry logs `room f=<frame> v=<room>`. In the last room A does nothing.
- `load=N` (1..100000): every frame N thousand rounds of plain arithmetic (xorshift, the result kept so the compiler cannot drop it).
- `fast=1`: `osSetSpeedupEnable(true)` at start.

Build variants of the same source, `make -C testapp VARIANT=...`, each to its own files:
- `shift` (`build/testapp-shift.3dsx`): after every 50th frame the loop lets one VBlank pass, so the frame counter falls behind the plain app's.
- `changed` (`build/testapp-changed.3dsx`): **the cube quad** (`draw=3d` with `cube=1`) is 20 pixels further right (x 60..124, not 40..104). Nothing else differs.
- `moved` (`build/testapp-moved.3dsx`): with `draw=3d`, the four markers of the top screen are 20 pixels further right (the two at the right edge leave the screen). Nothing else differs. It is the change to see after a state load: a state of a scene with a cube map can stop core lazpy.8 (`cube=1`).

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
