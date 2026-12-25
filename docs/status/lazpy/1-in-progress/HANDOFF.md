<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 10:09 (main loop; v1.7.0 is public since 10:03, its texts are pushed)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2700: MERGE IN PROGRESS p26 into main, started 10:09 (release 1.8.0, plan step 1; conflicts: README.md, docs/storage/in-use.tsv) | main checkout | main | the merge is committed and the fast tests pass |

Branch tips: `p26` 15f870d3 (all of 1.8.0), `p26-v` 4f2eb3c0. `core-180` stands on 15f870d3 and holds the Mac release core of 1.8.0 (e0cce535…), its gates green.

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Phase 27 (docs/plans/phase-27.md). `p26` goes into `main` (step 1); **after that nobody pushes `main` until 1.8.0 is public** (step 14). First read runs/p27 again beside runs/p24 (docs/reviews/p27-s-report.md: p3.py, vars.sh, pins.py; take p24's per-hit history list and the digest in the ok files). Notes of 1.8.0 in `p26` have `[figure: step N]` gaps. The merge must keep STATUS.md's line "No Windows speed figures except the cost of pictures." The Windows core comes only from GitHub's core-win64 job. The PC job needs D:/lazpy/p17/pc/fixture-v1.6.0: keep that folder.
2. The Mac's open speed figures are NOT run (load over 27 all morning, 45 at 09:59). On a quiet Mac: `bash runs/p25/quiet/quiet.sh`; figures into docs/research/phase-19-measurements.md. They close laz-1903, laz-2000 (v4) and laz-2100 (rewind). gate_f2's two r2 rows by hand.
3. Clean-up: the six folders in runs/p24/helpers/six.txt (0.8 GB) hold patch drafts and notes of phase 16, so they are deleted only on Guy's yes. Then runs/p24's clones (clone-mac, pub-mac, dl, pc-pay) and D:/lazpy/p24 and D:/lazpy/p8/p24-* on the PC, through ClearCache.
4. BW2-3DS knows the connect fix and the way round it; tell it when a released core has the fix (1.8.0).
5. After 1.8.0, small: check_after_wireless in tests/p16_e2e_checks.py clears one of its state's three files. Not before: a changed test voids the full suite as release proof.

## Waiting on Guy (only what blocks a step above)
- Nothing now. Later: his word for the push of 1.8.0, and his word to publish it.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1903, 2000, 2100, 2500, 2600, 2700); plans docs/plans/phase-25.md to phase-27.md
- Live rows on the Mac: runs/p25/i/live.sh, runs/p26/v/live.sh; end-to-end and fixture again: runs/p27/again.sh in `core-180`
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
