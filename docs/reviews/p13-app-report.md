
## Follow-up: PC hook-line failures (after 8b34196)
Reproduced on the Mac (first run, existing objects): watch=1 alone gave hooks= empty and no watch lines, same as the PC.
The control parser and dispatch are correct (host_test passes with the "# written by" comment line; control.c has home, bp, watch).
Cause: a STALE build. After `rm -rf testapp/build build/testapp.elf build/testapp.3dsx` and `make testapp` (clean), the new
tests/python/test_p13_app_live.py gives 5 passed on the Mac (lazpy.3 core, LAZ_REQUIRE_EMULATOR=1, run 7.3 s): no keys (hooks= empty,
no hook lines); watch only (hooks=watch, watch f=150 / f=160 word=c0ffee96, no bp lines); bp=1 only (one "bp f=120 target=" line, no
bp_core1/watch); home=1|2 + bp=2 + watch=1 (hooks=home,bp,watch; bp line; bp_core1 lines; watch lines; no home_rejected/suspend/restore).
The earlier stale objects came from my own `git stash` build during the first gate (testapp/build objects built from old sources).
ACTION for the PC: rebuild the test app from clean (delete testapp/build and build/testapp.*, or ship no testapp/build folder) before `make testapp`.
No source change was needed. Golden (8b34196) untouched. Mac lock released; links dl, build-core, vendor removed from the worktree.
