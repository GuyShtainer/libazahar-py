# p23 lane A (patch readers): done

Branch p23-a, commit 1eb3857f (author checked: Guy Shtainer no-reply). Tree clean. Not pushed, not merged.
Files: python/libazahar/_patch.py, tests/python/p23_patches.py, tests/python/test_p23_patch.py
(under .claude/worktrees/p23-a).

## Tests
`PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs -m "not slow" tests/python/test_p23_patch.py`
-> `4 passed in 0.60s`. Rows A1 (two functions) and A2 (two functions).
tools/docs_check.py rc=0; `status_check: OK: 147 status files, 719 ledger rows each claimed once, entry file and page current`.

## Faults (each planted alone, undone by git checkout)
- A1 every "EOF" ends the file: RED `AssertionError: assert b'aXYdzzzh' == b'aXYdzzzh\x0...x00\x00\x00hi'`; undone `2 passed, 2 deselected`.
- A1 target copy without overlap: RED `PatchError: patch fix.bps is damaged (output ends after 14 of 49 bytes at byte 20)`; undone `2 passed, 2 deselected`.
- A2 cap dropped: RED `assert ('claims 1152921504606846976 bytes' in 'patch fix.bps is damaged (output ends after 0 of 1152921504606846976 bytes at byte 15)')`; undone `2 passed, 2 deselected`.
- A2 bytearray(claimed size): RED `assert 943718985 < (1 << 20)`; undone `2 passed, 2 deselected`.

## For lane C / the wiring
- `apply_patch(source, patch, name) -> bytes`; `PatchError(ArgumentError)`; `MAX_BYTES = 1 << 30`. `name` goes into the text as given ("patch fix.bps is ...").
- apply_patch refuses a patch over MAX_BYTES, but it gets bytes: "refused before it is read" (patch file AND file to patch, by size on disk) is prepare's job. apply_patch does not limit `source`.
- Memory: the output is built in a bytearray and returned as bytes, so it exists twice for a moment (up to about 2 GiB at the 1 GiB limit).
- Helpers (tests/python/p23_patches.py):
  - `make_ips(records, cut=None)`: records `(offset, data)` or `(offset, (count, value))`; cut = truncation length.
  - `make_bps(source, target, actions, claimed=None)`: actions `("source_read", n)`, `("target_read", data)`, `("source_copy", offset, n)`, `("target_copy", offset, n)`, offsets absolute; not checked.
  - `bps_edits(source, {offset: bytes})`: equal-length edits.

## Unproven
- Nothing was applied from a patch made by another tool; the readers are judged by hand-typed bytes only.
- No patch or source near 1 GiB.

## Text for the docs (USING)
`patch=` takes one IPS or BPS file, known by its first bytes. An IPS has no checksum: one made for another file, or damaged inside a record, is not noticed. BPS is recommended: it checks the patch, the file it is applied to and the result. A patch file over 1 GiB, or a BPS claiming more than 1 GiB of output, is refused.
