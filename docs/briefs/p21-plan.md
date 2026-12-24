# laz-2100: write the plan of phase 21, rewind (main checkout, no worktree, no commit)

Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Python rules: `~/.claude/python-golden-rules.md`.
The phase: its entry in section 4 of `docs/plans/roadmap-2.md`, with the sections that entry names, and the review's findings on rewind in
`docs/reviews/roadmap-2-review.md`. You are the planner. Build nothing, run no emulator, commit nothing, start no agents.
Read the code on branch `p20` (worktree `.claude/worktrees/p20`), not on main: `_split.py`, `_hooks.py`, `_freeze.py`, `_record.py`, and in `emulator.py`
`run`, `save_state`, `load_state`, the in-memory state pair and the input handling. Phase 20 is being reviewed now: name what you rely on in it.

## What is measured (use it, do not measure again)
- `docs/research/phase-19-measurements.md`, M1 and the scene test: saving a state did not change the run, on the Mac and on the PC (test app, three scenes and one).
- `docs/status/lazpy/1-in-progress/1904-*.md`: on the PC's SSD a big app's file save takes 0.623 s and its load 1.340 s; in memory 0.603 s and 1.319 s. The SD folder
  (28 files, 46 MB) costs about 0.03 s a copy on the SSD and 0.6 to 5 s on a USB disk. The small test app: 4 to 46 ms a save.
- Your plan settles that item: say how rewind carries the SD folder, what it does on a slow disk, and which kind of state it keeps.

## Write `docs/plans/phase-21.md`, at most 180 lines
1. The public calls: exact signatures, defaults, errors, and the odd cases. At least: an exception or a stop in the middle of a run; `back()` inside a callback;
   freeze, recording, breakpoints and GDB with rewind on; a script that loads a state, resets or changes the app by itself; pokes, cheats and register writes in the
   window; touch, circle pad, motion, microphone, camera and NFC input; the clock; SD files the host script writes between runs; a wireless link; a disk that
   fills; close; a replay that does not match the first pass (how it is noticed, what the user is told).
2. The journal of inputs and pokes, and the ring: what is in each, their limits, and how they hang on the splitter without a second run loop.
   Challenge the roadmap's API where the code or the measurements say otherwise; say what you changed and why.
3. Steps with file:line anchors (method names too: line numbers will move), small enough for a cheap agent (about 100 calls a lane), each with its test and the
   planted fault that turns it red.
4. Lanes: files each may touch, the shared files the main session wires, what must wait for phase 20 on main. Phases 22 and 23 are built at the same time: phase
   22 owns `_code.py`, `_lines.py`, `_disasm.py`, `_unwind.py`, `_gdb*.py`; `docs/plans/phase-23.md` lists phase 23's files.
5. Test plan. Guy's rule (2026-12-24): each test is necessary, the set is minimal, and each starts from the quickest state. Per behaviour one line: the exact
   input (existing test apps, fixtures and saved states first), the tool that checks it, what a pass looks like. One input per code path. Count the emulator boots
   and say why each is needed. Then one short paragraph: too narrow, overkill, too edge-heavy?
6. Docs to change, the gates on the Mac and the PC, hours with their basis, risks, choices Guy may want to flip.

## Hand-back
The build briefs are written only after the review, with the one revision. Report to `/tmp/libazahar-py-p21-plan-report.md`: what you checked and how, what you
could not check. No local path, game name or other project's name in a tracked file. Run `python3 -I tools/docs_check.py` and `python3 -I tools/map_check.py`.
Reply in about 15 lines: lanes and order, open points, choices for Guy, the paths.
