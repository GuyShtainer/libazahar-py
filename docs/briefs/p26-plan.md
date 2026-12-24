# laz-2600: write the plan of phase 26, viewers and live sessions (main checkout, no worktree, no commit)

Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Python rules: `~/.claude/python-golden-rules.md`.
The phase: its entry in section 4 of `docs/plans/roadmap-2.md` with the sections it names, item `docs/status/lazpy/1-in-progress/2600-*.md`, and the findings on
phase 26 in `docs/reviews/roadmap-2-review.md`. You are the planner. Build nothing, run no emulator, no PC, commit nothing, start no agents.

## Known already (use it, do not find it again)
- What the core and host give this phase: `docs/plans/phase-25.md` (texture list, voices, single-channel muting, the drop order) and `docs/briefs/p25-lanes.md`. That
  rebuild is being built now, and there is no second one: whatever needs more than its entry points is out, or is named as an open point.
- `docs/research/option-and-texture-facts.md` (where textures sit, the address rule), `docs/research/feature-gap-2.md`, `docs/research/phase-19-measurements.md`,
  `docs/research/legal-phase-23-26.md` section 4 (sample pictures only from our own test app; Azahar's dump and custom textures shown with our own art).
- The new features to bring into live sessions and the command line: phases 20 to 23 (`docs/plans/phase-20.md` to `phase-23.md`; code on branches `p20` to `p23`,
  worktrees `.claude/worktrees/p20` and so on) and phase 25. Live protocol 8 today: `python/libazahar/_live_proto.py` and its server and client.

## Write `docs/plans/phase-26.md`, at most 200 lines
1. The public calls with signature, result and errors: textures as pictures and as one labelled sheet, the depth image, the voice table, stems. One table of the
   texture formats with the byte order of each and its source. numpy stays optional: say what a decode costs without it, or how the build measures that first.
2. Live sessions and command line: one row per feature of phases 20 to 25: gets a verb, or does not, and why. Give a verb only where a session or a shell user gains
   something a script does not give already. Callbacks and other code-shaped features stay in Python unless you find a real use. Protocol 9: an old client on a new
   session, and a new verb on an old session.
3. Steps small enough for a cheap agent (about 100 calls a lane), each with file anchors, its test and the planted fault that turns it red. Say which steps can be
   built now, on `p20` to `p23` and typed inputs, and which wait for the new core. Lanes, the files each may touch, what the main session wires.
4. Test app: one small texture per format, drawn by our own code. Extend an existing app if that is enough; phase 25's lane H is changing the test apps now.
5. Test plan. Guy's rule (2026-12-24): each test is necessary, the set is minimal, and each starts from the quickest state. Per behaviour one line: the exact input, the
   tool that checks it, what a pass looks like. One input per code path. Count the emulator boots. Then one short paragraph: too narrow, overkill, too edge-heavy?
6. Docs to change, the gates on the Mac and the PC, hours with their basis (`docs/hours.tsv`), risks, choices Guy may want to flip.

## Hand-back
Build briefs come after the review, with the one revision. Report to `/tmp/libazahar-py-p26-plan-report.md`: what you checked and how, what you could not check, and
anything phase 25 must still add or keep for this phase, as its first section, since that core is being built now.
No local path, game name or other project's name in a tracked file. Run `python3 -I tools/docs_check.py` and `python3 -I tools/map_check.py`.
Reply in about 15 lines: parts and order, what phase 25 must add, open points, choices for Guy, the paths.
