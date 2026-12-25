<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 08:10 (main loop, night mode since 00:53)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2400: push of main for 1.7.0 (Guy's word 2026-12-25), then the host zips from GitHub | runs/p24/push.sh p1, then steps 6 to 10 of docs/plans/phase-24.md | main | the files are staged, tested and audited |
| laz-2500, laz-2100, laz-2000, laz-1903: the Mac's open speed figures, waiting by itself for a load under 8 | runs/p25/quiet/quiet.sh, output runs/p25/quiet/out.log | main | the log says "done", or after 8 hours (about 12:15); can be started again, finished steps are skipped |

Branch tips: `p26` 15f870d3 (all of 1.8.0: `p25` 7c5567d9, the connect fix, `main` up to c5ee3b6e), `p26-v` 4f2eb3c0, `p25-c` 7c108610 (merged). `core-180` stands on 15f870d3 and holds the Mac release core of 1.8.0 (e0cce535…), its gates green. Old tips before the history clean-up: refs/backup/p24/<branch>. Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. When the PC run ends: its figures into docs/research/phase-19-measurements.md and rewind's into USING (item 2100). The PC cores are both our own builds, so old against new there is a hint, not the release's figure.
2. When the Mac run ends (or has skipped steps): the same; it closes laz-1903 (picture-old against picture-new), laz-2000 (v4) and laz-2100 (rewind), and clears test_state_boot. Left out of it: gate_f2's two r2 rows, run by hand on a quiet Mac.
3. Phase 24, only after Guy's own push word: write runs/p24/word-push, `bash runs/p24/push.sh p1`, then docs/plans/phase-24.md steps 6 to 14 and docs/reviews/p24-scripts-report.md. Never push with --all or --mirror; delete the refs/backup/p24 refs once the push is confirmed.
   A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md. **`p25` and `p26` do not go into `main` before 1.7.0 is out.**
4. Phase 27, after 1.7.0: notes of 1.8.0 in `p26` have `[figure: step N]` gaps; read runs/p27 again beside runs/p24 (docs/reviews/p27-s-report.md). The shipped Windows core comes only from GitHub's core-win64 job.
5. BW2-3DS knows the connect fix and the way round it; tell it when a released core has the fix.
6. After 1.8.0, small: check_after_wireless in tests/p16_e2e_checks.py clears one of its state's three files, so a second run in the same folder is red. Not before: a changed test voids the full suite as release proof.
7. Clean-up through the ClearCache skill (list in item 2700's and 2500's notes; also worktree `p25-c`, runs/p25/connect, `core-180`'s runs/p27/core-before; by night only what the skill marks safe).

## Waiting on Guy (only what blocks a step above)
- Nothing now. Later, his second word: publishing the 1.7.0 release (phase 24, step 11).

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1903, 2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md
- Live rows on the Mac: runs/p25/i/live.sh, runs/p26/v/live.sh; end-to-end and fixture again: runs/p27/again.sh in `core-180`
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
