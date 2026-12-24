# Phase 23, lane D (testapp-files): done

Branch p23-d: 05b5a297 (testapp-files/, root Makefile), 0b02a075 (clone_check.sh, test_clone_check.py). Not pushed.

## Build
`PATH=/opt/devkitpro/devkitARM/bin:/opt/devkitpro/tools/bin:$PATH LAZ_MAKEROM=<makerom> nice -n 10 make testapp-files`
(114 GB free; into the worktree's own build/). makerom v0.19.0 took every key of app.rsf: `RomFs: RootPath: $(APP_ROMFS)`
(given by the Makefile with -DAPP_ROMFS), `SaveDataSize: 128K`, `CTR-P-LAZF`. Nothing refused, nothing extra needed.
Without LAZ_MAKEROM and without makerom on PATH: "makerom not found: set LAZ_MAKEROM to it, or put makerom on the PATH."

## Checks on the packs (no boot)
- .cxi flags byte 0x18F = 0x05: bit 0x04 set, bit 0x02 clear. Title id 0x000400000FF3FE00. Product CTR-P-LAZF.
- "file a original" and "file b original": once each in the .cxi and in the .cia. The .cxi is byte for byte inside the .cia (offset 0x3900).
- Exheader: code compressed; save data size 0x20000. ExeFS: .code (41632 B), icon, logo. No banner. RomFS at 0x11000, size 0x4000.
- ELF: g_files 0x00111b08 (0x34 bytes, .bss); k_built 0x0010f000 (.rodata), bytes 11 11 11 11.

## Packs for lane L: runs/p23/D/
219f8438b96ec286ad60c28ddf441137f14e5081727a7afd5947fcdc0efdf071  testapp-files.elf
3c482c0e5752f0ab49f598ee8b94abfca248b43a3b259fe8882ee105818db830  testapp-files.cxi
234f25c18390b9103fe973c97cfcd29aad9efbea73870d9640162dcdec1ee84f  testapp-files.cia

## Tests (tests/python/test_clone_check.py)
- Green: "26 passed in 8.14s" (before the row was strengthened), "26 passed in 3.99s" (after).
- Planted fault (new names in the script only), first try: SURVIVED, "24 passed in 7.26s" (the row checked that each listed
  file is copied, not that nothing else is).
- Row strengthened: the copied set must equal P16_FILES. Fault again: RED "2 failed, 22 passed in 7.22s".
  Undone: "26 passed in 10.34s".
- docs_check: PASS lines; status_check --strict-handoff: "OK: 147 status files, 719 ledger rows ...".

## For lane L
g_files: u32 magic 0x454C4946, frame, built, reads, save_result; char a[16], b[16] (zero filled).
`reads` = file reads that worked: 2 after the start, +1 per A press (b.txt). save_result = first failing result code, else 0.

## Unproven
The app has not booted: romfsInit, the save format/write/commit and the screen are lane L's. The PC build was not tried (packs are copied from here).

## Text for the docs (main session)
- docs/map/runners.md:88: `--p16-apps DIR` now takes eight files (also testapp-files.cia and .elf); add `make testapp-files`
  (needs devkitARM and makerom: LAZ_MAKEROM, else on PATH).
- USING: nothing needed beyond testapp-files/README.md.
