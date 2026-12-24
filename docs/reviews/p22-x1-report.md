# Lane p22-X1 (laz-2200): damaged and packed ELF files

Verdict: S2, S3, S4, S7 and both test trims done on branch p22-x1, not pushed. No emulator, no make, nothing on the PC.

## Commits
- 7d4399fc fix: compressed debug sections (size bound), damaged line unit, names joined at the lookup (S2, S4 b)
- 8929a056 fix: CIE run once, ULEB limit, guest code against the ELF (S3, S4 a, S7; trim in test_p22_unwind.py)
- ce5944d2 test: trim test_kind_at_tells_data_arm_and_thumb

## Test lines, word for word
- test_p22_unwind, _lines, _code, _disasm (run.sh, -m "not slow"): `16 passed in 12.35s`
- extra check, not asked: test_p22_api, test_p22_gdb: `23 passed in 1.39s`
- docs_check.py: exit 0; status_check.py --strict-handoff: `status_check: OK: 147 status files, 712 ledger rows each claimed once, entry file and page current`

## Planted faults (all undone; tree clean)
| fault | planted | undone |
|---|---|---|
| section flags ignored | RED `1 failed, 15 deselected` (ArgumentError, damaged .debug_line) | `1 passed, 15 deselected` |
| a damaged unit raises | RED (`_Damaged: version 255`) | `1 passed` |
| the CIE's advance accepted | RED (rule (13, 8, {}) instead of None) | `1 passed` |
| byte comparison removed | RED (`all(...)` False) | `1 passed` |
| extra: FDE end unchecked | RED | `1 passed` |
| extra: ULEB limit removed | RED ('cut .debug_frame entry', not 'too long') | `1 passed` |
| extra: 256 MB bound removed | RED | `1 passed` |
| extra: names joined while parsing | RED (`assert 160937417 < 10000000`) | `1 passed` |
(A first try of the last one failed on a changed result, not on memory; it was replaced by the exact old behaviour.)

## Where the code differs from the review's wording
- S2: compressed sections are unpacked in `Code.section()` at first use (then kept), not in `_load_sections`, so a file
  with many compressed sections costs nothing for the ones nobody reads. A stream that does not give exactly the
  stated size is refused too.
- S7: compared word = the one at the lookup address (pc for the first frame, the call, pc-1, for the others),
  one read per walked frame at most. A difference or a failed read anywhere marks every frame, the first too.
  Only those words are compared: a build that differs elsewhere only is not noticed.
- Tests: the compressed test also patches the stated size to 256 MB + 1 and expects the refusal (no other row had it).
  test_p22_disasm.py needed no change.

## Open items (read from the code, not reproduced)
- S4's kind, one case left: a DWARF 5 entry given as an offset into .debug_line_str / .debug_str gets its own decoded
  copy, so many entries that point at one very long string still grow with the product. A length cap on those names
  in `_Reader.string()` would bound it; not in the findings, not changed.
- GNU-style `zlib-gnu` compression (`.zdebug_*` sections, no flag) is not read: no rules and no lines, silently.
- docs/storage/in-use.tsv has no row for /tmp/libazahar-py-p22-x1-report.md (rule 10); docs are not this lane's.
  runs/p22/x1/ was not used. Skip lists need no change for the new tests (they are under the same `file::*` rows).

## For the guide, section 12k (lane X2 / wiring)
- S7: "The ELF must be the one of this build: frames whose code differs from it are marked guessed."
  Closer to the code: "... where the code at any frame differs from it, every frame is marked guessed."
- N10: "Unwind rules of CIE versions 3 and 4 (clang, Rust) are not read; the function's first instructions are used instead."
