# Lane p23-c, first half (steps 1 and 2: `read_tree`, `build`, row C1) — done

Branch `p23-c` (worktree `.claude/worktrees/p23-c`), from a37eec92:
- dec143a7 feat: read the RomFS of a 3DS app (step 1)
- 9c248df3 feat: build a RomFS with replaced and added files (step 2 and test C1)
Files: `python/libazahar/_romfs.py`, `tests/python/test_p23_romfs.py`. Nothing else touched.

## Tests
`PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs -m "not slow" tests/python/test_p23_romfs.py`
-> `2 passed` (under 1 s).
`docs_check.py`: PASS lines; `status_check.py --strict-handoff`: `OK: 147 status files, ...`.

## Planted faults (both undone, row green again: `2 passed`)
1. Hash over UTF-8 bytes: RED, `{'data/café.bin': None} != {'data/café.bin': b'accent'}`, `1 failed, 1 passed`.
2. No visited set: RED, `1 failed, 1 passed`. It is RED by the error text only: without the set the walk still
   ends, at the "overlaps another entry" check, so the row asks for "linked twice". The test also runs the reader
   in a thread with a 10 s limit, so a reader that did loop would fail and not hang.

## Unproven (no row in the plan asks; not committed tests)
- Name clashes, file/folder clashes, bad keys, a repeated key, a non-regular file, rebuild with no files giving equal
  bytes: seen once in a scratch script, all behaved. Row C2 covers the case clash through `prepare`.
- "shorter or longer at the copy is an error" (file changes size during the copy): code only, never run.
- Name limits of the reader (path over 4096 characters, a table over 64 MiB): code only. Both limits are mine, not
  the plan's.
- Windows: not run here.
- The core has not read our block yet (lane L, V1).

## What step 3 and 4 need (and what the wiring / lane L should know)
- Lanes A and B merged into `p23`, then I merge `p23` into `p23-c`.
- From A: `_patch.apply_patch`, `PatchError`, `MAX_BYTES`; `tests/python/p23_patches.make_bps`.
- From B: `_ncch.check_plain`, `encrypted_error`, `Ncch` (`title_id`, `romfs()`, `code()`, `write`), `Cia`
  (`write_program`); the signatures of `p23_files.make_ncch` / `make_cia` (from B's report); how a non-NCCH kind
  (`.3ds` = NCSD, `.3dsx`, `.elf`) is told apart, if B exposes a helper.
- `_romfs` as built: `build` takes keys "dir/name" relative to `romfs/`, normalises them to NFC itself, follows
  symlinks (so `prepare` must refuse them), lets `OSError` through (prepare wraps it in `HostError`), and may leave
  `out` half written (prepare removes it). `out` must not be the base or a source file.
- A damaged base raises `_romfs.RomfsDamaged(ArgumentError)` with `.what`; its text names the file that was read,
  which in `prepare` may be our `.part` copy. `prepare` will re-raise it naming the user's file.

## Text for the docs
- A replaced file under `romfs/` must use the app's own spelling: a name that differs only in case or accent
  encoding is refused. New names are stored in composed (NFC) form.
