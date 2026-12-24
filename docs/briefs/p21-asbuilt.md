# laz-2100: as-built review of phase 21, rewind (read-only)
Starts when lane L's live rows are merged into `p21` and an opus slot is free. Standing rules: `docs/map/rules.md`.
The change: `git diff p20...p21 -- python tests tools` (journal and ring `_journal.py`, engine `_rewind.py`, hooks, wiring in `emulator.py`, the live rows, `tools/rewind_cost.py`), and the rewind section of USING (12k on this branch, 12n after the join).
Plan: `docs/plans/phase-21.md` (rev 2); its review `docs/reviews/p21-review.md`; lane reports `docs/reviews/p21-*-report.md`, lane L's figures among them.
Read only: change nothing but your report. No build, no emulator, nothing on the PC, no agents, never the whole test suite. Short Python snippets with the fake host of `tests/python/test_p21_rewind.py` are welcome: a fault you reproduce is worth more than one you suspect.
A copy to run snippets in: `.claude/worktrees/p21`, with `PYTHONPATH=<it>/python:<it>/tests/python` and `python3`. Leave no files there.
Ask: what does a user hit, and what claims more than it does? In particular:
1. **Landing on the wrong frame or the wrong content.** `back()` across a point's edge, twice in a row, to frame 0, to a frame that was cut, after a run stopped by a crash, a timeout, a hook, a breakpoint, a refused batch.
2. **What the replay needs and the journal may lack:** every way input reaches the guest (held keys, touch, circle, motion, cheats, memory pokes and freezes, text, HOME, camera, tags, microphone, wireless), and calls outside a run between two frames. Which are journalled, which refuse, which slip through without a word?
3. **The SD card.** A point carries it or the mode says it does not: files made, changed and deleted after the point; an open file; links; the folder listing after a jump; the user's own files in that folder.
4. **Limits.** Size and count of points, the disk full halfway through a point, a point whose save failed, the oldest point dropped while it is needed, memory growth of the journal over 100,000 frames, what `close()`, a killed run and a second emulator on one workdir leave behind.
5. **Everything else that holds state in Python** and must follow the jump: frame counters, hooks and `on_*` callbacks (do they fire again during a replay?), a running recording, sound capture, watch tables, `recorded_inputs()`, symbols, `reset()`, a state loaded by hand after a rewind point.
6. **Features that must refuse each other:** GDB server, wireless groups, live sessions, `mic=`. Is each refusal there, before anything has happened, with a text that says what to do? The refusal with GDB is written at the join with `p22`: name its exact place.
7. **The docs** against the code: names, defaults, error texts, cost figures (each with its machine), `STATUS.md`, `docs/release-notes/v1.7.0.md`.
8. **The tests:** plant faults in a copy outside the repo and count the ones no row catches; which rows can go, by Guy's rule that each test is necessary and the set minimal?
Report: `docs/reviews/p21-asbuilt-review.md` in the main checkout, at most 150 lines: verdict (merge, merge with fixes, do not merge), then BLOCKER, SHOULD, NIT, each with file:line, how it fails, the exact change, and whether you reproduced it; then what you checked and found right.
Public repo: no home paths, no other project's name. Hand back in about 15 lines.
