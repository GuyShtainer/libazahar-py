# laz-2700: fresh adversarial review of the phase 27 plan, release 1.8.0 (read-only)
Standing rules: `docs/map/rules.md`. Read `docs/plans/phase-27.md` (rev 1), its report `docs/reviews/p27-plan-report.md`, `docs/plans/phase-24.md` (rev 2, the release before it) with its review `docs/reviews/p24-review.md`, the phase 27 entry of `docs/plans/roadmap-2.md`,
the last real release's record (`docs/status/lazpy/5-done/1700-*.md`) and the plans `docs/plans/phase-25.md` and `docs/plans/phase-26.md` where phase 27 leans on them.
Then read the real tools each step runs: `tools/mkrelease.sh`, `tools/clone_check.sh`, `tools/release_check.py`, `tools/fetch.sh`, the core build scripts and the workflows in `.github/workflows/`, on `main` and on branch `p25` (worktree `.claude/worktrees/p25`) where they differ.
Read only: change nothing but your report. No builds, no emulator, nothing on the PC, nothing on GitHub that changes it, no agents.
Ask: which step fails, or passes and proves nothing? In particular:
1. Order: is anything published, tagged or moved before its proof? Can Guy stop after each of the two asks (push, publish) with nothing broken for people who install from `main` or by tag?
2. The push to a branch `release-1.8.0` instead of `main`: do the workflows, attestations, pins, `fetch.sh` and the clone check really work from a branch? Quote the lines.
3. Carrying phase 25's Mac core instead of rebuilding: do its commit ids, `build.inputs` and source archive still hold after the history rewrite of phase 24? What must phase 25 do now so that this is true?
4. The Windows core only from GitHub's machine, first run on the PC afterwards: what if it differs from the PC dev build that phases 25 and 26 were tested with? Is one PC run of it enough?
5. New ABI 12, core lazpy.6, live protocol 9: every place that names a version (docs, pins, checks, error texts, tests, examples), and old state files, old hosts and old cores: is a clear refusal or a pass shown for each?
6. GPL source archive, notices and licence lines for the new core patches: complete for exactly the published binaries?
7. Each pass rule: can it pass on a wrong file? Each planted fault: does it turn its check red?
8. Size. Guy's rule: each test is necessary, the set is minimal, and each starts from the quickest state. Name each step or test to cut, and any missing one. The plan has 16 steps: which ones are the same proof twice?
9. Lanes T1, T2, D, N, S: do two touch one file, or a file that lanes of phases 25 and 26 change? Which may really start now?
10. Hours and the way back: is each failure's way back possible with what is kept at that moment?
Write `docs/reviews/p27-review.md` (main checkout, leave it uncommitted): findings BLOCKER / SHOULD / NIT, each with file:line and the exact change to the plan. No home paths and no other project's names in it.
Reply in about 15 lines: go, go with changes or stop; one line per finding.
