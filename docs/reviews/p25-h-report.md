# laz-2500 phase 25, lane H (test apps): report

Branch p25-h (worktree .claude/worktrees/p25-h), from main. Nothing pushed, no emulator booted, no suite run.

## Commits
- c175de1b testapp: sys=N system line, sys_refuse, sys_allow_at, sleep/wake/exit lines
- ad2ae05a testapp: cube=1, a cube-mapped quad of six plain faces in the 3D scene
- 00cf59fd testapp-tone: voices=2, a second voice and one volume change

## Built apps (runs/p25/H/), devkitARM gcc 16.1.0 on the Mac, clean build, no warnings
- testapp.3dsx      8fe8a4b6e411a164d67a71413f9a3ffe0f33caa28d79a97f963520c61739ed08
- testapp.elf       ffb9abd0f47e7ed0088b20abb4fe5be6ccd2d30e5d5aa177c751953bc9c9b067
- testapp-tone.3dsx 212d4a564b859c840403848494afcf81ce78088e4ecbc2ffe7036afa63a128bf
- testapp-tone.elf  95ad8ad9ca87c53d18f4e5c11a32ba97a4db43b05cc1096ff76cb040e7fd7319

## Test lines, word for word
Host test (cc -std=c11 -Wall -Wextra -Werror control.c record.c host_test.c): `host_test ok`
Fault (charging and adapter swapped in record_fmt_sys): `host_test FAIL: sys line format` (rc=1)
Undone (git checkout of record.c): `host_test ok` (rc=0)
docs_check: rc 0, no FAIL. status_check: `status_check: OK: 148 status files, 742 ledger rows each claimed once, entry file and page current`
Disassembly: `<sys_answer>: e3a00051 mov r0, #81 ; e12fff1e bx lr`, and the caller does `bl sys_answer` (not folded).

## Control keys (sdmc:/testapp/control.txt)
- `sys=N` 1..1000000: one `sys` line at every frame divisible by N; also `sys_start`, `sleep`, `wake`, `exit` lines; ptmuInit only here.
- `sys_refuse=1`: aptSetSleepAllowed(false) at start.
- `sys_allow_at=N` 1..1000000: aptSetSleepAllowed(true) at frame N (fires only if frame N runs; with boot_frames, N > boot_frames).
- `cube=1`: needs `draw=3d` (ignored in 2d).
- Bad values: `control error line=N`, key stays off (as before). With a new key set, the start line's `hooks=` list ends with them, in the order sys,sys_refuse,sys_allow_at,cube (LAZ_HOOKS_MAX 64 -> 96).
sys_refuse and sys_allow_at work without sys, but the sleep/wake lines need sys.

## Log lines (testapp/log.txt)
```
sys_start addr_answer=0x00104d78
sys f=120 shell=1 batt=5 chg=1 adp=1 steps=0 count=0 slider=0 page=17 answer=51
sleep frame=300
wake frame=300
exit frame=512
```
- The example values are illustrative (not seen from a boot); only the layout is tested, and 0x00104d78 is this build's ELF address (symbol `sys_answer`).
- f, shell, batt, chg, adp, steps, count, slider: decimal. page, answer: two hex digits. 255 (page: n/a) = the PTM call failed. slider = thousandths. page = OS_SharedConfig->led_battery (0x1FF81085): adapter bit 0, charging bit 1, level bits 2-4 (full, charging, adapter = 17).
- sys_start comes after the start line and control errors, before `booted`.
- sleep/wake frame=N: N = the last app frame that ran. No frames (and no sys lines) while the app sleeps.
- `exit frame=N` differs from the existing `exit f=N v=V` (the exit_at line).

## One departure from the brief
"The APT hook logs exit": it cannot. libctru calls APTHOOK_ONEXIT from aptExit (apt.c:384), after main has returned: the log and fs are closed. So main.c writes `exit frame=N` itself, after the main loop, when sys is on and aptShouldClose() is true. Same meaning, not from the hook.

## Cube (L5)
Quad x 40..104, y 88..152 (y from the bottom), six 8x8 GPU_RGBA8 faces in linear memory, order +X red, -X green, +Y blue, -Y yellow, +Z magenta, -Z cyan. Memory bytes per texel are A B G R: +X `ff 00 00 ff`, -X `ff 00 ff 00`, +Y `ff ff 00 00`, -Y `ff 00 ff ff`, +Z `ff ff 00 ff`, -Z `ff ff ff 00`. The quad shows +Z. Own shader (vshader_cube.v.pica), own file cube.c; the old shader is untouched.

## Tone app (L4)
`sdmc:/tone/control.txt` with a line `voices=2`: channel 1 plays 880 Hz, amplitude 4000, both sides, queued in the same frame (60) as channel 0. At app frame 150 channel 0's volume goes 1.0 -> 0.5 once, and the log gets `frame=150 voices=2 volume=0.5`. Lane I: the state must be saved before frame 150 so that the change falls inside the muted part of the third replay (for example saved near 120, 60 frames).
The log's `queued`/`done` count channel 0 only.

## Unproven (nothing was booted)
- That the apps boot and behave: PTM values, the sleep/wake lines, the cube in the texture list, the two voices.
- "Default unchanged": by reading only. The default paths add no log line; ch0's fill() is byte for byte the same code. But the binaries changed, and addresses moved: g_record 0x00125e40 (unchanged source) -> 0x00125eb0, so the start line's addr_global differs (the tests read or mask it), and the tone app now tries to open one missing file before its loop. test_audio_live.py and the existing golden tests are the live proof.
- tone `voices=2` has no host test (the parse is one fgets/strcmp in the app); test row L4 is its proof.

## For the main session
- /tmp/libazahar-py-p25-h-report.md may need its docs/storage/in-use.tsv row (I did not write into MAIN's docs).
- Docs text: the two READMEs already carry the keys.
