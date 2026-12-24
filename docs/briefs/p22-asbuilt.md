# laz-2200: as-built review of phase 22, the debugging tools (read-only)
Standing rules: `docs/map/rules.md`. The change: `git diff p20...p22` (disassembly, call stack, code map, GDB server, the wiring in `emulator.py`, USING 12k and 12l). Plan: `docs/plans/phase-22.md` (rev 2);
lane reports `docs/reviews/p22-*-report.md`. Lane G2 (the live rows) is still running in `.claude/worktrees/p22-g2`: leave its files alone and do not review them.
Read only: change nothing but your report. No build, no emulator, nothing on the PC, no agents, never the whole test suite. Short Python snippets against the code are welcome: a fault you reproduce is worth more than one you suspect.
A copy to run snippets in: `.claude/worktrees/p22`, with `PYTHONPATH=<it>/python` and `runs/p22/venv/bin/python` (it has capstone). Leave no files there.
Ask: what does a user hit, and what claims more than it does? In particular:
1. **The GDB server.** Real GDB traffic: split and joined packets, a retransmit, Ctrl-C while running, a client that vanishes, a second client, detach against kill, a host that dies or times out while a request is open. Is the socket open to other machines? Does the program always come back, with its breakpoints as they were before the session?
2. **The call stack.** Does any frame come back as certain when it was guessed? Damaged stacks, loops, addresses outside the code, Thumb against ARM, a leaf stopped in its first instruction. Is a wrong file or line possible?
3. **The disassembly.** Thumb and ARM chosen right, data inside code, the end of a mapped area, the message when capstone is missing.
4. **Files from outside** (an ELF with damaged tables): endless loops, huge memory, a bare exception of another library.
5. **Together with phase 20:** callbacks, freezing, recording and a debug session at once; a callback that calls `backtrace`; `close()` with a server open.
6. **The docs** against the code: every name, default and error text in 12k and 12l.
7. **The tests:** which could pass with the feature broken, and which can go, by Guy's rule that each test is necessary and the set minimal?
Report: `docs/reviews/p22-asbuilt-review.md`, at most 150 lines: verdict (merge, merge with fixes, do not merge), then BLOCKER, SHOULD, NIT, each with file:line, how it fails, the exact change, and whether you reproduced it; then what you checked and found right.
Public repo: no home paths, no other project's name. Hand back in about 15 lines.
