# laz-2200: fresh adversarial review of the phase 22 plan (read-only)
Standing rules: `docs/map/rules.md`. Read `docs/plans/phase-22.md` (Rev 1), its report `docs/reviews/p22-plan-report.md`, `docs/plans/roadmap-2.md` sections 1, 3.4, 3.5 and phase 22, `docs/research/unwind-tables.md`,
`docs/reviews/p19-w-report.md` (a written instruction counts only after a breakpoint is added and removed), and the phase 20 base on branch `p20` (`git show p20:python/libazahar/_split.py`). Then read the real code each step calls.
Read only: change nothing but your report, no builds, no emulator, nothing on the PC, no agents.
Ask: which step fails, or passes and proves nothing? In particular:
1. Each signature, command and file:line against today's code and against branch `p20`. Does anything clash with phase 20's splitter, hooks or freeze?
2. The GDB protocol: are the packets, the register layout, stops, `stepi` over `svc`, threads, watch stops, Ctrl-C and detach right for the GDB that devkitARM ships? What does a real GDB send that the plan does not answer?
3. The call stack: can the prologue reader return a confident wrong frame? Is a guessed frame marked as one? Does each claim about newlib stand on a measurement?
4. Safety: the GDB port. Who can connect, on which address, and what does a bad client do to the session?
5. Each pass rule: can it pass on a broken feature? Does each planted fault really turn its row red?
6. Size: Guy's rule is that each test is necessary, the set minimal, and each starts from the quickest state. Name every test to cut and any missing one.
7. Lanes: do two lanes touch one file? Which can start now, beside phase 20?
8. The open points of section 6: settle what the code can settle.
Write `docs/reviews/p22-review.md` (main checkout, leave it uncommitted): findings BLOCKER / SHOULD / NIT, each with file:line and the exact change to the plan.
Reply in about 15 lines: go, go with changes or stop; one line per finding.
