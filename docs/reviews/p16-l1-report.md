# laz-1650 lane L1 report (branch p16-l1, tip ee02eed, base b95c58c). Runs: runs/p16/l1/

VERDICT: all 8 steps done and committed; Mac gate green except two items that are NOT from this lane (below). Nothing compiled for Linux (no Linux here).

## Commits (8)
442a075 check_darwin_make.sh + workflow step calls it · ff0cc53 sha256 + test + state.c case · 097e635 Makefile Linux branch · 3e7e853 sdcopy · 0403750 worker parent watch · a093f25 small C places · 5fa7778 folders/loader name · ee02eed tests naming Mac tools

## Gate lines
- baseline on main-equivalent (before step 1): `test-host: 308308 checks, 0 failed`
- `make check && make && make test-version && make test-host` rc=0: `test-host: 309553 checks, 0 failed` / `test-savedrain: 0 failed`
- `sh tools/check_darwin_make.sh`: `check_darwin_make: same as v1.5.0` (rc 0); shellcheck clean
- pytest -m "not slow", run 1: `1147 passed, 24 skipped, 198 deselected, 27 warnings in 654.15s`
- pytest run 2 (with junit): `1 failed, 1147 passed, 23 skipped ... in 963.43s`. The failure is test_live_harden.py::test_a_do_longer_than_the_idle_limit_is_not_cut_off (1 s idle limit, machine load average 75 from other lanes); run alone it passes (`1 passed`), and it passed in run 1. A load flake, not this lane's code.
- `make -n HOST_OS=Linux all test-host test-version check` rc=0, prints gcc commands (gate-linux-n.log)
- docs_check.py: rc=0, no FAIL
- skips_check.py fast: **FAILED, rc=1, "1171 tests, 23 skipped, 11 problems"**. Not caused by this lane: 9 are Windows-only tests whose skip message is now "Windows only" but tests/data/allowed-skips/fast.txt expects "^no breakaway:" (test_live_spawn_win.py x6, test_live_exits.py::test_m8..., test_live_teardown.py::test_the_creation_times_hold_for_a_real_chain "creation times are read on Windows only", test_live_spawn_win.py::test_the_real_commit_reading_is_sane / test_the_free_ram_seam_needs_the_testing_switch); 1 is the idle flake above; 1 is test_worker_nice_floor[5-10] "this process is already nicer than 5", an artifact of running under `nice -n 10` (not seen without nice). `make win64`: NOT run (no x86_64-w64-mingw32-gcc).

## Reds
- step 1 (-O2 -> -O3 in macOS half, line 9): RED, exit 1 with the diff (step1-red.log). (A first attempt used a BSD sed form that changed nothing and wrongly stayed green; redone with a line address.) New-host-file case also checked by hand: an untracked host/zz_new.c leaves it green.
- step 3 (one K constant wrong): RED, 305 failed (step3-red.log).
- step 6 (second getppid() left out): RED, test_pidfd_rechecks_getppid_after_opening fails (step6-red.log).
Steps 4, 5, 7, 8 had no red asked for.

## Findings
- check_darwin_make.sh filters new host/*.c, so lane H's host/guestdev.c and host/guestev.c are taken out of the compare automatically. It also strips every `build/test-*` line.
- Linux Makefile: LIB_SRC is `$(wildcard host/*.c)` minus azhost_main.c plus host/plat/sha256.c, so lane H's new host/*.c files are picked up with no line to change. The same is true of the macOS half. The Windows half lists plat files by hand (untouched; WIN_TEST_SRC gained plat/sha256.c as asked).
- Only the three brief anchors that did not match: conftest.py:36/:91 hold no Mac tool (only SUFFIX and a name check); nothing changed there. Step 5 vk.c: no file check of the Vulkan path exists in C (dlopen takes the bare name); the Python mvk_path gives the bare name on Linux and nothing resolves it.
- sha256.c is also built and tested on the Mac (names azh_sha256_*; on macOS state.c still uses CommonCrypto; Linux case is `#if !defined(__APPLE__) && !defined(_WIN32)`). test_sha256 compares every length 0..300 against CommonCrypto on the Mac.
- azh__copy_plain is a new non-static function declared in azh_internal.h (needed by the test).
- Python: new `_paths.cache_dir(name)` shared by _slots.slot_dir and live.live_root; _paths.LINUX_VULKAN.
- wait_for_parent got an optional `sleep` argument (tests); `_watch_mode()` decides kqueue / pidfd / ppid.

## Not proven until the container (Linux only code)
- Makefile `else ifeq ($(HOST_OS),Linux)` branch whole (only `make -n` seen): version-script sed, rpath `$$ORIGIN`, `-lz -lpthread -lm -ldl`, gcc warnings under -Werror on every host file with -std=gnu11 -D_GNU_SOURCE.
- host/state.c lines 29-37 (the CC_ mapping block for Linux).
- host/sdcopy.c: `#include <linux/fs.h>`, `<sys/ioctl.h>`, the `FICLONE` branch, `ST_ATIM/ST_MTIM` as st_atim/st_mtim, glibc fts. (The read/write copy, fchmod, futimens run on the Mac in the test.)
- host/api.c `ru_maxrss * 1024`; host/vk.c `libvulkan.so.1`; host/azhost_main.c `.so` core name.
- tests/host/test_statemeta.c: `line[8192+16]`; gcc's -Wformat-truncation / stringop warnings on that test never seen.
- python: real os.pidfd_open + poll; the `getppid` fallback timing; `nm -D --defined-only` output (the `@VERSION` tail is stripped, untested against real binutils); `readelf -d` NEEDED parsing; objdump `.text` regex; nice 19 test; XDG paths (monkeypatched on the Mac only).
- Linux `make check` is gcc -fsyntax-only, with no static analysis.

## Main loop must wire
- docs/map rows (python3 -I tools/mkmap.py): tools/check_darwin_make.sh, host/plat/sha256.c, host/plat/sha256.h, tests/host/test_sha256.c.
- tests/data/allowed-skips/fast.txt: fix the Windows-only lines to the current messages ("Windows only", "creation times are read on Windows only"); allow `test_lazpy_profile.py::test_worker_nice_floor[5-10]` skip "this process is already nicer than 5" only if runs under nice are normal.
- docs/storage/in-use.tsv row for runs/p16/l1 (contains build logs, fast.xml, gate logs).
- Item file docs/status/lazpy/1-in-progress/1650-linux.md Evidence and hours row were NOT written (lane may not touch them; files not in the brief).
- README, STATUS, USING untouched. Nothing pushed, merged or stashed.
