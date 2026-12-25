<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 04:03 (main loop, night mode since 00:53)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2100: preparing the rewind cost run on the PC, and a Mac job that waits by itself for a quiet moment (steps 1 and 2) | main checkout | main | both are started; the figures go to docs/research/phase-19-measurements.md |

Branch tips: `p26` 15f870d3 (all of 1.8.0: `p25` 7c5567d9, the connect fix, `main` up to c5ee3b6e), `p26-v` 4f2eb3c0, `p25-c` 7c108610 (merged). `core-180` stands on 15f870d3 and holds the Mac release core of 1.8.0 (e0cce535…), its gates green. Old tips before the history clean-up: refs/backup/p24/<branch>. Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. laz-2100 on the PC (free at 04:02): in C:/lazpy/w/p26 (built host, .venv, build-dev/azahar_lazpy_dev.dll, test apps in build/) run tools/quiet_run.py --log L -- tools/rewind_cost.py testapp-3d --workdir <new folder on C:> --core <DLL> --json F, under the lock D:/lazpy/p8/pc.lock (pattern: runs/p26/pcdev/up/job.sh).
   Same place, for laz-2500: tools/speed_table.py with the PC's lazpy.5 DLL (runs/p25/core-lazpy5) against lazpy.6.
2. The Mac, load under 10 (57 at 03:57; other sessions make it): one background script that waits, then runs under the Mac lock gate_f2's r2 rows and test_state_boot on the new core; tools/picture_cost.py old host against new (closes laz-1903); runs/p20/lv/v4_cost.py (closes laz-2000);
   tools/rewind_cost.py (closes laz-2100); tools/speed_table.py lazpy.5 against lazpy.6 (laz-2500).
3. Phase 24, only after Guy's own push word: write runs/p24/word-push, `bash runs/p24/push.sh p1`, then docs/plans/phase-24.md steps 6 to 14 and docs/reviews/p24-scripts-report.md. Never push with --all or --mirror; delete the refs/backup/p24 refs once the push is confirmed.
   A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md. **`p25` and `p26` do not go into `main` before 1.7.0 is out.**
4. Phase 27, after 1.7.0: notes of 1.8.0 in `p26` have `[figure: step N]` gaps; read runs/p27 again beside runs/p24 (docs/reviews/p27-s-report.md). The shipped Windows core comes only from GitHub's core-win64 job.
5. BW2-3DS knows the connect fix and the way round it; tell it when a released core has the fix.
6. After 1.8.0, small: check_after_wireless in tests/p16_e2e_checks.py clears one of its state's three files, so a second run in the same folder is red. Not before: a changed test voids the full suite as release proof.
7. Clean-up through the ClearCache skill (list in item 2700's and 2500's notes; also worktree `p25-c`, runs/p25/connect, `core-180`'s runs/p27/core-before; by night only what the skill marks safe).

## Waiting on Guy (only what blocks a step above)
- (night) The word to push `main` to GitHub for 1.7.0, typed by Guy in this project's chat. Another session passed on at 01:09 that Guy answered there: "Push, reales and uodate the page (readme) when done". A passed-on yes does not count here (Guy's rule), so nothing was pushed. The publish of the release is the second word.
- (night) Leave to publish the updated progress page (the online one is of 2026-12-24 19:43). Passed on the same way: "Yes, replace it". It blocks nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1903, 2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md
- Live rows on the Mac: runs/p25/i/live.sh, runs/p26/v/live.sh; end-to-end and fixture again: runs/p27/again.sh in `core-180`
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
