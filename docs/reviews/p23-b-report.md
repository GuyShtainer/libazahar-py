# Phase 23 lane B: .cxi and .cia reader (laz-2300)
Branch p23-b, worktree .claude/worktrees/p23-b. No emulator, make, PC or push.

## Commits
- 423e97ff style: keep two docstring lines within the width (laz-2300 step B5)
- 0c8e5b41 feat: title_info reads a .cia's meta block behind its contents and an icon by seeking (laz-2300 step B5)
- 84ef2ca7 feat: write an NCCH copy with new code and RomFS (laz-2300 step B4)
- 65cb99cd feat: read the code, icon and RomFS of a plain NCCH (laz-2300 step B3)
- fd4c07cf feat: write a CIA's first program to a file (laz-2300 step B2)
- 613af059 feat: refuse encrypted NCCH, NCSD and CIA files (laz-2300 step B1)

## Test lines (word for word), last run
`PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs -m "not slow" tests/python/test_p23_ncch.py tests/python/test_title.py`
    ...............s.                                                        [100%]
    SKIPPED [1] tests/python/test_title.py:128: build/testapp.3dsx is not built here
    16 passed, 1 skipped
Also once with test_info_cmd.py: 18 passed, 1 skipped.
docs_check: all PASS. status_check --strict-handoff: OK.

## Planted faults (each undone, row green again)
| Row | Fault | RED line | Green |
|---|---|---|---|
| B1 | flag test as "non-zero" | "E Failed: DID NOT RAISE BootError" / "1 failed" | "1 passed" |
| B2 | content offset without alignment | "...app.cia is damaged: the first program does not match its sha256" / "2 failed, 1 passed" | "3 passed" |
| B2 | footer size test dropped | "E assert 2147486664 < (8 << 20)" / "1 failed, 2 passed" | "3 passed" |
| B2 | compress bit kept in write | "copy.cxi is damaged: the code claims 1701086531 bytes" / "1 failed, 2 passed" | "3 passed" |
| test_title | old meta offset | "At index 1 diff: '' != 'lazpy test app'" / "1 failed, 12 passed, 1 skipped" | "13 passed, 1 skipped" |
None survived.

## Checked on real makerom files (runs/p19/cxi, read only; output in the scratchpad)
- write_program of testapp.cia gives a file equal to testapp.cxi; check_plain passes both.
- Ncch.code() of the compressed .cxi (155648 bytes) equals all three LOAD segments of build/testapp.elf, 0 bytes differ.
- write(code) then code() is equal. title_info gives title id and product code (these packs have no icon and no RomFS).

## Differences from the brief
- ExeFS has EIGHT entries of 16 bytes, not ten (ncch_container.cpp: kMaxSections = 8; header struct section[8]). Built as 8.

## Signatures: tests/python/p23_files.py (lane C imports it)
    TITLE_ID = 0x000400000FF3FE00; UNIT = 0x200; EXHEADER_BYTES = 0x800
    make_smdh(short: str = "lazpy test app") -> bytes
    make_ncch(code: bytes, *, romfs: Optional[bytes] = None, flags: int = 0x07, compress: bool = False,
              icon: bytes = b"", banner: bytes = b"", title_id: int = TITLE_ID, product: str = "CTR-P-LAZF") -> bytes
        # romfs = the whole region (0x1000 bytes before level 3), padded to 0x200; code is stored as given
    make_cia(contents: Sequence[bytes], *, meta: bytes = b"", present: Optional[Iterable[int]] = None,
             encrypted: Iterable[int] = (), title_id: int = TITLE_ID, certs: int = 0xA01, ticket: int = 0x351) -> bytes
    make_ncsd(ncch: bytes) -> bytes
    pack_code(data: bytes, keep: int = 16) -> bytes      # use with make_ncch(..., compress=True)

## What lane C and the wiring must know
- _ncch: encrypted_error, is_refusal, check_plain(path, shown=None), Content, Cia, Ncch, as in plan section 2.
  Cia also has meta_size. ENCRYPTED_TEXT holds the refusal text.
- check_plain on a .cia with a broken header or title metadata raises ArgumentError "damaged" (it cannot boot anyway);
  on a .cxi or .3ds it never says damaged.
- Cia.write_program and Ncch.write remove their out file on any failure and refuse out == the source. OSError passes
  through unwrapped (prepare wraps it in HostError).
- Ncch.write: at != 0 is ArgumentError; a not-plain program raises the refusal; code must be the uncompressed bytes
  (length equality with the old code is the caller's test); romfs is the file _romfs.build makes.
- Ncch.romfs() gives (offset of level 3, region size - 0x1000), so the size includes the 0x200 padding.

## Unproven
- No boot: that the core takes a written copy is row V1 (lane L). RomFS write is proven on synthetic files only.
- The unpacker is plain Python; a program of tens of MiB would take a while (not timed).

## Text for the docs
USING: `title_info` of a .cia reads the names from the block behind its contents, else from the first program's icon,
and now gives its title id and product code; .cxi and .3ds give their names too. An encrypted program gives ids only.
