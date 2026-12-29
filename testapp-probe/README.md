libazahar-py probe test app: a small 3DS homebrew (`build/testapp-probe.3dsx`, with `build/testapp-probe.elf`) that
measures when input becomes visible inside a frame and what a fault and svc 0x11 look like. After every VBlank
(`gspWaitForVBlank`) it busy-waits on `svcGetSystemTick` and reads HID (buttons, circle pad, touch) and IR_RST
(ZL/ZR, C-stick) at about 0, 8 and 15 ms, and logs each reading with its real delay. Licence: GPLv3 or later.
Build: devkitARM r67.1 (`DEVKITPRO=/c/devkitPro-r67.1` on the PC), like the tone app:
`PATH=/c/devkitPro-r67.1/devkitARM/bin:/c/devkitPro-r67.1/tools/bin:$PATH DEVKITPRO=/c/devkitPro-r67.1 DEVKITARM=/c/devkitPro-r67.1/devkitARM make -C testapp-probe`
(or `make testapp-probe` at the top). Output `../build/testapp-probe.3dsx`. Never run in an emulator by the lane that wrote it.

Settings: `sdmc:/probe/control.txt`, one `key=value` per line, `#` comments, decimal values.
- `ir_period_ms=N` (1..1000): after `irrstInit()` the app calls `IRRST_Initialize(N, 0)`; absent = the library's usual period. The
  result is in the header (`ir_init_rc`). Whether the service takes that second call as a new period is unproven.
- `fault_frame=N`: at frame N, inside `probe_fault_here` (a `noinline` function), a store to the unmapped address 4.
  The ring is complete up to that frame first; `fault_state` is 1 before the store, 2 if it returns. Absent = never.
- `fault_keys=L,R`: the same store in every frame whose first reading has all these keys held (names as in the step
  language; UP to RIGHT are the d-pad). Absent = never.
- `thread_core=N` (0..3): at start, one thread on core N (`svcCreateThread`, priority 0x30); the log gets the line
  `thread_core=N rc=0x........`. Built, never run. Do not set 2 on an Old 3DS: the core of today ends the process.
- `exit_at=N`: leave the loop at frame N. Absent = run until the host stops it.
Frame 1 calls svc 0x11 (`svcGetProcessorID`) once; its value is in the header.

Where the host reads: the global `g_probe_ring` (ELF symbol) and the `ring=0x...` field of the first line of
`sdmc:/probe/log.txt`. Reader: `tests/python/probe_ring.py` (`parse_ring(bytes)`); test `tests/python/test_probe_ring.py`.

Ring layout (little-endian; the same text is the header comment of `source/ring.h`):
- Header 64 bytes: 0 magic `0x42505A4C`, 4 version 1, 8 nslots 512, 12 slot_size 128, 16 head (frames logged; frame n
  is in slot n % 512), 20 ir_period_ms, 24 ir_init_rc, 28 fault_frame, 32 fault_addr, 36 fault_state, 40 svc11_called,
  44 svc11_frame, 48 svc11_value (s32), 52..63 reserved. Total ring size 64 + 512 * 128 = 65600 bytes.
- Slot 128 bytes at 64 + (n % 512) * 128: 0 frame, 4 flags (bit 0: fault frame), 8 t_vblank (u64 system ticks,
  268111856 per second), 16 / 48 / 80 three samples, 112 t_end (u64), 120 reserved.
- Sample 32 bytes: 0 dt_ticks (read time minus t_vblank), 4 target_ms (0, 8, 15), 8 hid_keys, 12 circle_x (s16),
  14 circle_y (s16), 16 touch_x (u16), 18 touch_y (u16), 20 ir_keys, 24 cstick_x (s16), 26 cstick_y (s16), 28 reserved.
