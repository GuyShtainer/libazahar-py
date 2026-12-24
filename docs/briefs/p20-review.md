# laz-2000: fresh adversarial review of the phase 20 plan (read-only)
Standing rules: `docs/map/rules.md`. Read `docs/plans/phase-20.md` (rev 1), its report `docs/reviews/p20-plan-report.md`, its brief `docs/briefs/p20-plan.md`, and `docs/plans/roadmap-2.md`
sections 1, 2, 3 and the entries of phases 20, 21, 22 and 26. Then read the real code each step calls: `python/libazahar/`, `host/`, the named core patches and `tests/python/`.
Read only: change nothing but your report. No builds, no emulator, nothing on the PC, no agents. Phase 19 has timing runs coming on this Mac, so run nothing heavy; a pure Python snippet of a few seconds is fine.
Ask: which step fails, or passes and proves nothing? In particular:
1. Every anchor, signature and file:line against today's code. `memory.py` changed in 6dc8d0bb; `emulator.py` did not.
2. The splitter (section 2). Walk one run of 300 frames through it by hand with shots, inputs, watch, a stop text, camera and NFC events, audio, `exact_inputs`, `wall_limit` and a frame left open. Is each merge
   rule right against `host/run.c`, `host/mem.c`, `host/match.c`, `host/guestdev.c`? Which `RunResult` field is missing from the table? Does the Python stop-text search give the host's answer in every case?
3. The frozen interface: can phase 21 (rewind with an input journal) and phase 22 (a GDB server that stops a run) really be built on `Cutter`, `Part` and `request_stop` without changing them?
   Name the missing hook if not. This is the costliest thing to get wrong.
4. Callbacks: the table of odd cases. What happens with an exception inside `on_stop`, two hooks at one cut, a save inside a callback while a recording runs, Ctrl-C in a callback, `close()` twice?
5. Freeze: is it right that our write does not trip a watchpoint? Read patches 0001 and 0020 and say what you see. What about a frozen word in memory the app's code cache or GPU reads?
6. Recording: deadlocks between the writer thread, ffmpeg's stderr and `close()`; leftovers after a kill on Windows; is the 32-frame queue bound real; do picture and sound stay the same length?
7. Each planted fault: does it really turn its test red? Can row 1 pass on a broken splitter? Is row 2's 3 % rule tighter than the noise, and can it run as written against the v1.6.0 tree?
8. Lanes: does any file appear in two lanes at once (L1 and L4 both edit `emulator.py`)? Is S0 small enough? Is anything waiting that could run now? Guy wants phases side by side.
9. Size: name each test that could be cut without losing a proof, and any missing one. Is any public call more than a user needs?
10. Docs and privacy: nothing private or local (paths, other projects' names) in the tracked files.
Write `docs/reviews/p20-review.md` (main checkout, leave it uncommitted): findings BLOCKER / SHOULD / NIT, each with file:line and the exact change to the plan.
Reply in about 15 lines: go, go with changes or stop; one line per finding.
