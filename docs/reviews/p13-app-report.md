# p13-app (laz-1300 L0) report
Worktree .claude/worktrees/p13-app, branch p13-app. Commits: 997f230 (hooks), 8480a8a (symbol check test).
Built app: <worktree>/build/testapp.3dsx sha256 e0dab33e74c8f76341a0e7d6f89353c5523be982df7081ee98ab0bc459137512 (ELF build/testapp.elf, same folder). Symbol list: runs/p13/app/symbols.txt.

Hooks: control keys home=1|2, bp=1|2, watch=1 (hooks= list now ends home,bp,watch). New files testapp/source/hooks.{c,h}.
- home=1 aptSetHomeAllowed(false), per frame "home_rejected=1 frame=N". home=2 aptHook: "suspend frame=N" / "restore frame=N".
- bp>=1 at frame 120: bp_target, bp_svc_site (svcSleepThread(1000000)), bp_thumb, bp_loop; logs "bp f=120 target= thumb= loop=".
- bp=2: APT_SetAppCpuTimeLimit(30), threadCreate core 1; bp_core1 every 10 frames; main logs "bp_core1 f=N calls=K value=V".
- watch=1: frame 150 stores watch_word=0xC0FFEE00+f ("watch f=150 word=..."), frame 160 reads back.
DEVIATION: Thumb function has a BL and a conditional BRANCH, not an IT block (ARMv6K has no Thumb-2 IT). Thumb functions are top-level assembly (hard-float ABI cannot compile Thumb-1 C). bp_thumb_leaf is a local symbol (a global one gave "Unaligned relocation" in 3dsxtool).

Symbols (ELF address, nm):
00101960 T bp_core1 | 00101908 T bp_loop | 001019f8 T bp_svc_site | 001018e4 T bp_target | 00101850 T bp_thumb (Thumb: use 0x101851 for BLX/bp)
00101848 t bp_thumb_leaf (Thumb, local) | 00124d74 b bp_counter (static) | 00124da8 B watch_word | 00110d2c T svcSleepThread (libctru stub; the call site is inside bp_svc_site)

RED: bp_target made static inline always_inline (and its header declaration dropped), app rebuilt -> tests/python/test_p13_app_symbols.py FAILED (1 failed, AssertionError at :44). RED. Reverted (git checkout), then 1 passed.

Gate lines (non-emulator, Mac lock NOT taken, per main loop's message):
- make testapp: rc 0, "built ... testapp.3dsx"
- host_test: "host_test ok" (cc ... testapp/tests/host_test.c, new cases for the keys, list and 5 line formats)
- fast suite (LAZ_CORE unset, so emulator tests skipped): "864 passed, 19 skipped, 169 deselected, 27 warnings in 309.85s" (0 failed)
NOT RUN (need emulator): hook lines on the lazpy.3 core, and golden. Concern: the golden log keeps the guest tick s=; new per-frame check in run_hooks may shift s= and fail golden. If it does, stop (do not re-record).
Emulator commands for the main loop (from the worktree, with build-core, dl, vendor symlinked from MAIN, LAZ_CORE=<abs dylib>, devkitARM on PATH, make testapp done):
 LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -p no:cacheprovider tests/python/test_p11_golden.py   # expect 1 passed
 Hook lines: write sdmc:/testapp/control.txt with "home=1\nbp=2\nwatch=1\n" (also a run with home=2), run ~200 frames (e.g. build/azhost run build/testapp.3dsx --sys S --out O --frames 200 --core $LAZ_CORE), expect in log.txt: hooks=home,bp,watch in the start line; "bp f=120 ..."; "bp_core1 f=.. calls=.. value=.." lines; "watch f=150" and "watch f=160 word=c0ffee..."; no home_rejected line and no suspend/restore line on lazpy.3.
Cleanup: dl, build-core, vendor symlinks removed from the worktree. Worktree left in place (needs a row in docs/storage/in-use.tsv by the main loop). Items/status files were not touched.
