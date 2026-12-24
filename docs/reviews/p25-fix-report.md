# laz-2500, core review fixes (branch p25-fix)

Verdict: all five findings fixed. Host tests, sleep rule test, patch stacks and a syntax-only compile pass.
No core build, no link, no emulator.

Commits:
- 44c8fa01 core: HOME and the wake-up no longer replace an unread POWER message; drain says stopped (laz-2500)
- 0c41e07e host: the code range of an .elf app comes from its executable segments (laz-2500)

## Changes
- F1 host/controlsev.c: azh__code_range reads an ELF32 little-endian ET_EXEC file's executable PT_LOAD segments
  (lowest p_vaddr to highest p_vaddr+p_filesz) when all program headers are in the bytes read. Otherwise, and for
  another ELF type (the loader moves it), the whole range. The clear is not skipped for equal bytes.
  Three real devkitARM test-app ELFs give 0x00100000..0x0012100c, ..0x00117848, ..0x00119b9c.
- F2 patch 0040, button tick: a HOME press also waits while PowerButtonClick or OrderToClose is unread.
- F3 patch 0040, sleep_rule.h: NextMessage takes a caller-held value; at Complete with the lid open a power message
  is held, SleepAwake goes out, and the message is sent again when SleepAwake is read. sleep.cpp keeps it, bound to
  the applet manager by a weak_ptr, so a load or a reset (both make a new one) drops it.
- F4 host/controls.h: comment (word 33 last buffer id, 34..39 spare).
- F5 patch 0031: lazpy_drain answers -5 when the guest is stopped after a failed drain.
- Patch headers/preambles updated; no new patch; hunks stay in the patch that owned them.

## Test lines
- test-host: 309681 checks, 0 failed
- test-savedrain: 7, test-guestbind: 63, test-netbind: 65, test-netrun: 80, test-controls: 13; 0 failed each
- lazpy sleep rule: all checks passed
- stacks.py (copy, run on src-nokeys.tar.xz): all 36 patches and every left-out stack ok at --fuzz 0, rejected 0
- syntax only (faults 0 and 1): citra_libretro.cpp, sleep.cpp, applet_manager.cpp: rc 0, 0 warnings

## Faults seen red
- ELF branch removed: "FAIL .elf range 100000..4000000"
- program-header bound removed: "FAIL an .elf with its headers outside: 100000..104000"
- hold removed from the rule: "FAIL wake-up read, the power message again: got 0, want 8" and "want 11"
Note: Apple make compares whole seconds; a source swapped within the same second is not rebuilt. Each fault run
above removed build/test-host first.

## Unproven
- Any run of the new core: F2 and F5 have no test (no pure part), only the syntax check. F3's rule is tested, its
  caller (sleep.cpp) is not run.
- A state saved between the replaced power message and the reading of the wake-up does not hold that message; after
  loading it the app does not close (press POWER again). No serialize function was changed for it.
- gcc and mingw compiles of the changed core files; the Windows host test.
- What F1 saves in time was not measured.
