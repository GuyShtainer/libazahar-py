# Lane p22-B (the call stack), laz-2200

Branch p22-b, worktree .claude/worktrees/p22-b. Files: python/libazahar/_unwind.py, tests/python/test_p22_unwind.py. Nothing else touched. No emulator, no make, no push.

## Commits
- 5aae6398 feat: read the unwind rules of .debug_frame for the call stack (laz-2200)
- b12daddb feat: read a function's prologue along its branches, for functions without rules (laz-2200)
- 2786c747 feat: walk a thread's call stack over an ELF, ending where it cannot tell (laz-2200)
- 6e4ce97a feat: scan the stack without an ELF, and rows for where a walk ends (laz-2200)
Each was run at its own state: 1, 7, 7, 8 passed.

## Test lines
    PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs -s -m "not slow" tests/python/test_p22_unwind.py
    CFI rows compared: 1312
    return addresses with rules: 1350, guessed: 22, not equal or without an answer: {'archive_rename': 11}
    8 passed in 6.35s
The plan's measurement said 1,317 return addresses, 22 guessed, 11 failing in archive_rename. My count is 1,350 (not explained; probably a different set of call sites). Failing and guessed counts agree. Without an FDE (a throw-away probe, not a row): 356 sure, 98 guessed (the plan: 343 and 98), 2 without an answer, both in initSystem (it stores lr in a global, so ending there is right).
tools/docs_check.py exit 0. tools/status_check.py --strict-handoff: OK (147 files, 712 rows).

## Planted faults (each applied to the committed file, run, undone with git checkout)
| fault | RED | undone |
|---|---|---|
| restore_state without the CFA | 3 failed, 5 passed; `AssertionError: 167 of 1312` | 8 passed |
| straight line from start to pc | 7 failed, 1 passed (all five early exits, `assert (8, 4, True) == (0, None, True)`, the CFI judge, the made stack) | 8 passed |
| ignore sub sp | 2 failed, 6 passed (CFI judge, made stack) | 8 passed |
| follows_call always true | 1 failed, 7 passed (made stack) | 8 passed |
| scan keeps every word into code | 1 failed, 7 passed (made stack) | 8 passed |

Extra, not a row: a walk from every second address of .text over a random stack (67,590 walks, 2.2 ms each on average) and 300 walks with a damaged .debug_frame raised nothing.

## For the wiring
- `walk(read, regs, code, lines, limit) -> tuple of Frame`. `Frame` is defined in `_unwind.py` (export it from there).
- `walk` itself raises only what `read` raises other than GuestMemoryError, and what `lines.at` raises (a damaged line table). `limit` below 1 still returns frame 0; if the public call should refuse it, the wiring checks it.
- With an ELF, code (prologues, the call check) comes from the ELF's .text; only the stack is read from the guest. Without an ELF, code pages of 4 KB are read from the guest.

## Choices to check (my reading where the plan was silent or open)
1. "guessed from the jump-table frame on": the _svfprintf_r frame itself is not guessed (its pc was found surely); every frame found by or after its jump-table read is.
2. function_at is None and no FDE: in the first frame, lr gives one frame, guessed, and the walk ends (sp is unknown); in a later frame the walk ends.
3. A bl/blx or another write to lr on the path while lr is not saved: the register is no longer the return address, so that state gives no answer (the walk ends). Where another path kept it, that one is used and the frame is guessed.
4. The prologue reader also restores r4-r11 from the pushes, so that a later frame with its CFA in r11 gets the right value.
5. Without an ELF, "pc outside .text" means outside 0x00100000..0x07FFFFFF: then lr is tried first ("lr"), then the scan.
6. The CFI row treats an FDE with only nops as the entry state (readelf prints a row, we count it as no rules).

## Unproven
- No live stack: V1 (lane G2) is the first.
- A later frame whose CFA is r11 (archive_rename) is never walked. The Thumb prologue reader is run only on bp_thumb and bp_thumb_leaf.
- No row for: the "lr" answer of a first frame inside a walk, pc in code with no FUNC symbol, the sp-not-growing end.
- An FDE with rules that leaves something out (inline asm that pushes) is believed; the call check and sp growth are the only guards.
- Assembly where a second FUNC symbol splits a body: reading from the inner start assumes an empty stack there, and would say "sure".

## Text for USING (12l call stack)
`emu.backtrace(tid=None, limit=64)` gives the frames innermost first. `how` says how each frame was found: "pc", "cfi" (the ELF's unwind rules), "prologue" (the function's own code, for functions without rules), "lr", "scan" (no ELF). `guessed=True` means the reader is not sure of that frame, and every frame after it is guessed too. The list ends early instead of showing a frame the reader cannot support. Without an ELF every frame after the first is guessed, has no names, and may include old return addresses left on the stack; a caller that is still only in lr is not found.
