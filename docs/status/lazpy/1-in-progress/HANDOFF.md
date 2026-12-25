<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 08:21 (main loop, night mode off, Guy is up)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2400: release 1.7.0, plan steps 8 to 10: stage, release check, fresh installs on the Mac and the PC, audit | main checkout, runs/p24, runs/release/v1.7.0 | main | pre.ok, install.ok (mac and pc) and audit.ok exist for one HEAD; then Guy's publish word |
| laz-2700: clean-up. The 41 old test runs of Guy's "Move to Trash" go to the Trash, then six finished folders are deleted | $S/trash.sh and six.sh (S = this session's scratchpad), logs trash.log, only.txt, apply.txt there | main | both scripts end; then `storage_check.py --drop` for each path that is gone |
| laz-2500, laz-2100, laz-2000, laz-1903: the Mac's open speed figures, waiting by itself for a load under 8 | runs/p25/quiet/quiet.sh, output runs/p25/quiet/out.log | main | the log says "done", or about 12:10; can be started again, finished steps are skipped |

Branch tips: `p26` 15f870d3 (all of 1.8.0), `p26-v` 4f2eb3c0; lane C of phase 25 is merged into `p26`, its worktree can go. `core-180` stands on 15f870d3 and holds the Mac release core of 1.8.0 (e0cce535…), its gates green.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state.
1. Phase 24 (docs/plans/phase-24.md; scripts: docs/reviews/p24-scripts-report.md). Steps 1 to 7 are done: main pushed (88382dc3), both host zips in runs/p24/host with their source commit and attestation checked, tools/fetch.sh pinned, 13 test apps built from a fresh clone in runs/p24/apps.
   - **First commit every open record; no commit after staging until the tag** (it voids the three ok files). Notes made meanwhile go to a file in runs/p24.
   - `sh runs/p24/pre.sh list > runs/p24/accepted-12.txt` and read it. Stage: `sh tools/mkrelease.sh --inherit v1.6.0 --host-artifact-win runs/p24/host/host-win64 --host-artifact-mac runs/p24/host/host-macos --out runs/release/v1.7.0`. Then `sh runs/p24/pre.sh`.
   - Then side by side: `runs/p24/clone-mac.sh` (Mac), `runs/p24/clone-pc.sh` (PC, look that it is free first), and the audit (agent release-legal-audit, brief runs/p24/audit-assets.md). Main writes audit.ok.
   - Then ask Guy for his second word (publish). Never push with --all or --mirror. **`p25` and `p26` do not go into `main` before 1.7.0 is out**, and host/ and the Makefile must not change on main until the release.
2. When the clean-up ends: drop the rows, and tell the session that asked (its address is in runs/p24/notes.md) the GB (what is in the Trash is free only when Guy empties it).
3. When the Mac run ends: figures into docs/research/phase-19-measurements.md; it closes laz-1903 (picture-old against picture-new), laz-2000 (v4) and laz-2100 (rewind). gate_f2's two r2 rows by hand on a quiet Mac.
4. Phase 27, after 1.7.0: notes of 1.8.0 in `p26` have `[figure: step N]` gaps; read runs/p27 again beside runs/p24 (docs/reviews/p27-s-report.md). The shipped Windows core comes only from GitHub's core-win64 job.
5. BW2-3DS knows the connect fix and the way round it; tell it when a released core has the fix.
6. After 1.8.0, small: check_after_wireless in tests/p16_e2e_checks.py clears one of its state's three files. Not before: a changed test voids the full suite as release proof.

## Waiting on Guy (only what blocks a step above)
- Nothing now. Later, his second word: publishing the 1.7.0 release (phase 24, step 11).

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1903, 2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md
- Live rows on the Mac: runs/p25/i/live.sh, runs/p26/v/live.sh; end-to-end and fixture again: runs/p27/again.sh in `core-180`
- PC speed job and its output: runs/p25/pcspeed/ (figures are in docs/research/phase-19-measurements.md)
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
