# laz-1900: fresh adversarial review of the phase 19 plan (read-only)
Standing rules: `docs/map/rules.md`. Read `docs/plans/phase-19.md` (Rev 0), its report `docs/reviews/p19-plan-report.md`, `docs/plans/roadmap-2.md` sections 1, 3 and 4 (phases 19 to 25),
`docs/research/unwind-tables.md`, and the git-ignored `runs/p19/private.md` and `runs/p19/side-test-plan.md`. Then read the real code each step calls.
Read only: change nothing but your report, no builds, no emulator, nothing on the PC, no agents.
New since the draft: laz-1901 (6dc8d0bb) made `memory.domains()` list the linear heap at 0x30000000. Check M2 and every use of regions against it.
Ask: which step fails, or passes and proves nothing? In particular:
1. Each command, flag, signature and file:line against today's code. Would each script run as written, on both machines (macOS zsh, Windows PowerShell)?
2. Each pass rule: can it pass on a broken feature or fail on a good one? Does each planted fault really turn its script red? Is M2's "vram and linear may differ" rule a hole that hides the
   very difference rewind needs to know? What about the emulated SD folder and time during a save?
3. M6: is the instruction, the core and the block-cache reasoning right? Does removing a breakpoint clear every core's cache (patch 0020)?
4. Timing: is "a loaded pass is a pass" safe for M1 and M3, and are the limits the ones the roadmap needs?
5. Lanes: do two lanes touch one file? Is anything waited for that could run now? Guy wants phases side by side: which lanes truly need the machine alone?
6. Size: name every test that could be cut without losing an answer, and any missing one.
7. The private side test plan: can its steps prove presses, touch, sound, saves and the bottom screen? Is it safe for the owner's files? Write these findings ONLY to `runs/p19/side-test-review.md`.
   The tracked report may say only "a private side test, details kept outside the repo".
Write `docs/reviews/p19-review.md` (main checkout, leave it uncommitted): findings BLOCKER / SHOULD / NIT, each with file:line and the exact change to the plan.
Reply in about 15 lines: go, go with changes or stop; one line per finding.
