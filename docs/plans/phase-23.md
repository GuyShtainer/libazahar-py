# Phase 23 plan: patches, replaced files, unencrypted homebrew `.cia`, where the save data lies

| Rev | Date | By | What |
|---|---|---|---|
| 1 | 2026-12-24 | planner (opus) | first plan, before its review |

Item laz-2300. Source: `docs/plans/roadmap-2.md` (phase 23 entry, section 2), `docs/research/legal-phase-23-26.md` (**binding**; "Legal" below), `docs/research/cxi-boot.md`. **[C]** = checked by reading or measuring, **[I]** = inferred.
**Exit gate:** the section 5 rows pass on the machines they name; the Legal words check (step 6.3) is clean; every help text names only file types that boot.
`EMU` = `python/libazahar/emulator.py`, line numbers on branch `p20` at 7362f744 (they move again when its other lanes merge). `AZ` = `dl/azahar-src/unpacked/azahar-unified-source-2126.2/src/core`.

**The main decision, different from the roadmap: Python writes the replaced files into a new copy of the `.cxi`; the core's `load/mods` folder is not used. So there is no host change and no ABI 12.** Reasons:
- A state stores the **absolute path** of the core's mods folder (`AZ/file_sys/layered_fs.h:142-151`). Loaded in another workdir, the path is missing and the core returns without a word (`layered_fs.cpp:143`): the replaced files are gone. Our path fix (patch 0025) knows only the SD and NAND folders [C]. A cure needs a core build.
- With a copy, the booted file **is** the app plus patch plus replaced files. The host already compares its sha256 for file states (`host/state.c:397-424`) and in-memory states (`:692`) [C]. Both directions of "made with, loaded without" are refused by today's code, and old states load as before.
- The core's patch readers check bounds loosely (`AZ/file_sys/patch.cpp:17`, `:260` [C]), and an app without a RomFS would ignore a `romfs/` folder without a word (`ncch_container.cpp:613-616` [C]).
- The price: our own RomFS writer, about 150 lines. If the review prefers the core's folder, lane C is replaced by a host call and ABI 12, and states with replaced files stay bound to one workdir until phase 25.

## 1. Public calls
```python
Emulator(app, workdir, *, ..., patch: Union[str, Path, None] = None, mods: Union[str, Path, None] = None)
Emulator.save_dir -> Optional[Path]      # property
```
`Pool` passes both through (`pool.py:58` [C]). New command line flags and live verbs wait for phase 26 (roadmap section 2, rule 6). With both None, a `.3dsx`, `.elf` or `.cxi` boots the user's own file, as today.

**`app`** may now also be an unencrypted homebrew `.cia`: its first program (content index 0) is written to the workdir and booted. `emu.app` stays the file the user named. A `.cia` and a `.cxi` holding the same program share states, because the booted bytes are equal [C: the packs in `runs/p19/cxi/`].
**`patch=`**: "Applies the patch to a copy. Use it on an app you built or are allowed to change." One IPS or BPS file, known by its first bytes, not its name. It is applied to the file the user named, of any kind.
**`mods=`**: a folder of replaced files, for an app you built or may change; `.cxi` or `.cia` only. Accepted, each also under `exefs/` except `romfs/`:

| Name | Effect |
|---|---|
| `romfs/<path>` | replaces or adds that file; an app without a RomFS gets one |
| `code.bin` | replaces the program code, uncompressed; must have the length of the app's own code |
| `code.ips`, `code.bps` | patches the uncompressed code (offset = address minus 0x100000); it may grow into .bss, not past it |

**`save_dir`**: where your app's save data lies: `<emu.sd>/Nintendo 3DS/<32 zeros>/<32 zeros>/title/<id high>/<id low>/data/00000001` for the running app's own title id (`AZ/file_sys/archive_source_sd_savedata.cpp` [C]). A path only: it may not exist before the app makes its save. None for a `.3dsx` or `.elf`: they have no title id, and their files are on `emu.sd`.

**Order at boot:** check the encryption flags → patch the named file → check the flags again → unpack the `.cia` → write the replaced files → boot. The copy is `<workdir>/boot/<stem>.<ext>`, written under a temporary name and moved with `os.replace`. An old `boot/` folder in the workdir is emptied first. The user's file is only ever opened for reading.

| Odd case | Result |
|---|---|
| encrypted flag in the title metadata or the program, in a `.cxi`, `.cia` or `.3ds`; before or after the patch; the core itself says "encrypted" | `BootError`, exactly: "`<file>` is encrypted. libazahar runs unencrypted homebrew only." Nothing follows it |
| BPS whose source size or checksum differs | `ArgumentError`: "This patch was made for a different file (the checksum does not match)." |
| IPS made for another file | cannot be noticed, the format has no checksum; USING says so and recommends BPS |
| truncated or damaged patch, no known format | `ArgumentError`: "patch `<file>` is damaged (`<what>` at byte N)" / "is neither an IPS nor a BPS file" |
| huge output or lying length | refused before any memory is taken: output at most 1 GiB, patch file at most 1 GiB; every length is compared with the bytes that are there |
| `patch=` and `mods=` together | the patch first, then the replaced files; `code.ips` sees the patched code |
| two of `code.bin`, `code.ips`, `code.bps`, or the same name in both places | `ArgumentError` naming both |
| unknown name in the folder (`romfs_ext/`, `exheader.bin`, `icon`, ...), a symlink, an empty folder | `ArgumentError` listing the accepted names. Hidden files such as `.DS_Store` are skipped |
| `mods=` with a `.3dsx` or `.elf` | `ArgumentError`: "mods= needs a .cxi or .cia; use patch= for a .3dsx" |
| `.cia` with several programs | the first one boots, the others are not read; but one encrypted content refuses the whole file, as the core does |
| `.cia` or `.cxi` with sizes past the end of the file, more than 65,535 contents, an offset inside the header | `ArgumentError` "`<file>` is damaged: ..."; a wrong content sha256 too |
| state made with patch or replaced files, loaded without, or the other way round | today's `StateError` "another app"; `LAZ_STATE_ANY_APP=1` skips it, as today |
| states from older versions, without patch or mods | load as before: the booted file did not change |
| `load/mods/<id>/` or `luma/titles/<id>/` exists in the workdir or `sd_seed`, **with** `patch=` or `mods=` | `ArgumentError` naming the folder: the core would add files that the state check cannot see |
| the same **without** them, or `<app>.exefsdir` beside the app | as today (1.x promise); USING says that the state check does not see them |

The last two rows answer the consult's find: the core reads `luma/titles/<id>/code.ips` and `<file>.exefsdir/` (`ncch_container.cpp:519-541`, `:578-582` [C]). A copy in `<workdir>/boot/` has nothing beside it.

## 2. New modules (interfaces the lanes share)
```python
# _patch.py (A):    class PatchError(ArgumentError);  apply_patch(source: bytes, patch: bytes, name: str) -> bytes
# _ncch.py (B):     check_plain(path: Path) -> None            # .cxi/.3ds/.cia by content; BootError with the Legal text; other kinds pass
#                   class Cia: __init__(path); title_id: int; contents: Tuple[Content, ...]; meta_offset: int; write_program(out: Path) -> None
#                   class Ncch: __init__(path); title_id; product_code; code() -> bytes (uncompressed); code_limit: int (with .bss);
#                               romfs() -> Optional[Tuple[int, int]] (level 3 offset, size); write(out, code: Optional[bytes], romfs: Optional[Path]) -> None
# _romfs.py (C):    read_tree(f, offset, size) -> Dict[str, Tuple[int, int]];  build(out, base, files: Mapping[str, Path]) -> None
# _appfile.py (C):  prepare(app: Path, boot_dir: Path, patch: Optional[Path], mods: Optional[Path]) -> Path   # the file to boot
#                   check_other_overrides(title_id: int, workdir: Path, sd: Path) -> None
```
Each file's head says: "written from public format descriptions", the description's name and the date (BPS: byuu's public domain specification; IPS: facts, own words; NCCH, CIA, RomFS: the 3dbrew wiki by name, no link, and Azahar's GPLv2+ source where a detail comes from it, with its notice if lines are ported). Never "clean room".
**No code from ctrtool, pyctr, ninfs, custom-install or GodMode9; they are not opened.** Standard library only.

## 3. Steps
**A. Patch readers** (`_patch.py`)
1. IPS: "PATCH", 3-byte offset, 2-byte size, run-length record when the size is 0. "EOF" ends the file only when 0 or 3 bytes follow it (an offset may read as "EOF"); 3 bytes shorten the output. Growth is filled with zeros. *Test A1. Fault: treat every "EOF" as the end.*
2. BPS: magic, numbers of at most 10 bytes, source and target size, metadata skipped, four actions, three CRC32 values. Check in this order: the patch's own checksum ("damaged"), source size and checksum (the Legal text), then apply, then the target checksum. Overlapping target copies in growing chunks, not byte by byte. *Test A1. Fault: a target copy without overlap.*
3. Limits, before memory is taken. *Test A2. Fault: drop the cap; the test's patch claims 2^60 bytes.*

**B. Reader for `.cxi` and `.cia`** (`_ncch.py`, `title.py`)
1. Flags. NCCH byte 0x18F: **bit 0x04 set = plain; clear = refused**, whatever else is set. A plain file from makerom 0.19.0 has 0x07, so bit 0x01 (fixed key) is also set beside 0x04 [C: `runs/p19/cxi/testapp.cxi`]; the core reads it the same way (`ncch_container.cpp:239`, `:270` [C]). A fixed-key file has 0x01 without 0x04 and is refused, as Legal asks. `.3ds`: partition 0. *Test B1. Fault: test for "non-zero".*
2. `.cia`: header 0x2020, then certificates, ticket, title metadata, content, meta, each aligned to 64. **The ticket is stepped over by its length, never kept, printed or read.** Title metadata: signature block 0x240, 0x140 or 0x80 bytes for types 0x10003 to 0x10005; from its end title id +0x4C, content count +0x9E, records of 0x30 bytes from +0x9C4 (id, index, type, size, sha256; big-endian). Type bit 0 = encrypted. All [C] on the pack.
   `write_program` copies content 0 in 1 MiB pieces and compares its sha256. Say nowhere that signatures are checked. *Test B1, B2. Fault: read the content offset without alignment.*
3. `Ncch.code()`: ExeFS `.code`, uncompressed when bit 0 of the exheader's codeset flag is set (backward LZSS, model `AZ/file_sys/ncch_container.cpp:58-125`, every index checked). `write()`: copy the file, append the new ExeFS and RomFS at 0x200 borders, set offsets and sizes in the header, clear the compress bit when code is written, clear bit 0x02 when a RomFS is added.
   Appending keeps the old bytes, so the copy is larger; the hash fields are left stale, because the core does not check them [C]. **A console would not take such a copy**: USING says it is for this tool only. *Test B2. Fault: keep the compress bit.*
4. `title.py:120-131`: **a bug today**: it looks for the names of a `.cia` right after the title metadata; they lie after the content [C: `cia_container.cpp` `GetMetadataOffset`]. Use `Cia.meta_offset`, else the program's own ExeFS icon; give `title_id` and `product_code` for a `.cia`; read by seeking, not the first 64 MiB. `tests/python/test_title.py:45` and `:86` build the wrong layout: correct them with it. *Test: `test_title.py`. Fault: the old offset.*

**C. RomFS and the boot file** (`_romfs.py`, `_appfile.py`; written against section 2, B's code only for its last test)
1. `read_tree`: the level-3 block at the region + 0x1000: header 0x28, directory entries 0x18 + name, file entries 0x20 + name, UTF-16. Every offset checked; a loop in the sibling links ends with "damaged". *Test C1. Fault: follow a link without the visited set.*
2. `build`: old files plus `mods/romfs`, names normalised to NFC (macOS gives NFD), sorted; both hash tables (`parent ^ 123456789`, then per character rotate right 5 and xor, sizes as `AZ/file_sys/layered_fs.cpp:428`); file data aligned to 16, copied in pieces. A file in place of a folder is an `ArgumentError`. *Test C1. Fault: hash the name's bytes, not its 16-bit units.*
3. `prepare`: the order of section 1, the folder's names, the temporary file, removal when anything fails. `check_other_overrides`. *Test C2. Fault: write into the user's file; skip the second flag check.*

**D. Test app `testapp-files/`** (model: `testapp-sdopen/`, 191 lines)
1. `main.c`: a global `g_files` with a magic, a frame counter, `built` (a constant in `.rodata` that a patch can change), the first 16 bytes of `romfs:/a.txt` and `romfs:/b.txt`, a count of reads, `save_result`. At the start it mounts its RomFS, reads both files, formats its save data and writes `save.txt`; on every A press it reads `b.txt` again. It draws nothing but a clear colour. **The app opens its RomFS once and keeps it open**: the state must hold an open RomFS.
2. `romfs/a.txt` "file a original", `romfs/b.txt` "file b original"; `app.rsf` with `EnableCrypt: false`, `EnableCompress: true`, `SaveDataSize: 128K`, a made-up homebrew title id (0xFF3FE range) and the RomFS folder; Makefile targets `build/testapp-files.elf`, `.cxi`, `.cia`. Neither built pack is committed. makerom: `LAZ_MAKEROM`, else `../../tools/bin/makerom`; on the PC the packs are copied from the Mac, so nothing new is installed there.
3. Root `Makefile` (:60-67, :179-186, :361-368, .PHONY :115, :232, :373) and `tools/clone_check.sh:25`, `:96`. *Test: V1. The first check after the build: `Ncch("testapp-files.cxi").romfs()` is not None.*

**W. Wiring** (main session, at the merge, after phase 20)
1. EMU `__init__` :411-416: keyword arguments, then `self._boot_app = _appfile.prepare(...)` once the folders exist; `_prepare_files` :499, `_load_symbols` :538 and the title :622 read `_boot_app`; `_boot` :590 passes `str(self._boot_app)`; `app` :630 stays. `check_other_overrides` after the seed is copied (:577), only with `patch=` or `mods=`. `save_dir` beside `sd`. *Test W1. Fault: pass `self.app`.*
2. EMU `_boot` at the "start" request: a `BootError` whose text holds "encrypt" or "decrypt" (any case) is raised again as the Legal text, `from None`, so the core's own advice (`citra_libretro.cpp:384-386`, `:535-537`) never shows. This also covers the core's compressed file kinds, which Python cannot look into. The core's line stays in `host.log`; the reworded core text is a row for phase 25. *Test W1. Fault: remove the catch.*
3. Help: `_cli.py:712` and `live.py:1284` "(a .cia cannot be run)" becomes "the .3dsx, .elf, unencrypted .cxi or unencrypted homebrew .cia file to run". The C program `azhost run` still refuses a `.cia` and says so. *Fault: none; `docs_check.py` and step 6.3.*

## 4. Lanes
| Lane | May touch (nothing else) | Waits for |
|---|---|---|
| A patch readers | `_patch.py`, `test_p23_patch.py` | nothing |
| B `.cxi` and `.cia` | `_ncch.py`, `title.py`, `test_title.py`, `test_p23_ncch.py`, `tests/python/p23_files.py` (makes the synthetic files) | nothing |
| D test app | `testapp-files/`, `Makefile`, `tools/clone_check.sh` | nothing; the build itself stays out of phase 19's timing window |
| C RomFS, boot file | `_romfs.py`, `_appfile.py`, `test_p23_appfile.py` | A and B merged for C2; C1 needs neither |
| W wiring | main session: `emulator.py`, `_cli.py`, `live.py`, docs | phase 20 merged (it owns `emulator.py`, `_cli.py`), A, B, C |
| L live rows | `test_p23_live.py` | W, D; the Mac outside the timing window |

**A, B and D can start now, side by side,** each in its own worktree and under 100 calls: new files, and `title.py`, which phase 20's section 4 gives to nobody [C]. C follows B at once. They do not touch `errors.py`, `results.py`, `conftest.py` or `__init__.py`.
Shared with phase 22: only the files of its wiring (`emulator.py`, USING, STATUS) [C: its section 4]. The two wirings run one after the other. Shared with phase 21: `emulator.py` [I]. Nobody waits for a host build.

## 5. Test plan
Guy's rule (2026-12-24): each test is necessary, the set is minimal, and it starts from the quickest state. **Without a boot** (files made in memory by `p23_files.py`; the same Python on both systems, so the Mac and the usual fast run on the PC):

| # | Only this row proves | Input | Checked by | Pass |
|---|---|---|---|---|
| A1 | both formats are applied right | IPS: a plain record, a run, a record at offset 0x454F46 ("EOF"), growth, the 3-byte cut. BPS: all four actions, an overlapping target copy. Patch bytes typed from the descriptions | output bytes | equal to the bytes written out by hand |
| A2 | bad patches are refused cheaply | BPS for another source; each format cut in the middle of a record; one flipped byte; a claim of 2^60 bytes | the exact texts; `tracemalloc` peak | the Legal text for the first; "damaged" for the rest; peak under 1 MB |
| B1 | every encrypted form is refused, plain ones are not | byte 0x18F = 0x07, 0x04 (pass), 0x00, 0x01, 0x20 (refused) in a `.cxi`; 0x01 in a `.3ds`; `.cia` with the flag in the title metadata only, in the program only, and in its second content only | the whole message | equal to the Legal text, character for character |
| B2 | the right bytes come out, and lying lengths do not | a `.cia` with two contents, a meta block and odd section sizes; compressed code made by a small compressor in the helper; contents past the end; a wrong sha256 | bytes; `title_info` | content 0 comes out equal; names and title id read; "damaged" for the last two |
| C1 | our RomFS is one that a RomFS reader finds files in | 40 files in 3 folders, one name with an accent, one replaced, one added; and an app without a RomFS | a lookup in the test **through the hash tables**, as the console does it | every path gives its bytes |
| C2 | the user's file is never changed, and the rules of the folder hold | patch and mods on the synthetic `.cia`; one unknown name; mods on a `.3dsx`; a patch that turns the encrypted flag on; a `luma/` folder in the workdir | sha256 before and after; `boot/`; texts | the original equal; no file left after a refusal |
| W1 | the wiring sends the copy, and the core's advice never shows | a fake client in place of the worker (as `test_p13_debug.py:38`, `:65`): one start with `patch=`, one that fails with the core's own text | the start arguments; the message | `<workdir>/boot/...`; the Legal text |

**With a boot** (a second or two each; a frame is about 1 ms):

| # | Only this row proves | Start and steps | Cost | Machines | Pass |
|---|---|---|---|---|---|
| V1 | the core takes our copy: unpacked `.cia`, patch, compressed code, RomFS, save | `testapp-files.cia`, `patch=` a BPS that the test makes over the bytes of `a.txt` (with the content's sha256 in the title metadata), `mods=` with `romfs/b.txt` longer than the old one and `code.ips` that changes `built`; run 30 frames; read `g_files`; save a file state | 1 boot, 30 frames | Mac, PC | "file a patched", the new `b.txt`, the new `built`; `save_dir / "save.txt"` exists; the picture is not needed |
| V2 | a state keeps the replaced files in another workdir | a second workdir, `state=` V1's file, the same patch and mods; press A; run 5 frames | 1 boot, 5 frames | Mac, PC | the read count grew and `b.txt` is still the new one |

V1's fault: `write()` leaves the old RomFS offset. V2's fault: put `b.txt` in the core's `load/mods` instead; the text falls back to the original, which is the reason for the main decision seen live.
**Size.** 7 rows without a boot, 2 live rows: **2 boots and 35 frames on each machine.** Too narrow? A plain `.cxi` boot has no row of its own: V1 boots one, unpacked. No real console and no other packer than makerom 0.19.0 are tried; USING says so. IPS on a whole file is not booted: A1 has the bytes and `code.ips` runs in V1.
Overkill? C1 and V1 both read our RomFS, but V1 has two files in one folder and would pass with a broken hash chain. Too edge-heavy? The bad inputs are four tables without a boot, because these files come from outside; the boots go to the plain case only. **"Made with, loaded without" gets no new row:** the refusal depends only on the booted file's sha256, which `test_state.py:110` (file states) and `test_raw_state_live.py:69` (in-memory states) already prove for two apps that differ [C]; W1 proves that the copy is the booted file.

## 6. Docs, gates, hours, risks, choices
**Docs**
1. `docs/USING.md`: a new section after phase 20's and 22's (patches, replaced files, `.cia`, save data), with `app.3dsx`, `app.cxi` and `fix.bps` as the only names; :62-64 and :1359 (a `.cia` gives title id and product code now); :562, :617 (states and the copy); :1100; section 20. `README.md`, the next file in `docs/release-notes/`.
2. **`STATUS.md:266` "`.cia` installs: the host loads `.3dsx`" changes in the same commit as W1**, to: "Installing titles, and encrypted files: out. An unencrypted homebrew `.cia` boots."
3. Words, before the commit: `git diff` of public text against Legal section 6. Not one of: ROM hack, game mod, crack, translation, decrypt, title key, ticket, "any .cia", NAND save, save dump, save editor, extract; no site, no title id or checksum of a published title; not "legal", "safe" or "approved". One `grep` over the changed files, read by the main session.
4. Records: roadmap `:24`, `:26`, `:231`, `:246`, `:252`, `:373` and items 2300 and 2500 name ABI 12 and 13: phase 25 becomes ABI 12, phase 24 ships the old host ABI. A phase 25 row: reword the core's "must be decrypted" text.

**Gates** (commands and locks: `docs/map/runners.md`). Each lane runs its own rows and `test_title.py`. The full suite runs **once**, on the merged branch:
- Mac: `make && make testapp-files`; under `sh tools/maclock.sh wait p23`: `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python`.
- PC, under the shared lock, in its lane folder: `sh <lane>/cenv.sh .venv/Scripts/python.exe -m pytest -q -rs -m "not slow" tests/python`, then `test_p23_live.py` with `LAZ_REQUIRE_EMULATOR=1`. `tools/skips_check.py` on the junit files.
- `python3 -I tools/docs_check.py`; `python3 -I tools/mkmap.py && python3 -I tools/mkprogress.py && python3 -I tools/status_check.py --strict-handoff && python3 -I tools/map_check.py`. `git ls-files` shows no `.cia`, `.cxi` or patch file.

**Hours:** 5 to 8 of agent time (roadmap: about 15, from phase 11's 15.08). Basis [C, `docs/hours.tsv`]: a cheap build run took 0.24 to 0.59 h on average in phases 9 to 16. Six runs (A, B, C, D, L and one fix) make 1.5 to 3.5; the main session took about 0.6 h per build hour in phase 11, so 1 to 2; review, revision, as-built review 0.5; full suites on two machines and docs 2 [I].

**Risks and open points**
1. No pack with a RomFS has been booted here yet [C]. V1 is the first. If `romfsInit` fails under a `.cxi`, look before anything else at `prepare`'s input: boot the untouched `testapp-files.cxi`.
2. The ELF's symbols are taken as valid for the `.cxi` (linked at 0x100000) [I]. D checks `built`'s bytes in `Ncch.code()` at the symbol's address, without a boot.
3. A `.cxi` has not been booted on Windows [C: only the Mac in `cxi-boot.md`]. V1 does it.
4. Code that grew into .bss: the core adds .bss behind the longer code (`AZ/loader/ncch.cpp:155` [C]), so the block is a little larger than its segments; harmless [I].
5. An installed update title in the emulated SD would replace the code (`AZ/loader/ncch.cpp:303-310` [C]). Nobody gets there through this tool; not handled.
6. A copy per workdir costs disk: a `Pool` of 8 with a 100 MB app writes 800 MB. Accepted; USING says it. The next open or a deleted workdir frees it.
7. Legal's "fixed-key mode counts as encrypted" is read as in step B1. A literal "bit 0x01 must be clear" would refuse makerom's own plain files. The reviewer should confirm this reading.

**Choices Guy may flip** (the first is what gets built)
1. Replaced files are written into a copy, with no host change. Or the core's own folder with ABI 12: less code, but states then work only in the workdir that made them.
2. An unknown name in the `mods` folder is an error. Or it is ignored, which hides a typing mistake.
3. `patch=` takes one file. Or a list, applied in order.
4. A damaged content checksum in a `.cia` is refused. Or only a warning, which would help hand-edited files.
5. Replacing icon, banner or the exheader is out. Or in: the emulator shows none of them, but `title_info` would.
6. `mods=` refuses a workdir that also has Azahar's own `load/mods` or `luma` folder for the app. Or it boots, and states do not notice those files.
