# laz-1800: write the whole-scope plan for the remaining gaps (main checkout, two new files only, no commit)

Standing rules: `docs/map/rules.md` (read first: what may never be written in this public repo). Orient with `docs/map/README.md`.
Item: `docs/status/lazpy/1-in-progress/1800-roadmap-remaining-gaps.md` (Guy's words and the list of gaps).
Also read `runs/p18/private.md`; nothing in it may be quoted or paraphrased in a tracked file.
You plan only. Build nothing, start no emulator, start no agents, change no other file, do not commit.

## Steps
1. **Recount the gaps.** `docs/research/feature-gap.md` was written 2026-12-15, before phases 11 to 16. For each row that was partial,
   missing or not possible, check today's code (`python/libazahar/`, `host/`, `core/patches/`, `docs/USING.md`, `STATUS.md`) and give
   the verdict now with a file:line. Write `docs/research/feature-gap-2.md`: closed rows as one short list, open rows as a table. Add the
   open lines of `STATUS.md` ("What does not work yet", "Known limits").
2. **Write `docs/plans/roadmap-2.md`** (aim for 250 lines at most). Every gap in the item's notes is IN. Every other open row gets one line: in
   (which phase) or out (why). Nothing is dropped silently. What this project cannot do (keys, encrypted titles, system files, online) is
   listed once with its reason. Check the four "not possible" rows again rather than copying the verdict.
   For each phase (numbered from 19, items 1900, 2000, ...):
   - goal in plain words, what a caller will write (names, a few lines), and what is out;
   - layers touched: Python only, host C (an ABI bump?), or a core patch (which Azahar files, checked in the pinned source under `dl/` or
     `build/`, with file:line);
   - open facts to measure before that phase's own plan, each with how;
   - exit gate, and the test idea: behaviours, the input (the test apps we have, or what one must gain), the tool that checks it. The
     per-phase plan makes the full test plan;
   - lanes at a coarse grain (which could run in parallel), risks, what is needed from Guy, and size against a past phase of similar shape
     (`docs/hours.tsv`), with the basis named. No basis, no number.
3. **Order by value and by cost of change.** Python-only wins first. Group the core patches so that the core is rebuilt as few times as
   possible (one rebuild takes both machines). State which phases need the PC. Say where a release fits; pushing and publishing are always
   Guy's own word. The private side test comes early, because it may find faults that change the later order: say what would change.
4. **Settle the hard questions, or name the measurement that settles them:** where rewind keeps its states and its cost per second (state sizes
   are in the repo's evidence); how a call stack is found on ARM without frame pointers; a GDB server over our own debug patch 0020
   against Azahar's stub; which disassembler, its licence and whether it stays an optional dependency; what "sprite/tile viewer" means on
   the PICA200; whether DSP voices can be muted under HLE; video encoding without shipping an encoder; callbacks when the emulator runs in a
   worker process; how old states and the frozen 1.x API stay compatible.

## Hand-back
Report in `/tmp/libazahar-py-p18-plan-report.md`. Reply in about 15 lines: the phases one line each, the choices you made that Guy could want
flipped, what you could not check, the paths.
