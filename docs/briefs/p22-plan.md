# laz-2200: write the plan of phase 22, debugging tools (main checkout, no worktree, no commit)

Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Python rules: `~/.claude/python-golden-rules.md`.
The phase: its entry in section 4 of `docs/plans/roadmap-2.md`, with sections 2, 3.4 (call stack), 3.5 (GDB) and 3.6 (disassembler). You are the planner. Build nothing, run no emulator, commit nothing, start no agents.

## Measured already: use it, do not measure again
- `docs/research/unwind-tables.md`: which functions carry unwind data. `docs/research/gdb-packets.md`: what GDB 14.1 asks for and how it reacts. Item 2200's notes (`docs/status/lazpy/1-in-progress/`).
- A code write (2026-12-24, Mac and PC, same answer): the new instruction reads back at once but is used only after a breakpoint was added and removed, also on another function. Not known: whether the add or the remove does it.
  Script and report: `tests/p19_codewrite.py` (a one-off: this phase turns it into a test or deletes it), `docs/reviews/p19-w-report.md`.
- Our watch hook fires after the load or store, while GDB on ARM expects the stop before it and steps once. Decide: accept and document it, or hide the step in the server.
- The batch splitter is final and is being built now: section 2 of `docs/plans/phase-20.md` (`Cutter`, `request_stop(emu, "interrupt")`, `changed`). Write the GDB server against it. Its lanes own the files listed in section 4 there.

## Write `docs/plans/phase-22.md`, at most 200 lines
1. The public calls with exact signatures, defaults, errors and the odd cases (no ELF, no capstone, Thumb code, a frame left open, a guest that exited or crashed, several threads, a second client, a client that vanishes, detach, kill,
   Ctrl-C while the guest runs, the user's own breakpoints beside GDB's, rewind or freeze or a recording at the same time).
2. Steps with file:line anchors, small enough for a cheap agent (about 100 calls a lane). Each step names its test and the planted fault that turns it red.
3. Lanes. Say which can start **now**, beside phase 20, in new modules only (disassembly and the call stack are meant to), and which wait for its splitter. Name the thin methods in `emulator.py` that the main session wires at the merge.
4. Test plan by Guy's rule (2026-12-24): **each test is necessary, the set is minimal, and it starts from the quickest state.** Each behaviour in one line, its exact input from the test apps and fixtures that exist, the tool that checks it,
   what a pass looks like, the boots and frames it costs. No boot where a fake or the ELF alone shows the same. Then one short paragraph: too narrow, overkill, too edge-heavy?
5. Docs to change, gate commands on the Mac and the Windows PC, hours with their basis (`docs/hours.tsv`), risks, choices Guy may want to flip.
Mark what you checked in the code [C] and what you infer [I].

## Hand-back
Report to `/tmp/libazahar-py-p22-plan-report.md`: what you checked and how, what you could not check. Run `python3 -I tools/map_check.py`.
Reply in about 15 lines: lanes and order, what can start now, open points, choices for Guy, the paths.
