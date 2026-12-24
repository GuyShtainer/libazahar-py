# laz-1900: write the plan of phase 19, measure first (main checkout, no worktree, no commit)

Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Item: `docs/status/lazpy/1-in-progress/1900-phase-19-measure-first.md`.
The phase: its entry in section 4 of `docs/plans/roadmap-2.md`, with sections 1 to 3 for the reasons. Wrong statements to correct: `docs/research/feature-gap-2.md`.
You are the planner. Build nothing, run no emulator, commit nothing, start no agents. Reading and seconds-long checks (readelf, listing files, one ssh to see
what is on the PC) are fine.

## Write `docs/plans/phase-19.md`, at most 160 lines
1. **Per measurement of the table**: the exact input (path, checked to exist, or how it is made), the script to write or the tool that exists already
   (path and line), the exact command per machine, how many runs, what is written down, what a pass looks like, and what each possible result changes.
   Say where the real 3D scene's files are, or that they are gone and what replaces them.
2. **What makes the numbers true**: idle machine check, one job at a time under each machine's lock, order of runs, how load on the machine is recorded.
3. **Doc fixes**: each wrong statement with file, line and the new text.
4. **Lanes** for cheap agents, with files each may touch; which run in parallel (a timing run shares its machine with nothing).
5. **Results**: one file in docs/research per question or one for all, and how section 1 of the roadmap is confirmed or changed.
6. **Size of the tests**, one paragraph: too narrow, overkill, too edge-heavy? One input per code path.
7. Hours with their basis, risks, and what needs Guy.

## The private side test
Read `runs/p19/private.md`. Its plan goes only into `runs/p19/side-test-plan.md` (git-ignored). The tracked plan says "a private side test, details kept outside
the repo" and nothing more: no file name, path, kind of file or result. The private plan covers: getting past the opening, buttons, touch, sound, saves and
the second screen, each with its input, its check and what a pass looks like, on v1.6.0.

## Hand-back
Report to `/tmp/libazahar-py-p19-plan-report.md`: what you checked and how, what you could not check. Run `python3 -I tools/map_check.py`.
Reply in about 15 lines: lanes and order, the inputs that are missing, choices Guy may want to flip, the paths.
