# laz-2300: write the plan of phase 23, patches and replaced files (main checkout, no worktree, no commit)

Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Rules for the languages you plan for: `~/.claude/python-golden-rules.md`, `~/.claude/c-golden-rules.md`.
The phase: its entry in section 4 of `docs/plans/roadmap-2.md`, with section 2. You are the planner. Build nothing, run no emulator, commit nothing, start no agents.

## Settled already
- **The legal consult, `docs/research/legal-phase-23-26.md`, is binding.** Its "Build with this change", "Leave out" and section 6 (words) are requirements: each gets a step or a line in the plan, and each refusal text is quoted from it. Its answer on phase 26 is not yours.
- An unencrypted `.cxi` boots and equals the `.3dsx`; the core refuses a `.cia` cleanly (`docs/research/cxi-boot.md`; packs and how they were made: `runs/p19/cxi/`). So `mods=` and `.cia` stay in this phase.
- The consult's technical find, read in the source and not run: the core also takes patches from the emulated SD folder (`luma/...`) and from beside the app (`.exefsdir`, `.romfs`), so a hash of the mods folder alone would miss them. Check it in the
  source and decide: count them in the hash, or switch them off.
- Saves lie inside the emulated SD folder. The plan shows a path for the running app only; it opens no new store.
- Phase 20 is being built at the same time and owns the files in section 4 of `docs/plans/phase-20.md`; phase 22 is being planned. This phase has a small host change (ABI 12): say which other files it shares with them and what waits.

## Write `docs/plans/phase-23.md`, at most 200 lines
1. The public calls with exact signatures, defaults, errors and odd cases (patch and mods together, a patch for another file, a truncated or huge patch, a `.cia` with several programs, an encrypted flag in either place, a file that lies about its
   lengths, a state made with mods loaded without them and the other way round, old states).
2. Steps with file:line anchors, small enough for a cheap agent (about 100 calls a lane). Each step names its test and the planted fault that turns it red.
3. Lanes: which can start **now**, beside phase 20, in new modules only (the patch readers and the `.cia` and `.cxi` reader look like it), and which wait. Name the thin wiring the main session does at the merge.
4. Test plan by Guy's rule (2026-12-24): **each test is necessary, the set is minimal, and it starts from the quickest state.** Each behaviour in one line, its exact input (made from our own test app; say how), the tool that checks it, what a pass
   looks like, the boots and frames it costs. No boot where bytes alone show the same. Then one short paragraph: too narrow, overkill, too edge-heavy?
5. Docs to change (the out-of-scope line of `STATUS.md` in the same commit as `.cia`), gate commands on the Mac and the Windows PC, hours with their basis (`docs/hours.tsv`), risks, choices Guy may want to flip.
Mark what you checked in the code [C] and what you infer [I].

## Hand-back
Report to `/tmp/libazahar-py-p23-plan-report.md`: what you checked and how, what you could not check. Run `python3 -I tools/map_check.py`.
Reply in about 15 lines: lanes and order, what can start now, open points, choices for Guy, the paths.
