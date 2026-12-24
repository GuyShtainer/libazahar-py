# p22 lane D (disassembly and lines): report

Worktree .claude/worktrees/p22-d, branch p22-d. Not pushed, nothing on main.

## Commits
- 1579e5af  _lines.py + test_p22_lines.py (step 1.1, line half of U1)
- dc15eaa9  _disasm.py + test_p22_disasm.py (step 1.2, U2)
- 03e872ec  U1 also reads a DWARF 5 table whose file names differ (needed by fault 1)

## Test lines (both files, -m "not slow")
With runs/p22/pylib on PYTHONPATH: `U1 lines: 2371 addresses, 1796 with a line` / `3 passed in 1.58s`
Without it: `SKIPPED [1] tests/python/test_p22_disasm.py:30: capstone is not installed` / `2 passed, 1 skipped in 1.58s`
docs_check exit 0; status_check --strict-handoff OK.
capstone: `capstone.__version__` is 5.0.7, the folder's dist-info says 5.0.9 (wheel).

## Planted faults (none committed)
1. v5 file indexes from 1 (`first = 1`)
   - First run SURVIVED: `1 passed in 2.82s`. All DWARF 5 tables in testapp.elf that reach .text are assembly and list
     the same name as file 0 and file 1.
   - Row strengthened (row, not fault): a 4-instruction ELF made in tmp_path by devkitARM `as -gdwarf-5` + `ld`, three
     file entries with different names, judged by addr2line.
   - RED: `ArgumentError: the ELF: damaged .debug_line: file number 0 is not in the table` / `1 failed in 1.19s`
   - Undone: `1 passed in 1.31s`
2. ignore `$d`
   - RED: `assert 'andseq r5, r2, r0, ror sp' == '.word 0x00125d70'` / `1 failed, 1 passed in 0.57s`
   - Undone: `2 passed in 1.00s`

## Checked by hand, not by a row (scratch probe)
- Text forms: `ldr r2, [pc, #0x14]  ; 0x101a6c <bp_core1+0x1c>`, `bl 0x101938 <bp_thumb_leaf>`,
  `b 0x11121c <svcSleepThread>`, Thumb branches the same way.
- The list ends at the end of the mapped range; a first unmapped address raises GuestMemoryError.
- All of .text disassembles (33803 items, no exception).
- 1500 randomly damaged tables: only success or ArgumentError, worst 0.55 s. First parse of the real table 0.08 s.

## For the wiring / open
1. **Path in the error.** The plan says a damaged table raises ArgumentError with the path, but `Code` keeps no path
   and `Lines(code)` is final. `_lines.py` uses `getattr(code, "path", "the ELF")`. Fix: in `_code.py`,
   `Code.__init__` add `self.path = path` (not my file). Until then the message says "the ELF".
2. **thumb= outside .text.** As the brief says, with a `code` the mode is `code.kind_at`, which answers "arm" outside
   .text, so `thumb=True` (or an odd target, or the T bit) is ignored there when an ELF is loaded. If that is not
   wanted: in `disassemble`, use `code` only for addresses inside `code.section(".text")`, else `thumb`.
3. `Instruction` lives in `libazahar/_disasm.py` (frozen dataclass): export it from there.
   `disassemble` itself checks `count` 1..4096 and clears bit 0 of `addr`; `thumb` must be passed by the caller.
4. A missing `capstone` is reported before the count check and before any read.
5. Thumb is decoded by capstone's Thumb mode, which also knows Thumb-2 and NEON forms the ARM11 does not have; on
   bytes that are not real Thumb code it can print one of those instead of `.short`.
6. `file` is the table's directory joined with the name, so it can be relative (`testapp/source/hooks.c`) and it holds
   the build machine's paths for libraries.
7. Storage map: this report is a new /tmp/libazahar-py-* file and needs its row (docs/ is not the lane's).

## Unproven
- No live guest memory (patched code is shown on a fake read only); G2's V1 covers the first instruction at the pc.
- DWARF 2 and 4 tables: none in the app, so not exercised. DWARF 64-bit is refused.
- Windows: not run (pure Python).

## Text for the docs
USING, disassembly: "`emu.disasm(target=None, count=10, thumb=None)` reads the guest's memory, so patched code shows as
patched. It needs `pip install libazahar-py[disasm]`. With an ELF, ARM, Thumb and literal data are told apart by the
ELF's marks, and branch and literal targets are named. The list is shorter than `count` where mapped memory ends."
pyproject: extra `disasm = ["capstone>=5"]`.
