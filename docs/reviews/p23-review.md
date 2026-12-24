# Phase 23 plan: adversarial review

Plan: `docs/plans/phase-23.md` rev 1. `P:n` is a line of it. `EMU` = `python/libazahar/emulator.py` on `p20` (8fb6a357). `AZ` = the pinned core's `src/`. **[C]** read, **[I]** inferred.
Read only: no build, test, emulator or PC. No game file, save or key was opened.

**Verdict: go with changes.** No blocker. The main decision holds. Five changes come first: S1 (the encrypted text), S2 (V2 can pass for the wrong reason), S3 (A2 never reaches the size cap), S4 (`boot/` is emptied) and S5 (growth into .bss does nothing).
A and B can start once their own changes (A: S3, S6; B: S5, S7 to S11) are in the plan. D can start after S17.

## What was checked and holds

- **Reason 1** [C]: the mods path is stored raw in a state (`AZ/core/file_sys/layered_fs.h:141-151`) and a missing one is skipped without a word (`layered_fs.cpp:142-145`). Patch 0025 rebases only the SD and NAND folders.
- **Why the copy does not have the same flaw** (the plan does not say it; add it to P:12-13) [C]: an open RomFS is also stored by file name, but `System::Load` notes the booted file (`AZ/core/core.cpp:360`), and a save swaps that path for `%CITRA_ROM_FILE%` (`AZ/common/file_util.cpp:1038-1065`). A load puts the new workdir's copy in its place.
- **Reason 2** [C]: `host/state.c:397-424` and `:692` compare the sha256 of the booted file.
- **Reason 3** [C]: `patch.cpp:17-58`, `:260-281` are loose; an app without a RomFS ignores the folder (`ncch_container.cpp:612-615`).
- **Reason 4** (the price): the Python writer is more lines than a host call, but it needs no core or host build, and its input is checked. It is the safer route.
- **Appended sections, stale hashes** [C]: the core takes both. The load path checks no hash; section offsets are only compared with the file size (`ncch_container.cpp:239-399`, `:612-640`).
- **Fixed key, P:79 and P:159: the plan's reading is right** [C]. In the load path the only tests are `!no_crypto` (`ncch_container.cpp:239`, `:270`). `fixed_key`, `seed_crypto` and `secondary_key_slot` are used only in `AZ/core/hle/service/am/am.cpp:169-217`, inside `if (!no_crypto)`. So 0x01 with 0x04 is plain in every path, and 0x01 without 0x04 is refused.
- **Offsets** [C]: title metadata (+0x4C, +0x9E, +0x9C4, 0x30, big-endian; signature blocks 0x240, 0x140, 0x80), `.cia` order and 64-byte borders, RomFS hash and table size, 16-byte data alignment, the save path (both ids are 32 zeros, `AZ/core/hle/service/fs/archive.h:22-24`).
- **EMU lines** in P:97 are right on 8fb6a357. No API test freezes `Emulator`'s signature. `Pool` and `Wireless.open` both pass keyword arguments through.

## BLOCKER

None.

## SHOULD

**S1. The Legal text does not come out alone, and W1 cannot see it.** (P:40, P:98, P:125)
A `BootError` raised inside `_boot` passes `self._client.annotate(exc)` (EMU:478). `errors.py` then adds "(evidence: `<workdir>`/host.log; no shot taken)" to its text, and that log holds the core's "must be decrypted" line. P:40 says "Nothing follows it". W1's fake client returns the error unchanged (`test_p13_debug.py`, `annotate`), so W1 is green while the real text is wrong.
Also, matching "encrypt" or "decrypt" in any text misfires on a file or folder whose name holds the word.
*Change P:98:* match the core's two exact sentences (`citra_libretro.cpp:384-386`, `:535-537`); raise the Legal error so that no evidence is added (skip `annotate` for it). *Change W1:* its fake client calls the real `attach_evidence`; pass = `str(exc)` equals the Legal text. Second planted fault: annotate it.

**S2. V2 can pass because workdir 1 still exists.** (P:132, P:134)
If the state kept the absolute path of workdir 1's copy, V2 would read the new `b.txt` from there and pass. Its listed fault is another design, not a fault in our code.
*Change:* close V1's emulator and rename its `boot/` folder before the second boot. Fault: open workdir 2 without `mods=` and with `LAZ_STATE_ANY_APP=1`; the new `b.txt` must be gone. No extra boot in the normal run.

**S3. A2 never reaches the size cap.** (P:76, P:120)
BPS checks the patch's own checksum first (P:75). A patch that claims 2^60 bytes without a correct checksum is refused as "damaged" there; with the cap removed the row stays green.
*Change A2:* the 2^60 claim and one copy action that points outside its source **carry a correct patch checksum**; the expected text names the size or the offset, not just "damaged". The flipped byte is for BPS only: an IPS cannot notice it (P:42 says so itself).

**S4. "An old `boot/` folder is emptied first" can delete a user's files.** (P:36)
The workdir is the user's folder and `boot` is a common name. Nothing locks a workdir. A symlink there would lead the delete outside.
*Change:* name it `libazahar-boot/`; refuse a symlink (as `_clear_sd` in EMU does for the SD folder); delete only the files we write (`<stem>.<ext>` and our temporary name); do nothing at all when no copy is needed. A file that cannot be deleted (Windows, still open) is a `HostError` naming it.

**S5. Code that grows into .bss is erased before it runs.** (P:32, P:63, P:156)
libctru's startup clears `__bss_start__` to `__bss_end__` before `main` [C: `startup` and `ClearMem` in our own `build/testapp.elf`]. So the growth the plan offers does nothing in a normal homebrew app, without a word.
*Change:* `code.ips` and `code.bps` must keep the length of the app's code, like `code.bin`; else `ArgumentError`. Drop `code_limit` and risk 4. This is less code and one rule for all three names.

**S6. Memory limits of the patch readers.** (P:44, P:60, P:76)
"Refused before any memory is taken" covers only sizes above 1 GiB. A 30-byte BPS may claim just under 1 GiB.
*Change P:76:* never allocate the claimed size; the output grows as actions run, and ends with "damaged" when it passes the claim. `prepare` also refuses a source file over 1 GiB before reading it into memory. Add a 900 MiB claim with a correct checksum and no actions to A2 (peak under 1 MB).

**S7. `Ncch.code()` has no size cap.** (P:82)
The uncompressed size is a 32-bit number from the file's own footer.
*Change:* refuse more than the exheader's text + ro + data pages, and never more than 128 MiB (those page counts come from the file too), before allocating, and stop when the output passes it. Put one such footer in B2.

**S8. The header's list of present contents is missing.** (P:80, P:49)
The `.cia` header holds a bit per content (index 0 = 0x80 of the first byte, `AZ/core/file_sys/cia_container.h:42-52`). A content whose bit is clear takes no space, and the core ignores its encrypted flag (`title_metadata.cpp:204-213`).
*Change P:80:* "`write_program` refuses a `.cia` whose content index 0 is not marked present; absent contents have size 0; the encrypted flag is tested on present contents, as the core does." `title_info` must not raise for a clear bit: `test_title.py:make_cia` sets none. B1's third `.cia` marks its second content present.

**S9. `title_info` must keep working on encrypted and damaged files.** (P:84, P:62-63)
Today it reads the header of an encrypted `.cxi` and gives id and product code. `test_title.py:test_ncch_ids` uses a bare 0x200-byte header with byte 0x18F = 0, which is "encrypted". A `Cia` or `Ncch` constructor that checks flags or sizes breaks this 1.x behaviour.
*Change:* say in section 2 that the constructors read headers only and never test the flags; `check_plain` alone raises the Legal error. `title_info` turns "damaged" into empty fields where it did before. An encrypted file gives ids and empty names.

**S10. B2's fault stays green: no row reads back what `write()` wrote.** (P:82-83, P:122)
B2 as written never calls `Ncch.write`, so "keep the compress bit" is not caught without a boot.
*Change B2:* add `write(out, code, romfs)` on the compressed file, open the result with a new `Ncch`: `code()` equals the new code, `romfs()` gives the new block, icon and banner are still in the ExeFS. Say in P:82 that the new ExeFS copies every other section, that `content_size` is updated, and that the output stays under 4 GiB (the core's RomFS offset is 32-bit, `ncch_container.cpp:620-627`).

**S11. The real `.cia` layout is proven only by our own helper.** (P:84, P:122)
Today's bug exists because `test_title.py` built the same wrong layout as the reader. B2 repeats the pattern: `p23_files.py` and `_ncch.py` come from one lane.
*Change V1:* before the boot, assert `title_info` of the real `testapp-files.cia`: name, title id, product code. No extra boot. The app needs an SMDH for that (P:93 does not list one).

**S12. C1 lacks the case its own step names.** (P:87, P:123)
The fault "follow a link without the visited set" turns nothing red: C1's input has no loop.
*Change C1:* add one tree whose sibling link points back, and one file entry past the end; both "damaged". The builder's block must also be found by the core's rule, so the test's lookup takes the hash formula from the text of `layered_fs.cpp:307-315`, not from `_romfs.py`.

**S13. Names that differ only in case, and NFC.** (P:88)
`mods/romfs/B.TXT` beside the app's `b.txt` adds a second file, and the app reads the old one. On a Mac the user cannot see why. NFC on the app's **own** names could rename a file it opens in another form.
*Change:* a name that equals an existing one except for case is an `ArgumentError` naming both. NFC applies to names from the `mods` folder only.

**S14. The order inside `__init__` does not work as written.** (P:97)
`_load_symbols` runs at :415; the folders are made at :445-452. It cannot read `_boot_app` "once the folders exist". An explicit bad `elf=` must still fail before anything is made (1.x).
*Change:* `prepare` runs right after the folders are made. `_load_symbols` stays at :415; only for an `.elf` app with `patch=` are the symbols read again from the copy.

**S15. `emu.title` and the test doubles.** (P:97)
Reading `_boot_app` makes `emu.title.path` and `kind` show the copy (a `.cia` becomes `ncch`), and breaks `test_title.py`'s bare emulator, which sets only `_app` and `_title`.
*Change:* the title stays on `_app`: B's `title_info` reads a `.cia` now. Only `_prepare_files` (:499) and `_boot` (:590) read `_boot_app`; give it a class default of None that falls back to `_app`.

**S16. `check_other_overrides` runs too late and misses a case.** (P:53, P:97)
Placed after the seed copy at :577 it sits inside `if sd_seed is not None and state is None`. With `state=` the seed is copied after the boot.
*Change:* call it in `__init__` before `prepare`, always with `patch=` or `mods=`, on the workdir, the SD folder **and** the `sd_seed` folder. Signature: add `seed: Optional[Path]`. C2 tests it as planned.

**S17. Lane D is not free of other lanes.** (P:106, P:111)
The open branch `p19-1903` changes the root `Makefile` (its `TEST_SRC` lines :70, :188, :282) [C]. Lane D's first check and risk 2 need `Ncch`, which is lane B's.
*Change P:106:* D waits for the merge of `p19-1903`, or leaves its `Makefile` lines to the main session. The two `Ncch` checks move to V1's lane. **A and B can start now:** no open branch touches `title.py` or `test_title.py`. `live.py` is changed by `p20-l5`, so P:108 must name it beside `emulator.py` and `_cli.py`.

**S18. `azhost run` still prints the core's advice.** (P:98-99)
`azhost` is a released program (README:82), and `azhost_main.c:254` prints `azh_error()`, which is the core's text. The binding note says that sentence "must not reach our users"; its next line limits the duty until the next core build to Python.
*Change:* state this gap in P:98, and name `azhost` in the phase 25 row of P:143. A two-line rewording at `host/api.c:443` would close it sooner, but it needs a host build: not in this phase.

## NIT

- **N1.** P:50: "more than 65,535 contents" cannot occur, the count is 16 bits. Write: "the records must fit in the title metadata's own size".
- **N2.** P:40: Python passes the core's compressed files and files with no known magic. For the second the core says "Failed to obtain loader": no encrypted file boots, but the text is not the Legal one. Say so.
- **N3.** P:54: a plain `.cxi` without `patch=`/`mods=` must meet only the flag test, never "damaged", or a file that boots today could be refused.
- **N4.** P:54, P:56: USING should also name `<app>.romfs`, `<app>.exefs` and `<app>.exheader` beside the app (`ncch_container.cpp:288-303`, `:379-399`).
- **N5.** P:48: `mods=` with a `.3ds` has no row. Add it to the same `ArgumentError`.
- **N6.** P:88: `build` writes the 0x1000 bytes before the level-3 block. A `mods` file is copied for exactly its measured size; shorter or longer at the copy is an error.
- **N7.** P:92: make `built` `volatile const`, or the compiler puts its value into the code and `code.ips` changes nothing that `g_files` shows.
- **N8.** P:142: the word list lacks Legal's "install", "game", "cheat", "region free", "mod packs" and "rip". P:141's own new text says "Installing titles". Search added lines only: "decrypt" and "ticket" are in older text and in `_ncch.py`'s comments.
- **N9.** P:140: `USING:1359` is the `WatchRow` line; `title_info` is at :1360.
- **N10.** P:22: name `Wireless.open` beside `Pool`; it passes both arguments through too, one copy per folder.

## Size of the test set

7 rows without a boot and 2 boots are right; no row needs to go.
- **Cut inside B1:** bytes 0x00 and 0x20. They run the same line as 0x01 (bit 0x04 clear). Keep 0x07, 0x04, 0x01.
- **Cut with S5:** any case for code that grows.
- **Missing, all inside existing rows:** S3 (correct checksums), S7 and S10 in B2, S12 in C1, S13's case clash in C2, S11 in V1.
- **Start states:** V2 starts from V1's state, V1 from boot. There is no quicker one: the app is new and boots in about a second.
