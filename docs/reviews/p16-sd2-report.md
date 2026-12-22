# libazahar-py lane sd2 (laz-530) report
Verdict: PASS. Branch p16-sd tip 4e20613 (merge of b95c58c = 94f7d52). The lazpy.4 state was accepted by the new core (S3 green); no stop needed.
Commits: 4218102 old warning out; 67e7d25 app L/R + -Werror; bf045e9 patch 0025; d7ee297 fast test; 35fba8e USING; 08511e5 live tests; 4e20613 wiring (conftest fixtures, Makefile).
Kinds on lazpy.4 plain boot: 16 (create ext) 0, 17 (ext open) 0, 18 (NAND open) 0; L wrote ext_1.txt under extdata/00000000/4C5A0530/user, R wrote nand/rw/nd_2.txt. Both buttons kept.
Patch: 10 plain ar& replaced; patch -p1 --fuzz 0 on clean copies == DEV src (cmp, no diff); no "/Users/" in the patch.
Gate: gate_f2 --only keyblob,symbols: "PASS keyblob all f1 checks hold", "PASS symbols.ours the 25 retro_* names plus the 12 lazpy_* names", "PASS symbols.stock exactly the 25 retro_* names", "gate_f2: 0 FAIL, gate_c.failed 0", exit 0.
nm -gU DEV dylib | grep -c lazpy_ = 12.
Live: "4 passed, 9 warnings in 108.47s" (S1-S4, 0 skipped, LAZ_REQUIRE_EMULATOR=1).
Fast: "1139 passed, 24 skipped, 202 deselected" (-m "not slow"), exit 0. docs_check: no FAIL. make check && make && make test-version: "test-version ok".
Fast rebase test: 2 passed (incl. red first-marker = RED, nested cases fail).
Reds: (a) plain ar& in savedata_archive.h: RED. S1 and S3 fail on ext_4.txt (L) only, B/X right; S4 fails (saver path in nand/sdmc strings); S2 passed (3 failed 1 passed). (b) plain ar& in archive_sdmc.h (patched line 52): RED. S2 fails, and S1, S3, S4 too (all 4 failed): that line is the SD archive for B/X, so more than S2 breaks.
Build times: full build 12:39:50-13:10:04 (30m14s); small builds 13:17:37-13:18:16 (a), 13:19:34-13:20:26 (b), 13:21:52-13:22:45 (final). DEV left built with 0025, src == patch (cmp clean), nothing planted.
Note: the brief's line numbers 50/82 are +2 in the patched files (header + include); I used 52 for red b.
Mac lock released (status free). Own processes only stopped (first reds.sh attempt was killed by me and rerun).
Not done (main loop): status item 530 move/Evidence, hours row, storage rows; no run of status_check.
Wire: core/README.md row for 0025 (a state file holds the full workdir path); sdopen_app old4_core in LAZ_OPTIONAL_INPUTS (test-windows-live.yml:80, macos-live.yml:52); tests/data/allowed-skips/winlive.txt: test_p16_state_paths_live.py::*; fast.txt: test_p16_rebase_path.py::* => ^no C\+\+ compiler; docs/storage/in-use.tsv row for runs/p16/sd2 (core copy, red/, clean/, logs; helper scripts there); docs/map rows for testapp-sdopen. Tests: LAZ_CORE_OLD4 must be set in a worktree. Fresh-test copy of core: runs/p16/sd2/azahar_lazpy_libretro.dylib.
Logs: runs/p16/sd2/{build,gate,live,red-a,red-b,fast,docs,make}.log
