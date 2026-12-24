# Phase 23 plan: patches, replaced files, unencrypted homebrew `.cia`, where the save data lies

| Rev | Date | By | What |
|---|---|---|---|
| 1 | 2026-12-24 | planner (opus) | first plan, before its review |
| 2 | 2026-12-24 | planner (opus) | after `docs/reviews/p23-review.md`; the note is at the end |

Item laz-2300. Source: `docs/plans/roadmap-2.md` (phase 23 entry, section 2), `docs/research/legal-phase-23-26.md` (**binding**; "Legal" below), `docs/research/cxi-boot.md`. Briefs: `docs/briefs/p23-lanes.md`. **[C]** = checked by reading or measuring, **[I]** = inferred.
**Exit gate:** the section 5 rows pass on the machines they name; the Legal words check (section 6, docs 3) is clean; every help text names only file types that boot.
`EMU` = `python/libazahar/emulator.py`, line numbers on branch `p20` at e869fd4a; go by the method's name when they have moved. `AZ` = `dl/azahar-src/unpacked/azahar-unified-source-2126.2/src/core`.

**The main decision, different from the roadmap: Python writes the replaced files into a new copy of the `.cxi`; the core's `load/mods` folder is not used. So there is no host change and no ABI 12.** Reasons:
- A state stores the **absolute path** of the core's mods folder (`AZ/file_sys/layered_fs.h:142-151`). Loaded in another workdir, the path is missing and the core returns without a word (`layered_fs.cpp:143`): the replaced files are gone. Patch 0025 rebases only the SD and NAND folders [C].
- The copy does not have that flaw: the core notes the booted file (`AZ/core.cpp:360`), a save swaps its path for `%CITRA_ROM_FILE%` (`AZ/../common/file_util.cpp:1038-1065`), and a load puts the new workdir's copy in its place [C].
- With a copy, the booted file **is** the app plus patch plus replaced files. The host already compares its sha256 for file states (`host/state.c:397-424`) and in-memory states (`:692`) [C]. Both directions of "made with, loaded without" are refused by today's code, and old states load as before.
- The core's patch readers check bounds loosely (`AZ/file_sys/patch.cpp:17-58`, `:260-281`), and an app without a RomFS ignores a `romfs/` folder without a word (`ncch_container.cpp:612-615`) [C].
- The price: our own RomFS writer, about 150 lines, whose input is checked.

## 1. Public calls
```python
Emulator(app, workdir, *, ..., patch: Union[str, Path, None] = None, mods: Union[str, Path, None] = None)
Emulator.save_dir -> Optional[Path]      # property
```
`Pool` and `Wireless.open` pass both through as they are, one copy per workdir [C]. New command line flags and live verbs wait for phase 26 (roadmap section 2, rule 6). With both None, a `.3dsx`, `.elf`, `.cxi` or `.3ds` boots the user's own file, as today.

**`app`** may now also be an unencrypted homebrew `.cia`: its first program (content index 0) is written to the workdir and booted. `emu.app` and `emu.title` stay those of the file the user named. A `.cia` and a `.cxi` holding the same program share states, because the booted bytes are equal [C: the packs in `runs/p19/cxi/`].
**`patch=`**: "Applies the patch to a copy. Use it on an app you built or are allowed to change." One IPS or BPS file, known by its first bytes, not its name. It is applied to the file the user named, of any kind.
**`mods=`**: a folder of replaced files, for an app you built or may change; `.cxi` or `.cia` only. Accepted, each also under `exefs/` except `romfs/`:

| Name | Effect |
|---|---|
| `romfs/<path>` | replaces or adds that file; an app without a RomFS gets one |
| `code.bin` | replaces the program code, uncompressed |
| `code.ips`, `code.bps` | patches the uncompressed code (offset = address minus 0x100000) |

All three code names must keep the length of the app's own code: the startup code of a libctru app clears everything behind it, so longer code would be erased before it runs [C, the review].

**`save_dir`**: where your app's save data lies: `<emu.sd>/Nintendo 3DS/<32 zeros>/<32 zeros>/title/<id high, 8 hex>/<id low, 8 hex>/data/00000001`, lower-case hex, for the running app's own title id (`AZ/file_sys/archive_source_sd_savedata.cpp:22-28` [C]). A path only: it may not exist before the app makes its save. None for a `.3dsx` or `.elf`: they have no title id, and their files are on `emu.sd`.

**Order at boot:** look for other overrides (only with `patch=` or `mods=`) → check the encryption flags → patch the named file → check the flags again → unpack the `.cia` → write the replaced files → boot. The user's file is only ever opened for reading.
**The copy** is `<workdir>/libazahar-boot/<stem><suffix>` (`.cxi` for a `.cia`), written under `<stem>.part` or `<stem>.part2` and moved with `os.replace`. In that folder we delete only files with these three names. When no copy is needed the folder is neither made nor touched. The same inputs give the same bytes, on both systems.

| Odd case | Result |
|---|---|
| encrypted flag in the title metadata or the program, in a `.cxi`, `.cia` or `.3ds`; before or after the patch; the core itself says "encrypted" | `BootError`, exactly: "`<file>` is encrypted. libazahar runs unencrypted homebrew only." Nothing follows it, no evidence line either. `<file>` = the path the user named |
| a file with no known magic | the core's own "Failed to obtain loader" text, as today |
| BPS whose source size or checksum differs | `ArgumentError`: "This patch was made for a different file (the checksum does not match)." |
| IPS made for another file | cannot be noticed, the format has no checksum; USING says so and recommends BPS |
| truncated or damaged patch, no known format | `ArgumentError`: "patch `<file>` is damaged (`<what>` at byte N)" / "patch `<file>` is neither an IPS nor a BPS file" |
| a patch that claims a huge output, or lies about a length | the claimed size is never allocated. A claim over 1 GiB is refused; the output grows as actions run and is "damaged" when it passes the claim or ends short of it. A patch file or a file to patch over 1 GiB is refused before it is read |
| `patch=` and `mods=` together | the patch first, then the replaced files; `code.ips` sees the patched code |
| two of `code.bin`, `code.ips`, `code.bps`, or the same name in both places | `ArgumentError` naming both |
| code of another length after `code.bin`, `code.ips` or `code.bps` | `ArgumentError` with both lengths |
| a `romfs/` name that equals one of the app's except for case | `ArgumentError` naming both: the app would go on reading the old file |
| unknown name in the folder (`romfs_ext/`, `exheader.bin`, `icon`, ...), a symlink, an empty folder | `ArgumentError` listing the accepted names. Hidden files such as `.DS_Store` are skipped |
| `mods=` with a `.3dsx`, `.elf` or `.3ds` | `ArgumentError`: "mods= needs a .cxi or .cia; use patch= for other files" |
| `.cia` with several programs | the first one boots, the others are not read; but one encrypted content that is present refuses the whole file, as the core does |
| `.cia` whose list of present contents lacks index 0 | `ArgumentError` "`<file>` is damaged: its first program is missing" |
| `.cia`, or a `.cxi` with `mods=`, with sizes past the end of the file, records that do not fit in the title metadata's own size, an offset inside the header, a wrong content sha256 | `ArgumentError` "`<file>` is damaged: ..." |
| a plain `.cxi` without `mods=`, any plain `.3ds` | meets only the flag test, never "damaged": what boots today still boots |
| `libazahar-boot` is a symlink, or the app itself lies in it and a copy is needed | `ArgumentError`; nothing is deleted |
| our old copy cannot be replaced (Windows, still open) | `HostError` naming the file |
| state made with patch or replaced files, loaded without, or the other way round | today's `StateError` "another app"; `LAZ_STATE_ANY_APP=1` skips it, as today |
| `<workdir>/sys/Azahar/load/mods/<ID>/`, or `luma/titles/<ID>/` in the SD folder or in `sd_seed`, **with** `patch=` or `mods=` | `ArgumentError` naming the folder: the core would add files that the state check cannot see |
| the same **without** them, or `<app>.exefsdir/`, `<app>.romfs`, `<app>.exefs`, `<app>.exheader` beside the app | as today (1.x promise); USING says that the state check does not see them (`ncch_container.cpp:288-303`, `:379-399`, `:519-541`, `:578-582` [C]). Our copy has nothing beside it |

## 2. New modules (interfaces the lanes share; final)
```python
# _patch.py (A)
class PatchError(ArgumentError)
MAX_BYTES = 1 << 30
def apply_patch(source: bytes, patch: bytes, name: str) -> bytes         # name: the patch file, for the texts
# _ncch.py (B). The constructors read headers only: no flag test, no look at the title metadata
def encrypted_error(shown: Path) -> BootError                            # the Legal text, marked as a refusal
def is_refusal(exc: BaseException) -> bool                               # True for an error made by encrypted_error
def check_plain(path: Path, shown: Optional[Path] = None) -> None        # by content; raises encrypted_error(shown or path); other kinds pass
class Cia:   __init__(path: Path);  meta_offset: int;  title_id: int;  contents: Tuple[Content, ...];  program_offset: int
             write_program(out: Path) -> None                            # Content: index, encrypted, present, offset, size, sha256
class Ncch:  __init__(path: Path, at: int = 0);  title_id: int;  product_code: str;  plain: bool;  icon() -> bytes
             code() -> bytes;  romfs() -> Optional[Tuple[int, int]]      # offset in the file and size of the level-3 block
             write(out: Path, code: Optional[bytes], romfs: Optional[Path]) -> None      # romfs: a file made by _romfs.build
# _romfs.py (C)
def read_tree(f: BinaryIO, offset: int, size: int) -> Dict[str, Tuple[int, int]]     # "dir/name" -> (offset in f, size)
def build(out: Path, base: Optional[Tuple[Path, int, int]], files: Mapping[str, Path]) -> None
# _appfile.py (C)
def prepare(app: Path, boot_dir: Path, patch: Optional[Path], mods: Optional[Path]) -> Path       # the file to boot; app itself when no copy is needed
def check_other_overrides(title_id: Optional[int], workdir: Path, sd: Path, seed: Optional[Path]) -> None
```
`Cia.title_id`, `contents` and `program_offset` read the title metadata at first use, so a file with a broken one still gives its names. "Damaged" is an `ArgumentError` everywhere.
Each file's head says: "written from public format descriptions", the description's name and the date (BPS: byuu's public domain specification; IPS: facts, own words; NCCH, CIA, RomFS: the 3dbrew wiki by name, no link, and Azahar's GPLv2+ source where a detail comes from it, with its notice if lines are ported). Never "clean room".
**No code from ctrtool, pyctr, ninfs, custom-install or GodMode9; they are not opened.** Standard library only.

## 3. Steps
**A. Patch readers** (`_patch.py`)
1. IPS: "PATCH", 3-byte offset, 2-byte size (big-endian), run-length record when the size is 0. "EOF" ends the file only when 0 or 3 bytes follow it (an offset may read as "EOF"); 3 bytes shorten the output. Growth is filled with zeros. *Test A1. Fault: treat every "EOF" as the end.*
2. BPS: magic, numbers of at most 10 bytes, source and target size, metadata skipped, four actions, three CRC32 values. Check in this order: the patch's own checksum ("damaged"), the claimed size, source size and checksum (the Legal text), then apply, then the target checksum. Overlapping target copies in growing chunks, not byte by byte. *Test A1. Fault: a target copy without overlap.*
3. Limits: never allocate the claim; every length is compared with the bytes that are there; the output is "damaged" when it passes the claim or ends short of it. *Test A2. Faults: drop the cap (the row's 2^60 claim must then turn red); `bytearray(claimed size)`.*

**B. Reader for `.cxi` and `.cia`** (`_ncch.py`, `title.py`)
1. Flags. NCCH byte 0x18F: **bit 0x04 set = plain; clear = refused**, whatever else is set. A plain file from makerom 0.19.0 has 0x07, so bit 0x01 (fixed key) stands beside 0x04 [C: `runs/p19/cxi/testapp.cxi`]. The core reads it the same way (`ncch_container.cpp:239`, `:270`), and `fixed_key` is used nowhere on the load path [C, the review]. A fixed-key file has 0x01 without 0x04 and is refused, as Legal asks. `.3ds`: partition 0 (table at 0x120, units of 0x200); a table that leads nowhere passes. *Test B1. Fault: test for "non-zero".*
2. `.cia`: header 0x2020, then certificates, ticket, title metadata, contents, meta, each part aligned to 64. **The ticket is stepped over by its length, never kept, printed or read.** The header's bit list says which contents are present (from 0x20 on; index 0 = 0x80 of the first byte, `AZ/file_sys/cia_container.h:42-52`); an absent one has size 0 in the file.
   Title metadata: signature block 0x240, 0x140 or 0x80 bytes for types 0x10003 to 0x10005; from its end title id +0x4C, content count +0x9E, records of 0x30 bytes from +0x9C4 (id u32, index u16, type u16, size u64, sha256; big-endian). Type bit 0 = encrypted, tested on present contents only (`title_metadata.cpp:204-213`). All [C].
   `check_plain` on a `.cia`: those flags, then the flag byte of the first program. `write_program` refuses when index 0 is not present, copies it in 1 MiB pieces and compares its sha256. Say nowhere that signatures are checked. *Test B1, B2. Fault: read the content offset without alignment.*
3. `Ncch.code()`: ExeFS `.code`, uncompressed when bit 0 of byte 0x0D of the exheader is set (backward LZSS, model `ncch_container.cpp:58-125`, every index checked). The size comes from the file's footer: refuse more than the exheader's text + ro + data pages (u32 at +0x14, +0x24, +0x34, times 0x1000) and never more than 128 MiB, before allocating; stop when the output passes it. *Test B2. Fault: drop the size test.*
4. `Ncch.write()`: copy the file; append a new ExeFS (every other section copied, `.code` replaced and uncompressed) and the RomFS at 0x200 borders; set their offsets and sizes and `content_size` in the header; clear the compress bit when code is written; clear bit 0x02 of byte 0x18F when a RomFS is given. The output stays under 4 GiB, else `ArgumentError` (the core's RomFS offset has 32 bits, `ncch_container.cpp:620-627`).
   Appending keeps the old bytes, so the copy is larger; the hash fields are left stale, because the core does not check them [C]. **A console would not take such a copy**: USING says it is for this tool only. *Test B2. Fault: keep the compress bit.*
5. `title.py:119-131`: **a bug today**: it looks for the names of a `.cia` right after the title metadata; they lie after the contents, at align64(content offset + the header's `content_size`) [C: `cia_container.cpp` `GetMetadataOffset`]. Use `Cia.meta_offset`, else the icon of its first program. `title_id` and `product_code` of a `.cia` come from the first program's header, else the id from the title metadata.
   `.cxi` and `.3ds`: names from the ExeFS icon of a plain file. An encrypted file gives its ids and no icon names; "damaged" becomes empty fields, never an error, wherever today's code gives fields. Read by seeking, not the first 64 MiB. `test_title.py:45-51` and `:83-88` build the wrong layout: correct them with it. *Test: `test_title.py`. Fault: the old offset.*

**C. RomFS and the boot file** (`_romfs.py`, `_appfile.py`)
1. `read_tree`: the level-3 block: header 0x28, directory entries 0x18 + name, file entries 0x20 + name, UTF-16. Every offset checked; a loop in the sibling links ends with "damaged". *Test C1. Fault: follow a link without the visited set.*
2. `build`: 0x1000 bytes of zeros, then the level-3 block, padded to 0x200: old files plus `files`, sorted by name; both hash tables (`parent ^ 123456789`, then per 16-bit unit rotate right 5 and xor, `layered_fs.cpp:307-315`; table sizes `:428-441`); file data aligned to 16, copied in pieces, for exactly the size measured at the start; shorter or longer at the copy is an error.
   Names from `files` are normalised to NFC (macOS gives NFD); the app's own names are never changed. A clash in case only, and a file in place of a folder, are `ArgumentError`s. *Test C1. Fault: hash the name's bytes, not its 16-bit units.*
3. `prepare`: the order and the folder rules of section 1; when anything fails the two parts are removed, and the copy only once this call has replaced it. `check_other_overrides` does nothing for title id None. *Test C2. Faults: write into the user's file; skip the second flag check.*

**D. Test app `testapp-files/`** (model: `testapp-sdopen/`)
1. `main.c`: a global `g_files` with a magic, a frame counter, `built` (copied at the start from a global `volatile const u32 k_built`; without `volatile` the compiler puts the value into the code and a patch shows nothing), the first 16 bytes of `romfs:/a.txt` and `romfs:/b.txt`, a count of reads, `save_result`. At the start it mounts its RomFS, reads both files, formats its save data and writes `save.txt`; on every A press it reads `b.txt` again. It draws nothing but a clear colour. **The app opens its RomFS once and keeps it open**: the state must hold an open RomFS.
2. `romfs/a.txt` "file a original", `romfs/b.txt` "file b original"; `app.rsf` with `EnableCrypt: false`, `EnableCompress: true`, `SaveDataSize: 128K`, `UniqueId: 0xFF3FE` (title id 0x000400000FF3FE00, made up) and the RomFS folder; an SMDH; Makefile targets for `build/testapp-files.elf`, `.cxi`, `.cia`. No built pack is committed. makerom: `LAZ_MAKEROM`, else `makerom` on the PATH; on the PC the packs are copied from the Mac, so nothing new is installed there.
3. Root `Makefile` (:66-67, :185-186, :367-368, `.PHONY` :115, :232, :373) and `tools/clone_check.sh` (:25, :96) with `test_clone_check.py:77`, which pins the same list. *Test: `test_clone_check.py`, then V1. Fault: none, the build is checked by V1's lane.*

**W. Wiring** (main session)
1. EMU `__init__` :403: the two keyword arguments. `_load_symbols` stays at :417, before anything is made. Right after the folders are made (:461): with `patch=` or `mods=` `check_other_overrides(title id of the named file, workdir, self._sd, sd_seed)`, then `self._boot_app = _appfile.prepare(self._app, workdir / "libazahar-boot", patch, mods)`; for an `.elf` app with `patch=` and no `elf=` the symbols are read again from the copy.
   Class default `_boot_app = None`, which falls back to `_app` (test doubles set only `_app`). Only `_prepare_files` (:515), `_boot` (:613) and the new `save_dir` (beside `sd` :661) read it; `title` :640 and `app` :651 stay on `_app`. *Test W1. Fault: pass `self.app`.*
2. EMU `_boot` at the "start" request (:616): a `BootError` that holds one of the core's two exact sentences (`citra_libretro.cpp:384-386`, `:535-537`) becomes `encrypted_error(self._app)`, `from None`. In `__init__` (:492) a refusal is not annotated, or "(evidence: ...)" would follow the Legal text and point at a log with the core's advice. This also covers the core's compressed file kinds, which Python cannot look into. *Test W1. Faults: remove the catch; annotate the refusal.*
   **Known gap:** the C program `azhost run`, which is released (`README.md:82`), still prints the core's own sentence (`host/azhost_main.c:254`). Closing it needs a host or core build: phase 25.
3. Help: `_cli.py:722` and `live.py:1330` "(a .cia cannot be run)" becomes "the .3dsx, .elf, unencrypted .cxi or unencrypted homebrew .cia file to run". `azhost run` still refuses a `.cia` and says so. *Fault: none; `docs_check.py` and the words check.*

## 4. Lanes
| Lane | May touch (nothing else) | Waits for |
|---|---|---|
| A patch readers | `_patch.py`, `tests/python/p23_patches.py` (makes patches), `test_p23_patch.py` | nothing |
| B `.cxi` and `.cia` | `_ncch.py`, `title.py`, `test_title.py`, `test_p23_ncch.py`, `tests/python/p23_files.py` (makes the synthetic files) | nothing |
| D test app | `testapp-files/`, `Makefile`, `tools/clone_check.sh`, `test_clone_check.py` | nothing |
| C RomFS, boot file | `_romfs.py`, `_appfile.py`, `test_p23_romfs.py`, `test_p23_appfile.py` | step 1, 2 and C1: nothing. `prepare` and C2: A and B merged into `p23` |
| W wiring | main session: `emulator.py`, `_cli.py`, `live.py`, `test_p23_wiring.py`, docs | phase 20 merged into main; A, B, C. Not at the same time as phase 22's wiring |
| L live rows | `test_p23_live.py`, `conftest.py` (one fixture), the `LAZ_OPTIONAL_INPUTS` line of three workflows | W, D |

**A, B and D can start now, side by side,** each in its own worktree and under 100 calls. No open branch touches their files: laz-1903, which changed the root `Makefile`, is merged [C]. C can start now too with its first half, or follow B. A to D do not touch `errors.py`, `results.py`, `conftest.py` or `__init__.py`.
Shared with phase 22: only the files of its wiring (`emulator.py`, USING, STATUS) [C]. Shared with phase 21: `emulator.py` [I]. Nobody waits for a host build. A Mac build or boot stays out of phase 19's quiet window.

## 5. Test plan
Guy's rule (2026-12-24): each test is necessary, the set is minimal, and it starts from the quickest state. **Without a boot** (files made in memory by the two helpers; the same Python on both systems, so the Mac and the usual fast run on the PC):

| # | Only this row proves | Input | Checked by | Pass |
|---|---|---|---|---|
| A1 | both formats are applied right | IPS: a plain record, a run, a record at offset 0x454F46 ("EOF"), growth, the 3-byte cut. BPS: all four actions, an overlapping target copy. Patch bytes typed from the descriptions | output bytes | equal to the bytes written out by hand |
| A2 | bad patches are refused cheaply | BPS for another source; each format cut in the middle of a record; one flipped byte (BPS only, an IPS cannot notice it); **with a correct patch checksum**: a claim of 2^60 bytes, a claim of 900 MiB with no actions, a source copy that points outside | the texts; `tracemalloc` peak | the Legal text for the first; "damaged" for the rest, and for the last three it names the size or the offset; peak under 1 MB |
| B1 | every encrypted form is refused, plain ones are not | byte 0x18F = 0x07, 0x04 (pass), 0x01 (refused) in a `.cxi`; 0x01 in a `.3ds`; `.cia` with the flag in the title metadata only, in the program only, and in its second content only (marked present) | the whole message | equal to the Legal text, character for character |
| B2 | the right bytes come out and go back in, and lying lengths do not | a `.cia` with two contents, a meta block and odd section sizes, its program with an icon, a banner and code packed by a small compressor in the helper; then `write(out, code, romfs)` on that program, read by a new `Ncch`; contents past the end; a wrong sha256; index 0 not present; an LZSS footer that claims 2 GiB | bytes; `title_info` | content 0 comes out equal; names, title id and product code read; `code()` = the new code, `romfs()` = the new block, icon and banner still there; "damaged" for the last four |
| C1 | our RomFS is one that a RomFS reader finds files in, and a bad one ends | 40 files in 3 folders, one name with an accent, one replaced, one added; an app without a RomFS; a tree whose sibling link points back; a file entry past the end | a lookup in the test **through the hash tables**, its formula written from `layered_fs.cpp:307-315`, not taken from `_romfs.py` | every path gives its bytes; "damaged" for the last two |
| C2 | the user's file is never changed, and the rules of the folder hold | patch and mods on the synthetic `.cia`, with a stranger's file already in `libazahar-boot/`; one unknown name; a name that differs in case; `code.bin` one byte longer; mods on a `.3dsx`; a patch that turns the encrypted flag on; a `luma/titles/<ID>/` folder in the seed | sha256 before and after; the folder's list; texts | the original equal; the stranger's file still there; none of our files left after a refusal |
| W1 | the wiring sends the copy, and the Legal text stands alone | a fake client in place of the worker (as `test_p13_debug.py:20-75`) whose `annotate` calls the real `attach_evidence`: one start with `patch=`, one that fails with the core's own sentence | the start arguments; `str(exc)` | `<workdir>/libazahar-boot/...`; equal to the Legal text |

**With a boot** (a second or two each; a frame is about 1 ms):

| # | Only this row proves | Start and steps | Cost | Machines | Pass |
|---|---|---|---|---|---|
| V1 | the core takes our copy: unpacked `.cia`, patch, compressed code, RomFS, save; and our reader takes a real `.cia` | first, without a boot: `title_info` of the real `testapp-files.cia`; then `patch=` a BPS that the test makes over the bytes of `a.txt` (with the content's sha256 in the title metadata), `mods=` with `romfs/b.txt` longer than the old one and `code.ips` that changes `built`; run 30 frames; read `g_files`; save a file state | 1 boot, 30 frames | Mac, PC | name, title id, product code right; "file a patched!", the new `b.txt`, the new `built`; `save_dir / "save.txt"` exists |
| V2 | a state keeps the replaced files in another workdir | **V1's emulator is closed and its `libazahar-boot/` renamed**, so nothing can be read from there; a second workdir, `state=` V1's file, the same patch and mods; press A; run 5 frames | 1 boot, 5 frames | Mac, PC | the read count grew and `b.txt` is still the new one |

V1's fault: `write()` leaves the old RomFS offset. V2's fault: open workdir 2 without `mods=` and with `LAZ_STATE_ANY_APP=1`; the new `b.txt` must be gone.
**Size.** 7 rows without a boot, 2 live rows: **2 boots and 35 frames on each machine.** Too narrow? A plain `.cxi` boot has no row of its own: V1 boots one, unpacked. No real console and no other packer than makerom 0.19.0 are tried; USING says so. IPS on a whole file is not booted: A1 has the bytes and `code.ips` runs in V1.
Overkill? C1 and V1 both read our RomFS, but V1 has two files in one folder and would pass with a broken hash chain. Too edge-heavy? The bad inputs are tables without a boot, because these files come from outside; the boots go to the plain case only. **"Made with, loaded without" gets no new row:** the refusal depends only on the booted file's sha256, which `test_state.py:110` (file states) and `test_raw_state_live.py:69` (in-memory states) already prove for two apps that differ [C]; W1 proves that the copy is the booted file.

## 6. Docs, gates, hours, risks, choices
**Docs**
1. `docs/USING.md`: a new section after phase 20's and 22's (patches, replaced files, `.cia`, save data), with `app.3dsx`, `app.cxi` and `fix.bps` as the only names; :62-64 and :1360 (what `title_info` gives now); :562, :617-618 (states and the copy); :1100; section 20. The files beside the app that the state check does not see. `README.md`, the next file in `docs/release-notes/`.
2. **`STATUS.md:266` "`.cia` installs: the host loads `.3dsx`" changes in the same commit as W's code**, to: "Encrypted files: out. An unencrypted homebrew `.cia` boots from a copy in the workdir; nothing is put on the emulated console."
3. Words, before the commit, against Legal section 6: one `grep` over the **added lines** of the public text (README, USING, STATUS, release notes, help and error texts), read by the main session. Not one of: ROM hack, game, crack, cheat, translation, region free, mod packs, mod sites, decrypt, title key, ticket, install, "any .cia", NAND save, save dump, save editor, extract, rip; no site, no title id or checksum of a published title; not "legal", "safe" or "approved". The code comments that say the ticket is stepped over are not public text.
4. Records: roadmap `:24`, `:26`, `:231`, `:246`, `:252`, `:373` and items 2300 and 2500 name ABI 12 and 13: phase 25 becomes ABI 12, phase 24 ships the old host ABI. A new row in the roadmap's phase 25: "reword the core's 'must be decrypted' text, which `azhost run` prints too (a two-line change at `host/api.c:443` would do for the host)".

**Gates** (commands and locks: `docs/map/runners.md`). Each lane runs its own files. The full suite runs **once**, on the merged branch:
- Mac: `make && make testapp-files`; under `sh tools/maclock.sh wait p23`: `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python`.
- PC, under the shared lock, in its lane folder: `sh <lane>/cenv.sh .venv/Scripts/python.exe -m pytest -q -rs -m "not slow" tests/python`, then `test_p23_live.py` with `LAZ_REQUIRE_EMULATOR=1`. `tools/skips_check.py` on the junit files.
- `python3 -I tools/docs_check.py`; `python3 -I tools/mkmap.py && python3 -I tools/mkprogress.py && python3 -I tools/status_check.py --strict-handoff && python3 -I tools/map_check.py`. `git ls-files` shows no `.cia`, `.cxi` or patch file.

**Hours:** 5 to 8 of agent time (roadmap: about 15, from phase 11's 15.08). Basis [C, `docs/hours.tsv`]: a cheap build run took 0.24 to 0.59 h on average in phases 9 to 16. A 0.4, B 0.6, C 0.6, D 0.4, L 0.6 with its PC run, one fix round 0.4: about 3. W 0.5; reading and merging 1 to 1.5; review, revision, as-built review 0.6; full suites on two machines and docs up to 2 [I].

**Risks and open points**
1. No pack with a RomFS has been booted here yet [C]. V1 is the first. If `romfsInit` fails under a `.cxi`, look before anything else at `prepare`'s input: boot the untouched `testapp-files.cxi`.
2. The ELF's symbols are taken as valid for the `.cxi` (linked at 0x100000) [I]. Lane L checks `k_built`'s bytes in `Ncch.code()` at the symbol's address, without a boot, before V1.
3. A `.cxi` has not been booted on Windows [C: only the Mac in `cxi-boot.md`]. V1 does it.
4. An update title in the emulated SD folder would replace the code (`AZ/loader/ncch.cpp:303-310` [C]). Nobody gets there through this tool; not handled.
5. A copy per workdir costs disk: a `Pool` of 8 with a 100 MB app writes 800 MB. Accepted; USING says it. A deleted workdir frees it.
6. `check_other_overrides` uses the title id of the file the user named. A patch that changes that id is not looked at again [I]: rare, and the user made both.

**Choices Guy may flip** (the first is what gets built)
1. Replaced files are written into a copy, with no host change. Or the core's own folder with ABI 12: less code, but states then work only in the workdir that made them.
2. An unknown name in the `mods` folder is an error. Or it is ignored, which hides a typing mistake.
3. `patch=` takes one file. Or a list, applied in order.
4. A wrong content checksum in a `.cia` is refused. Or only a warning, which would help hand-edited files.
5. Replacing icon, banner or the exheader is out. Or in: the emulator shows none of them, but `title_info` would.
6. `mods=` refuses a workdir that also has Azahar's own `load/mods` or `luma` folder for the app. Or it boots, and states do not notice those files.

## Revision note (rev 2)
All 18 SHOULD and 10 NIT findings of the review are in; none was found wrong against the source. Out: code that grows, `code_limit`, the open question on the fixed-key flag. Lines rechecked on `p20` at e869fd4a, where all lanes of phase 20 and laz-1903 are merged.
Two details differ in form, not in aim: S16's title id is the named file's (risk 6), and S15's list of readers of `_boot_app` gains `save_dir`, which must show the id that really boots.
New beside the review: an app that lies in `libazahar-boot/` itself is refused when a copy is needed (else we would overwrite the user's file); `check_plain` takes the name to show, so a refusal after patching names the user's file, not our copy; `Cia` reads its title metadata only at first use, so `title_info` keeps the names of a file with a broken one; plain `.cxi` and `.3ds` files now give their names too, with the same code.
