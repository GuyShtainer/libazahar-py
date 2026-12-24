# laz-2400: the release scripts of 1.7.0

You are a sonnet lane. Write only in `runs/p24/` of the main checkout (git ignores it). Change no tracked file, commit
nothing, push nothing, call `gh` only for reading help. No agents. Read first: `docs/plans/phase-24.md` (sections 1, 2, 3,
6, 7, 8, 9, 10), then the scripts of the last release in `runs/p17/` (push.sh, pins.py, pre.sh, publish.sh, stage.sh, p3.py,
pc13/clone.sh, pc13/guard.ps1) and `runs/p24/rewrite.sh`, which exists and is rehearsed: do not change it.

Make, with the version in one variable at the top of each:
1. `core/`: the two core files unpacked from `runs/release/v1.6.0`'s zips, hashes checked against section 2.
2. `gates.sh`: the marks and the merge-list gate of section 8 (reads `runs/p24/merged.txt`; a missing or empty list is a
   failure). `push.sh` and `publish.sh` call it. After the history rewrite the ids in `merged.txt` come from
   `docs/commit-map-g24.tsv`: give the script a mode that maps them.
3. `suite.sh`: section 9; the full suite in parallel parts under the Mac lock, one junit file per part, one summary line.
4. `push.sh p1|p2|p3`, `publish.sh draft|go`, `pre.sh`, `pins.py`, `p3.py`: sections 3, 7 and 9. `DRY=1` runs every check
   and prints what it would do, with no git push and no `gh`. Only `main` and the one tag are ever pushed, by name.
5. `clone-mac.sh`, `clone-pc.sh` with their guard: the two rows of section 6 for step 9, writing their line of `install.ok`
   (machine, HEAD, digest of SHA256SUMS) only on a pass. The PC one is started later by the main session.
6. `audit-source.md`, `audit-assets.md`: the two audit briefs from section 5, each under 60 lines.

Never create `word-push`, `word-publish`, `pre.ok`, `install.ok` or `audit.ok` in `runs/p24/`: they stand for Guy's words
and for real passes. Tests make them in a scratch folder (let the scripts take their folder from a variable).

Test (section 10, row "No push or publishing without word and ok files"): each needed file missing once, one ok file with
another HEAD, one with another digest, argument `p4`, and `merged.txt` missing: each must be refused, with `DRY=1`; and one
dry run of each command that gets through. Put it in `runs/p24/test-scripts.sh`; `sh -n` or `bash -n` on every script.
`suite.sh` gets a dry run only: do not start the suite, an emulator, a PC job or a build.

Report to `/tmp/libazahar-py-p24-scripts-report.md` (at most 50 lines): the files, the test lines, where the plan was
unclear and what you chose. Reply in at most 12 lines.
