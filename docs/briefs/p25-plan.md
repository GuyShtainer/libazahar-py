# laz-2500: write the plan of phase 25, the one core rebuild (main checkout, no worktree, no commit)

Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. C rules: `~/.claude/c-golden-rules.md`; Python: `~/.claude/python-golden-rules.md`.
The phase: its entry in section 4 of `docs/plans/roadmap-2.md`, with the sections that entry names, and the findings on phase 25 in `docs/reviews/roadmap-2-review.md`
(or whatever the roadmap's review is called in `docs/reviews/`). You are the planner. Build nothing, run no emulator, no PC, commit nothing, start no agents.
Phase 26 (viewers, live sessions) builds on this core, so the plan must also give phase 26 what it needs from the host and the core: there is no second rebuild.

## Known already (use it, do not find it again)
- `docs/research/option-and-texture-facts.md` (how changed settings are applied, where textures sit), `docs/research/feature-gap-2.md`, `docs/research/azahar-source-check.md`,
  `docs/research/phase-19-measurements.md` (what a guest code write needs: the translated code cleared), `docs/research/legal-phase-23-26.md`.
- Host ABI 11, live protocol 8, core lazpy.5. The existing core patches and how a core is built, tested and packed: the map (`docs/map/README.md`) names the files.
- Code of today: branch `p20` (worktree `.claude/worktrees/p20`), which changed `host/vk.c` and `host/memtype.c`. Phases 20 to 23 are Python-only otherwise.

## Write `docs/plans/phase-25.md`, at most 200 lines
1. What is in the rebuild: one row per part (lid and sleep, battery, POWER, muting single sound channels, and every smaller part the roadmap lists), with the exact
   patch point (file:function in the Azahar source, read this turn), what the app sees on libctru's side, the host call, the Python call with signature and errors.
   Mark each must-have or may-drop, with the order in which parts are dropped. Sleep is Guy's own wish: it goes last.
2. ABI 12: the new entry points, how an old core and a new Python meet (and the other way round), and what the save-state format of old states needs.
3. Steps small enough for a cheap agent (about 100 calls a lane), each with file anchors, its test and the planted fault that turns it red. One patch file per part,
   so a part can be dropped without touching the others. Lanes, the files each may touch, what the main session wires, how many core builds and where they run
   (Mac, PC), in which order, and how long a build takes by the records.
4. Test app changes: extend the existing test apps where that is enough.
5. Test plan. Guy's rule (2026-12-24): each test is necessary, the set is minimal, and each starts from the quickest state. Per behaviour one line: the exact input,
   the tool that checks it, what a pass looks like. One input per code path. Count the emulator boots. Then one short paragraph: too narrow, overkill, too edge-heavy?
   Name what only a real console proves.
6. Docs to change, the gates on the Mac and the PC, hours with their basis (`docs/hours.tsv`), risks, what upstream Azahar might take, choices Guy may want to flip.

## Hand-back
Build briefs come after the review, with the one revision. Report to `/tmp/libazahar-py-p25-plan-report.md`: what you checked and how, what you could not check.
No local path, game name or other project's name in a tracked file. Run `python3 -I tools/docs_check.py` and `python3 -I tools/map_check.py`.
Reply in about 15 lines: parts and order, open points, choices for Guy, the paths.
