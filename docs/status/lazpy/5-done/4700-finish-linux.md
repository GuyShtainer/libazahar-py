---
id: laz-4700
title: lazpy
order: 4700
kind: phase
page: Linux finished: every test runs on GitHub's Linux machine, and there are files to download
hours: phase-47
---
# Finish Linux

## What it is
The test apps are built in GitHub's job, so no test is skipped for a missing one; then released files for Linux. For 1.14.0 if green in time, else 1.15.0. Not proven on a real graphics card, and the release says so.

## Exit gate
Gates G5 and G6 of the plan.

## Evidence
- 2026-12-29 07:18 step A starts (lane 47-a).
- 2026-12-29 07:57 first real run with our test apps (GitHub run 52456262938): 275 emulator tests passed (105 before), 1 failed, 26 skipped. The failure: the default run's log has guest ticks 6 (first frame) and 1 (all later frames) below the reference, pictures equal; GitHub's test app is 264 bytes smaller than ours (same compiler). Four skips were not on the list: three need the old lazpy.4 core (listed now), one needed arm-none-eabi-objdump (the job installs it now).
- 2026-12-29 08:08 the one failure explained and fixed (lane tip 4e0c683a): GitHub's build of the test app gives the same ticks on the Mac as on Linux, pictures equal, so the app's build shifts them, not Linux. The test now allows a small constant shift for another build; live on the Mac 5 passed with our app and 5 with GitHub's. New GitHub run started.
- 2026-12-29 08:22 GitHub run 52461767353 on 4e0c683a is red: one fast test failed there and on Windows (run 52461725778), so the emulator job was skipped, not green (corrected 08:38; this line and the subject of commit 839261ce first said green): it checks the exact keys of `p11-golden.json`, which had got `app_sha256`; fixed in c2d509f5. Lane 47-a merged (820a0b38). The run on main decides G5. Lane 47-c starts: steps C and D, the released files.
- 2026-12-29 08:37 lane 47-c handed back (2f40adbc, report runs/p41/47-c-report.md): the workflows core-linux and linux-released, the Linux part of host-bin, fetch, pins, release_check and mkrelease know optional Linux files. Its checks pass; the new workflows have never run. Main pushed with the fix, test-linux started on it: that run decides G5.
- 2026-12-29 08:41 47-c merged. On the joined tree: 226 passed and 3 failed (an older test still expected "no Linux file is released"; it now checks the refusal on another CPU, 20 passed), release_check self-test 100 of 100, fetch_fallback 20 of 20. core-linux and host-bin started on main; then linux-released with their run ids, which is gate G6.
- 2026-12-29 09:04 first runs: host-bin 52466459983 green, all six jobs (Linux, Windows, macOS). core-linux 52466456087: the core built, the key search and the check of what it needs passed; then mknotices stopped on `/lib/x86_64-linux-gnu/libc.so.6`, a system folder it did not know. Fixed: it knows /lib, names every unknown path at once, refuses a foreign static library, and the job keeps its lists when it fails.
- 2026-12-29 09:16 GATE G5 MET: test-linux 52465956156 on 1fda07ea, all three jobs green (each read): host 0 problems, core-live 282 passed, 25 skipped, every skip on the list. Camera, NFC and local wireless ran there too; several copies at once (test_pool_live) did not.
- 2026-12-29 09:16 found: the live tests of the hunter, the picture map and the call log had no `slow` mark, so the Linux and Windows emulator jobs never ran them. Marked now; a new test-linux run follows. Only when it is green: change the "Linux not yet" lines (README.md 21-43, docs/USING.md 30, 35, 42, 452, 930, 1075, 1175, 1305, 2051) and README's sentence that camera, NFC and wireless are not tested on Linux.
- 2026-12-29 09:16 test-windows on 2953142f red: test_mknotices put a Windows path in a Linux file list; the test is fixed, the tool was right.
- 2026-12-29 09:22 core-linux second run 52469694639: stopped on two glibc stub archives (libdl.a, librt.a). The rule knows glibc's stubs now, and the whole notices step ran here on the job's own lists (runs/p41/nin, tree of runs/p30/devcore-mac): rc 0; beside the Windows notices it adds gamemode, glad, xbyak, zycore, zydis and leaves out oaknut, as an x86-64 Linux build should. Third run started (runs/p41/g6.ids).
- 2026-12-29 09:38 **gate G6 is met**, every job's own conclusion read: core-linux 52472285623 (72441c86: build, load test, leak check, attest), host-bin 52466459983 (2953142f, all six), linux-released 52474251730: the wheel fetched the files and ran the test app on Ubuntu 24.04, Debian 13 and Fedora 45, both screens equal to Ubuntu's with 0 pixels apart. The Linux files go into 1.14.0. Left: the wording (`runs/p41/linux-texts.py`, only after test-linux 52471374520 is green), staging in the release round (order in runs/p41/47-c-report.md).
- 2026-12-29 09:57 test-linux 52471374520 on 4291a889: all three jobs green; core-live 292 passed, 25 skipped, all on the list, now with the hunter, map and call log tests. The "Linux not yet" lines are changed. test-windows 52474361835 on 65f90431: green on Python 3.10 and 3.14.
- 2026-12-29 11:59 public in v1.14.0 (tag on 30c81f78). GitHub on 10c1dc2d: 1956 fast tests and 296 emulator tests passed, 0 failed (52486315272). A real graphics card is not tried.

## Pointers
- Plan: `docs/plans/phase-47.md`
- Review: `docs/reviews/p41-47-review.md`

## Lessons and notes
- A step that fails only on GitHub: let the job keep its inputs as an artifact, then finish the fix here on those files instead of one push per error.
- A test file that needs the emulator gets `pytestmark = pytest.mark.slow`, else GitHub's emulator jobs never run it and nothing says so.
- A job is green only when its own conclusion says success: read `gh run view <id> --json jobs`; a skipped job looks quiet, not red.
- A changed data file: run every test that reads it (`grep` its name in tests/), not only the one test edited.
- `make -C testapp` needs DEVKITPRO and DEVKITARM set, not only the PATH.
