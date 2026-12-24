# Lane L3 (freeze and keys), phase 20, laz-2000

Verdict: steps 3.1 and 3.2 done; row U10 and U5 green. Not proven end to end: `Emulator.run` with a freeze needs L1's `_split.run`.

## Commits (branch p20-l3, not pushed)
- 127190ac laz-2000: step 3.1, press, release and keys
- f38f97b9 laz-2000: step 3.2, freeze and unfreeze
- 6515aaaf laz-2000: shorter docstring line in freeze
Files: python/libazahar/_freeze.py, tests/python/test_p20_freeze.py (both new; nothing else touched).

## Tests
- test_p20_freeze.py + test_p20_gate.py (U10, U5): "3 passed in 3.66s", and the same 3 passed again on the last commit
- At 3.1: "1 passed in 0.37s"; at 3.2: "2 passed in 0.26s"
- No older fast test names `_freeze`. Full suite not run. No emulator boot.
- docs_check: PASS, rc=0. status_check --strict-handoff: "OK: 147 status files, 698 ledger rows each claimed once..."

## Planted faults (all RED, all undone, then green: "3 passed")
- 3.1 release("A") clears the whole mask: "assert <Buttons: 0> == <Buttons.DUP|L: 576>", "1 failed, 1 passed"
- 3.2 write also when a frame is open (before_part): "Left contains one more item: (1048576, b'\x07\x00\x00\x00')", "1 failed, 1 passed"
- 3.2, the same at the call (freeze ignores the open frame): "Left contains one more item: (1048576, b'\xff\xff')", "1 failed, 1 passed"

## Unproven
- Real core: the write, that it trips no watchpoint, the per-frame order inside a split run (V2, lane LV; V1/U4, lane L1).
- L1 must give a run with a freeze a cut at every frame (Freezer.next_cut = frame + 1) and call before_part with is_open.
- NeedsLazpyCore on a stock core: comes from the first write (or read) itself, no test.

## Choices not spelled out in the plan
- An int value may be signed or unsigned for its size (the rule of Memory.search); `size` is ignored for bytes; bytearray is taken as bytes.
- The Hook of a replaced freeze removes nothing. A replaced word keeps its old place in the write order (matters only for overlapping ranges).
- `unfreeze()` with nothing frozen does nothing.
- Freezer is attached only while a word is frozen, and before the first write, so a Wireless copy is refused with nothing written.

## Main session
- docs/storage/in-use.tsv needs a row for this report file (outside the lane's files).

## Text for the docs (USING 12i, freeze and keys)
- `emu.press("A+B")`, `emu.release("A")`, `emu.release()` (all buttons; touch, pads and motion stay), `emu.keys`. Key names, any case: A B X Y L R ZL ZR START SELECT UP DOWN LEFT RIGHT, and HOME with `home=True`.
- `emu.freeze("g_word+4", 100, size=4)` returns a handle with `.remove()` (also a context manager); `emu.unfreeze(target)` or `emu.unfreeze()`. The value is an int of 1, 2, 4 or 8 bytes (signed or unsigned) or bytes. Needs our core.
- Freeze is per frame, not per instruction: it is written when you call it and before every frame, so the app can change it and read its own change within a frame; after a run, memory shows what the app wrote last.
- An unmapped address raises GuestMemoryError at the call. If it is unmapped later (after a reset), the write waits until it is mapped again. Freezes survive load_state and reset.
- While a debug stop has a frame open nothing is written; the next run finishes that frame first.
- A freeze on code may have no effect. Our write does not trip a watchpoint; the app's own store to that address still does.
