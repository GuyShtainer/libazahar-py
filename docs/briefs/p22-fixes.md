# laz-2200: the fixes of phase 22's as-built review (lanes X1 and X2)
Standing rules: the "All lanes" section of `docs/briefs/p22-lanes.md`, all of it. **The findings, with the exact change for each, are in
`docs/reviews/p22-asbuilt-review.md`; its text wins over this page.** Read only the findings your lane names. All are accepted.
Worktree and branch: `.claude/worktrees/p22-<lane>`, `p22-<lane>`, from `p22`. Commit trailer `Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>`.
No emulator, no build, nothing on the PC. If a change turns out wrong or impossible, stop and report. The two lanes share no file; `test_p22_live.py` belongs to neither.
Python for the runs: `MAIN/runs/p22/venv/bin/python` (it has capstone).

## X1: reading damaged and packed ELF files (about 60 calls)
**Files:** `python/libazahar/_unwind.py`, `_lines.py`, `_code.py`, `tests/python/test_p22_unwind.py`, `test_p22_lines.py`, `test_p22_code.py`, `test_p22_disasm.py`.
**Findings:** S2, S3, S4, S7, and the two trims in `test_p22_unwind.py` and `test_p22_code.py`.
- S2: bound the unpacked size by the size the section header states, and refuse a stated size over 256 MB with the same `ArgumentError`, before unpacking.
- S7: the comparison costs one `read` per walked frame at most. A read that fails there marks the frames guessed, as differing bytes do.
**Tests, few and small:** a copy of the test app's ELF made with `objcopy --compress-debug-sections` gives the same frames as the plain one; a damaged unit loses only its own lines; a CIE whose program advances is refused; the two large inputs of S4 end quickly and small (assert on the result or the error, not on the clock); guest code that differs from the ELF gives guessed frames.
**Planted faults:** the section flags ignored; a damaged unit raises; the CIE's advance accepted; the byte comparison removed.
**Report also:** one sentence each for the guide's section 12k on S7 and N10.

## X2: the GDB server's edges, the guide (about 70 calls)
**Files:** `python/libazahar/_gdb.py`, `emulator.py` (the docstring S6 names, nothing else), `tests/python/test_p22_gdb.py`, `tests/data/allowed-skips/fast.txt`, `docs/USING.md` (sections 12k and 12l only).
**Findings:** S1, S5, S6, S8, S9, N1 to N9, and the trim of `test_every_end`.
- N3 and S9 (a), (b): use the real attribute and error names of `_client.py` and `errors.py`; read them, do not guess.
- N8: use the check that other times go through (`_seconds` in `emulator.py`, imported inside the function if a cycle would come).
- N10 and S7 each add one line to 12k: "The ELF must be the one of this build: frames whose code differs from it are marked guessed." and "Unwind rules of CIE versions 3 and 4 (clang, Rust) are not read; the function's first instructions are used instead."
**Planted faults:** the four of S9 (one per new test), and N3's `dead` set always.
**Gate also:** `python3 -I tools/docs_check.py`.
