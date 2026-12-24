# laz-2400: review the plan of phase 24, release 1.7.0 (opus, read only)

**Goal:** one fresh adversarial review of `docs/plans/phase-24.md` (rev 0). It ships phases 20 to 23 for users with v1.6.0's core.
**Read:** the plan; `docs/map/rules.md`; `docs/plans/phase-17.md` and item 1700 (how 1.6.0 went, by grep); `tools/release_check.py`,
`tools/mkrelease.sh`, `tools/fetch.sh`, `tools/clone_check.sh`, `tools/pushcheck.py`, `.github/workflows/host-bin.yml`;
`docs/research/legal-phase-23-26.md`. Branches p20 to p23 by `git show BRANCH:FILE`.

**Questions, most important first**
1. Can the release go out with something wrong while every gate is green? Name the path: wrong core, a phase 25 change, a private word, stale test apps, an old host zip.
2. Carrying ten files over from v1.6.0: is each proof in section 2 enough, and does a user's `fetch.sh` find every file, also before 1.7.0 is public and after a step back to 1.6.0?
3. Step 2 rewrites unpushed local history. Is there a smaller safe way? Exactly which refs and worktrees must it cover, what breaks (branches with a
   worktree checked out, commit ids named in docs, in-use rows, tags), and how is it undone? When in the order is it cheapest? Do not print the private word anywhere.
4. Order: what in section 3 would have to be repeated because it runs too early? Can a step be cut or put beside another?
5. Do lanes T and D really start now, without clashing with phases 21 to 23 still being merged, and with phase 25's own edits of the same tools?
6. The test plan against Guy's rule: each test necessary, as few as possible, from the quickest state. What is overkill, what real path is unproven?
7. Guy's two words: are they asked at the right moment, and does each script refuse without its own?

**Do not:** build, run tests, start an emulator, use the PC, push, fetch from GitHub with changes, commit, spawn agents, open key headers or NAND files.
Small read-only commands are fine. The plan and scripts are the only files judged; do not edit them.
**Write:** `docs/reviews/p24-review.md` in the main checkout: verdict (go / go with changes / no go), then findings as BLOCKER, SHOULD, NIT, each with
the plan line, the evidence (file:line) and the exact change. No private project names, no absolute home paths. Hand back once, about 15 lines.
