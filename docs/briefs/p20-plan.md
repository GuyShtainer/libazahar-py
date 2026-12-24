# laz-2000: write the plan of phase 20, everyday scripting (main checkout, no worktree, no commit)

Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Python rules: `~/.claude/python-golden-rules.md`.
The phase: its entry in section 4 of `docs/plans/roadmap-2.md`, with sections 2, 3.1 (callbacks and the merge rules) and 3.2 (video). The review's findings 5 and 18:
`docs/reviews/roadmap-2-review.md`. You are the planner. Build nothing, run no emulator, commit nothing, start no agents.
Phase 19 (measuring) is planned at the same time by another agent. Only one of its answers touches this phase: the cost of a picture per frame decides whether
video takes every frame or every second one. Plan both branches in one line and go on.

## Write `docs/plans/phase-20.md`, at most 200 lines
1. The public calls, each with its exact signature, defaults, errors and what it does in the odd cases (exception in a callback, a run that stops early, a run
   started inside a callback, breakpoints with freeze, close during recording, no ffmpeg, a slow or dead ffmpeg).
2. The batch splitter: where it sits in the code (file and line), its merge rules, and the interface phases 21 (rewind) and 22 (GDB) will call.
   It is the first lane, so name its interface exactly enough that the other lanes can be written against it.
3. Steps with file:line anchors, small enough for a cheap agent (about 100 calls a lane). Each step names its test and the planted fault that turns it red.
4. Lanes: as many independent ones as the files allow (up to 6 at once, each in its own worktree). List the files each lane may touch, the shared files the main
   session wires at the merge, and which files phase 22's disassembly and call stack (new modules, built at the same time) must leave alone.
5. Test plan: each behaviour in one line, its exact input (from the test apps and fixtures that exist, or how to make it), the tool that checks it, what a pass
   looks like. Then one short paragraph on size: too narrow, overkill, too edge-heavy? One input per code path.
6. Docs to change (USING.md, STATUS.md, CHANGELOG), the gate commands on the Mac and the Windows PC, hours with their basis, risks, choices Guy may want to flip.

## Hand-back
Report to `/tmp/libazahar-py-p20-plan-report.md`: what you checked and how, what you could not check. Run `python3 -I tools/map_check.py`.
Reply in about 15 lines: lanes and order, open points, choices for Guy, the paths.
