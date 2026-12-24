# laz-2500: fresh adversarial review of the phase 25 plan, one core rebuild (read-only)
Standing rules: `docs/map/rules.md`. Read `docs/plans/phase-25.md` (rev 1), its report `docs/reviews/p25-plan-report.md`, `docs/plans/roadmap-2.md` sections 1, 3 and the entries of phases 25, 26 and 27, `docs/research/option-and-texture-facts.md`, and the last core rebuild's record (`docs/status/lazpy/5-done/1600-*.md`, its patches 0020 to 0025 in `core/patches/`).
Then read the real code each part patches: `dl/azahar-src/build-src/azahar-unified-source-2126.2/src` (lazpy.5 patches in), the host (`host/core.c`, `host/api.c`, `host/state.c`) and branch `p20` in `.claude/worktrees/p20`.
Read only: change nothing but your report, no builds, no emulator, nothing on the PC, no agents.
Ask: which step fails, or passes and proves nothing? In particular:
1. Section 2's list of what phase 26 needs (texture and sound viewers, live sessions): is anything missing? A miss costs a second rebuild. Check it against what a viewer must have to draw one texture and one voice.
2. Each patch point and claim marked [C]: open it. Each claim marked [I]: is it tested before other work stands on it?
3. Lid, sleep and POWER against libctru's own code (`aptMainLoop`, the APT hooks, `aptSetSleepAllowed`): would a normal homebrew app really stop, wake and close as the plan says? Any order of messages that hangs the app or loses a wake-up?
4. "Leaving a part out = deleting its file": is that true for the host, Python, tests and docs too? Do two parts touch the same lines?
5. States: what of the new values is saved in a state, what is not, and does a lazpy.5 state load on lazpy.6 and the other way round fail with a clear message?
6. With every control unused, is the core really unchanged in pictures, sound and speed? Which hook runs in a hot path?
7. Old cores and old hosts: none / all / half exported, for each part.
8. Each pass rule and planted fault: can a row pass on a broken part? Does each fault turn its row red?
9. Size: Guy's rule is that each test is necessary, the set minimal, and each starts from the quickest state. Name each test to cut and any missing one. Name each may-drop part (0033 to 0040) that is not worth its hours now.
10. Lanes, builds and hours: do two lanes touch one file? Is one dev build enough? Are 8 to 20 hours believable beside the roadmap's 37 to 67?
Write `docs/reviews/p25-review.md` (main checkout, leave it uncommitted): findings BLOCKER / SHOULD / NIT, each with file:line and the exact change to the plan.
Reply in about 15 lines: go, go with changes or stop; one line per finding.
