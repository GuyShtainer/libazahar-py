# Lane p23-c, second half (`prepare`, `check_other_overrides`, row C2)

## Commits (branch p23-c, after merging p23 at 7860e349)
- 0967af3d feat: refuse the core's own replaced files beside patch or mods (step 4)
- f6c99ed3 feat: make the file to boot from a patch, replaced files or a .cia (step 3)
Files: `python/libazahar/_appfile.py`, `tests/python/test_p23_appfile.py`. Tree clean. Not pushed, not merged into p23.

## Tests
`PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs -m "not slow" tests/python/test_p23_appfile.py tests/python/test_p23_romfs.py`
-> `5 passed in 0.22s`. `docs_check.py`: no line but PASS. `status_check: OK: 147 status files, 719 ledger rows each claimed once, entry file and page current`.

## Planted faults (each alone, all RED, file restored, green again)
| Fault | RED line |
|---|---|
| patch written into the user's file (row) | `assert {'app.cia': ...} == {'app.cia': ...}` (digests), `2 failed, 1 passed` |
| second `check_plain` skipped (row) | `Failed: DID NOT RAISE BootError` |
| temporary name left in a damaged text | `assert False` (text does not start with the user's file) |
| `OSError` not wrapped | `IsADirectoryError: [Errno 21]` |
| cleanup on `Exception` only (Ctrl-C) | `['stranger.txt', 'app.part'] == ['stranger.txt']` |
| size check before reading removed | the text is the patch's "damaged", not the size refusal |
| symlink check removed | `'b.txt is a symlink' in ...` fails (the next check still refuses, so RED by text) |
| names compared with case in `check_other_overrides` | `Failed: DID NOT RAISE ArgumentError` |
The faults ran just before two last small edits (next section, first two items); the tests are green after them.

## Beyond the plan's words
- An input that is a link lying in the boot folder is refused, as well as one that leads into it.
- An app named `*.part` / `*.part2` keeps its copy (the cleanup of temporaries skips the final name).
- A patch file or a mods file inside the boot folder is refused too (not only the app).
- The RomFS block is built in a `libazahar-romfs-*` temporary folder in the workdir (parent of the boot folder), not under a fourth name in the boot folder; it is removed on success and failure.
- A refusal before the boot folder is touched (bad names in mods, encrypted input) leaves an older copy from an earlier run as it is.

## For the wiring (W)
- `prepare(app, boot_dir, patch, mods)` takes `boot_dir = workdir / "libazahar-boot"`; the workdir must exist. It returns `app` itself (as a `Path`) when no copy is needed.
- Errors: `ArgumentError` (incl. `PatchError`, `RomfsDamaged` turned into a plain `ArgumentError` when it named a temporary file), the refusal `BootError` naming the user's file, `HostError` for any `OSError`, a missing app or patch included. So a missing patch file is a `HostError`, not an `ArgumentError`.
- `check_other_overrides(title_id, workdir, sd, seed)`: call it before `prepare`, after `fresh_sd` has cleared the card.

## Text for USING
`mods=` takes `romfs/<path>`, `code.bin`, `code.ips`, `code.bps` (the code files also under `exefs/`); hidden files are skipped, links and unknown names are refused. `patch=`, `mods=` and a file to patch may not lie in the workdir's `libazahar-boot/`.

## Unproven
- No boot: the core has not taken a copy made by `prepare` (lane L, V1).
- Not run on Windows. There the two symlink cases skip themselves without the right to make links; directory junctions inside `mods` are not detected as links.
- No test for: a boot folder that is a regular file, a `.3ds` with `mods=`, a patched `.cia` turned into another kind, the `*.part` app name, the link-in-boot-folder refusal, the `load/mods` and SD places of `check_other_overrides` (one loop, the seed case runs it).
- No patch or app near 1 GiB; the limit was tried by lowering it.
