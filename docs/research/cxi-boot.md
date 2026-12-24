# Does our core boot an unencrypted .cxi? Yes (measured 2026-12-24)
Row M4 of `docs/plans/phase-19.md`. Mac, published core lazpy.5 (sha256 0451569ebd73), `build/testapp.elf` packed by makerom v0.19.0 with the template's
`app.rsf` and the flags in the plan (no icon needed).
- [M] The `.cxi` boots. With `draw=3d ready_at=600` it reaches the app's frame 600 after the same number of host frames as the `.3dsx`; the pictures of app
  frames 600 to 604 are identical (both screens), and all 604 log rows agree in `f`, `k`, `tx`, `ty`. No key was pressed, so input is not proven by this.
- [M] `python -m libazahar info` says `ncch` and gives the title id and product code; the no-encryption bit (byte 0x18F, 0x04) is set.
- [M] The `.cia` made from the same ELF is refused: `BootError: Failed to obtain loader for the specified ROM.`, no crash. `info` says `cia` with empty fields.
- Later the same day (phase 23, lane L): a rebuilt copy of a `.cia`'s program, compressed code and a RomFS, boots on the Mac and on the Windows PC (`docs/reviews/p23-l-report.md`).
- Not tried: `APP_SYSTEM_MODE_EXT=Legacy` (not needed, the first pack ran).
So `.cxi` and `mods=` can stay in phase 23, and a `.cia` has to be unpacked to its `.cxi` first.
- [M] 2026-12-24, second check with something drawn: with `draw=3d`, 5 of 5 pictures of the `.cxi` equal the `.3dsx`; with a planted `draw=2d` none does. On the command line a `.cia` ends with exit code 3.
