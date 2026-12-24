# laz-2600: fresh adversarial review of the phase 26 plan, viewers and live sessions (read-only)
Standing rules: `docs/map/rules.md`. Read `docs/plans/phase-26.md` (rev 1), its report `docs/reviews/p26-plan-report.md`, `docs/plans/roadmap-2.md` (phase 26), `docs/plans/phase-25.md` (rev 2: what the core and Python give), `docs/briefs/p25-lanes.md` sections D, E and G, `docs/research/option-and-texture-facts.md`, `docs/research/legal-phase-23-26.md` sections 4 and 6.
Then read the real code each step calls. The phases are on branches: `p20` (`_split.py`, hooks, freeze, record), `p21` (rewind), `p22` (backtrace, disasm, gdb), `p23` (patch, mods), `p25` (host ABI 12), in `.claude/worktrees/<branch>`. Azahar's source: `dl/azahar-src/build-src/azahar-unified-source-2126.2/src`.
Read only: change nothing but your report, no builds, no emulator, nothing on the PC, no agents.
Ask: which step fails, or passes and proves nothing? In particular:
1. "Phase 25 must add nothing to the core or host": is that true for one texture of each format, one target, depth, one stem and every `set` key? A miss costs a second core rebuild, and the core lanes start within the hour, so **put this answer first**.
2. The format table, ETC1 and the tile order, against the source, bit by bit. The turn of a target, marked [I].
3. Stems: does loading an in-memory state before each pass give the same run each time, with the mute mask in place? What do the drained frames, the kept values that are sent again after a load, and an attached freeze do to it?
4. The live protocol: `set`, the recipe with `set-at`, new segments, `back` with trimming. Name a sequence of verbs whose printed command does not repeat the session.
5. The `Cutter` that calls the request layer from inside a run: is that allowed by `_split.py`, and does the first frame that sees the value agree with `camera-at`?
6. Each pass rule and planted fault: can a row pass on a broken part? Does each fault turn its row red?
7. Size: Guy's rule is that each test is necessary, the set minimal, and each starts from the quickest state. Name every test to cut and any missing one, and every verb or flag not worth having.
8. Lanes: do two touch one file? Can D, S and T really start now?
Write `docs/reviews/p26-review.md` (main checkout, leave it uncommitted): findings BLOCKER / SHOULD / NIT, each with file:line and the exact change to the plan.
Reply in about 15 lines: go, go with changes or stop; the answer to question 1; one line per finding.
