# p13 C2b report (item 1112 / laz-1300): core patch 0020 part 2

Lane p13-c2b, branch p13-c2b (cut from d5f1cc6). Commit 532d701: patch 0020 extended and the export lists (one commit; the run folder runs/p13/c2b holds the driver and logs).

## Verdict
Green with two named gaps: exit line 6b is NOT byte-identical (1-byte residue, below), RED (e) SURVIVED (below).
Dev tree (runs/p9/devcore-mac) is left with 0016-0020 applied incl. 0020 part 2 (no 0021 exists in the worktree). Fresh apply of 0000-0020 with --fuzz 0 on runs/p13/c2b/fresh: no failures, every touched file equals the dev tree.

## What was built (in 0020, 1102 lines now)
- memory.cpp/.h: `g_watch_hook` called after the data access on MemoryWatchpoint and RasterizerCachedMemoryWatchpoint pages (Read skips `is_optional`; Write and WriteExclusive), RegisterWatchpoint `default:` advances `current`, both GetPointer overloads return the `watchpoint_pages_map` backing for MemoryWatchpoint pages.
- arm_dynarmic.cpp/.h: free fn `LazpyWatchHaltRunning`, `AfterRun(core, jit->Regs()[15])` after Run and Step, `check_halt_on_memory_access = g_exact_watch` in MakeJit.
- lazpy_debug.h/.cpp: watch list (16, len 1..4096, kind 1 read 2 write 3 rw), exact-range filter, first stop wins, suppress keyed on (addr, kind, core) and cleared when THAT core's Run returns, `lazpy_watch(op, addr, len, kind)` op 1 add, 2 del, 3 clear. Returns: count, -1 full, -3 bad arg/not listed, -4 unmapped page (pre-check).
- core_settings.cpp: boot option `citra_lazpy_exact_watch` (off|on, default off). NOT added to core/options-lazpy.txt: gate_f2 asserts exactly 6 keys there, so it is registered in the core's option table only (the host asks the core for its keys).
- citra_libretro.cpp: `retro_serialize_size` returns 0 while a stop is unread; watch pages are unregistered around SaveStateBuffer and registered again after (also on the exception path).
- libretro.osx.def: `_lazpy_watch` (and comment).
- Export lists (12 lazpy_ names now): tests/gate_f2.py LAZPY_EXTRA, tools/release_check.py EXPORT_EXTRA + its red cases (count 12), tools/build-core-win64.sh (`-eq 12`), .github/workflows/core-win64.yml, core/README.md (0020 row), docs/map/runners.md. C2a's five names (break, stop, step, regs, set_reg) were also missing from every list except the .def; added together. release_check --self-test: 66 of 66.
- Not touched: tests/python/conftest.py (its names are a lazpy.3 feature probe, still right), host/azh_pure.h and libazhost.exports (H owns host/). NOTICES.md patch sha list stops at 0015 (0016-0020 never listed), so no line was added; regenerate at release. 0020 sha256 is 9007626a6b53d90ed15841762ed248a138174d67da1ac001838732a448d7862c.

## Gate lines
- Dev build: ok (cmake --build ... citra_libretro, exit 0).
- Driver (runs/p13/c2b/drv.py, tag final): `DRIVER 24/24 scenarios PASS` (12 C2a breakpoint scenarios + watch_write, watch_read, watch_rw, watch_core1, watch_approx, watch_unmapped, watch_codepage, states). Cost run in that driver: ratio 1.815 on a machine at load average ~200 (reported, not gated).
- wcost (3 interleaved reps x 600 frames, loaded Mac, load ~200): medians 0 watches 2.918 s, 4 cold 2.460 s, 4 hot 2.720 s (cold 0.843, hot 0.932 of none); guest log lines equal (659 in every run). No measurable cost from armed watches; the numbers are noise-bound.
- `python3 tests/gate_f2.py --only symbols`: `PASS symbols.ours the 25 retro_* names plus the 12 lazpy_* names`, `gate_f2: 0 FAIL`.
- `python3 tests/gate_f2.py --only keyblob,symbols`: keyblob FAILS on ANY dev core (anchor correction): `FAIL keyblob build.inputs: pin=... want ...; patch 0016..0020 recorded None`. The dev tree's build.inputs cannot match core/PIN and keyblob stops before symbols. Symbols was therefore run alone with the dev tree paths (script runs/p13/c2b/f2.sh). keyblob is a step B (freeze) check.
- `gate_c.py --core <dev dylib>`: `gate_c: 28 passed, 0 failed`.
- `LAZ_CORE=<dev> p11_e2e.py --phase 12`: `E2E: 10/10 PASS`.
- Fast suite in the worktree: `1 failed, 1004 passed, 19 skipped, 184 deselected`. The one failure, test_client.py::test_segv_is_host_crashed_within_a_second (a within-1-second timing check), passes alone (`1 passed in 7.70 s`); load average was 170-220 (load flake).

## Planted faults (each in its own rebuild, reverted by cp -p + touch, good rebuilt, good driver 24/24 after)
- (a1) :458 advance removed only: SURVIVED, as predicted: the WatchAdd mapped-page pre-check returns -4 first, so RegisterWatchpoint never sees an unmapped page.
- (a2) :458 advance removed AND the pre-check disabled: RED, `watch_unmapped: FAIL TIMEOUT 40 s (hang)` (the child timeout is 40 s, not 5 s; the scenario needs ~4 s to boot).
- (b) no `is_optional` skip: RED, `watch_codepage FAIL added_and_quiet`: a stop at addr=pc=0x1019D4 (a watch on the code page of bp_target stops during translation, pc_exact 1).
- (c) no save strip: RED, `states FAIL lists_residue_le_1: len 302726517 vs 302726581` (stream is 64 bytes longer, decompressed).
- (d) `_lazpy_watch` missing from the .def: RED, `FAIL symbols.ours ... missing ['_lazpy_watch']`, `gate_f2: 1 FAIL`.
- (e) suppress cleared by any core's Run: SURVIVED (watch_core1 reworked to watch a word the core-1 thread writes: the stop is on core 1, no second hit). Reason: after a stop on core 1 the cores are skewed by more than min_delay, so RunLoop's "delayed core" path runs the most-behind core (core 1, the stopped one) first and no other core's Run returns between the stop and the re-run. The per-core condition is defence in depth that this app cannot exercise; only a stop within 100 ticks of a slice end (synced path, order 0 then 1) could. Honest result: unproven by test.

## Exit line 6b (save identity): NOT reached, narrowed (NIGHT DECISION path)
Compared on the decompressed boost archive (the host header and Azahar CST header, whose save time differs by seconds between any two saves, are skipped; zstd -d of bytes 360..):
- control (save, save): identical, 302726487 bytes.
- 4 breakpoints only: identical to none.
- after the FIRST Register/UnregisterWatchpoint cycle (add+del of any one watch, even on an untouched page) or with watches set (stripped during the save): exactly ONE byte differs, at stream offset 14822554: 0x00 becomes 0x02 (one page cycle) or 0x05 (four watches over 3 pages); unchanged by a later clear. The state still loads and the guest RAM read back after load equals the RAM at save time.
- Not found: file:line. Everything points away from my code: guest-visible RAM (0x100000-, 0x08000000-, 0x14800000-, 0x1ff00000-, 0x10000000-) shows no change, the byte sits in a run of zeros next to guest-looking pointers (0x137b84...), it does not depend on which page was cycled, and PageTable refs/attributes/watchpoint map are restored by stock Unregister code. Suspect (inference, unproven): something in the process/kernel object graph that boost serialises after a Register+Unregister pair (an object id or tracked count). A fix needs a boost-archive walker or a debugger on the dev core.
- The gate (driver `states`): control equal; with 4 bps + 4 watches: same length and at most 1 differing byte; after clear: same residue as with lists; load on a session with none set: ret 0, guest RAM equal, lists empty; save refused while a stop is unread (rc != 0, no data); after the stop is read a save works.
- Names for H: while a stop is unread (core flag `g.stopped`), `azh_state_mem_save` fails (retro_serialize_size 0, host returns AZH_E_SAVESTATE, rc != 0). Once `lazpy_stop` has read the record, saving works. A load clears both lists (OnReload).

## For H / later steps
- The stop record has no `kind` (read/write) field exported; the core keeps it internally (out[9] layout unchanged: reason addr value size pc pc_exact core tid frame_done). Reason 9 = watchpoint.
- `citra_lazpy_exact_watch=on` must be a boot option (the core only reads it at boot); with it off, a watch stop lands after the access (pc_exact 0) and the access is not re-run. With it on the JIT halts after the access with PC at the accessing instruction and the resume re-executes it once (suppressed). The Python/host layer should expose the option and pass it per boot.
- A host `azh_run` of N frames still counts all N frames when the core stops early (frames_run == N); detect a stop with lazpy_stop (reading clears it).
- Host key list: no new key in options-lazpy.txt (stays 6).
- Unproven: GetPointer on a watch page from HLE (no exported probe; only guarded by the app's log lines staying equal under a hot watch), the PC build (step B), cost on PC, pc_exact for HLE-originated accesses, OnReload does not unregister pages after a failed load.

## Files
Worktree (commit 532d701): core/patches/0020-lazpy-debug.patch, tests/gate_f2.py, tools/release_check.py, tools/build-core-win64.sh, .github/workflows/core-win64.yml, core/README.md, docs/map/runners.md.
Run folder (MAIN, not committed): runs/p13/c2b/{drv.py,genpatch.sh,plant.py,runreds.sh,redd.sh,gate.sh,f2.sh,*.log,*.txt,fresh/,dump/,good/,base/}. dump/ (decompressed states) was deleted; the folder is now small except fresh/ (an unpacked tree) and logs; storage rows for runs/p13/c2b are the main loop's.
Mac lock released. No docs/status, docs/storage or handoff edits.
