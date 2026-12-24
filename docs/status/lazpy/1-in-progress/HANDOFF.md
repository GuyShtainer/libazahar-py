<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 01:16 (main loop, night mode since 00:53)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2500: Mac release core of lazpy.6, started 01:14 from a87705bf (clean) | worktree `core-180`, own `dl/azahar-src`; build-core/build.log and build.exit there | main | `build.exit` is written (about 18 minutes on a quiet machine, longer now) |
| laz-2600: PC pass on the final host code, same DLL (only patch comments changed since) | PC C:/lazpy/w/p26, log runs/p26/pcdev/job.log | main | "lock released" in the log |

Branch tips: `p26` and `p26-v` a87705bf (hold `main` up to c5ee3b6e and `p25`), `p25` and `p25-i` 7c5567d9. Old tips before the history clean-up: refs/backup/p24/<branch>. Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Read `build.exit` (0) and the sha256 of the core. Keep the whole build-core folder and its patched tree in `core-180` until 1.8.0 is public.
2. Gates on that core, run from `core-180` (it holds the right code and tree): make the host there; put real folders `runs/p27`, `runs/release-fixtures` in it with the scripts of runs/p27 copied, links to the kept cores, the released test app and the times file, and `dl/azahar` linked; set `BUILD_DIR=build-core` in the copied vars.sh; then gates-mac.sh (gate_f2, end-to-end, full suite in three parts and the ones that run alone, fixture) under the Mac lock.
3. Both live files on that core on the Mac: runs/p25/i/live.sh and runs/p26/v/live.sh name the dev core; point LAZ_CORE at the new one.
4. Read the PC log: phases 25 and 26 should pass 17 and 14. The shipped Windows core comes only from GitHub's core-win64 job (phase 27).
5. Speed figures when the load is under 10 (68 at 01:10): the old and new host's picture cost (closes laz-1903), runs/p20/lv/v4_cost.py (closes laz-2000), tools/rewind_cost.py (closes laz-2100), tools/speed_table.py lazpy.5 against lazpy.6 (laz-2500). Figures go to docs/research/phase-19-measurements.md.
6. Phase 24, only after Guy's own push word: write runs/p24/word-push, `bash runs/p24/push.sh p1`, then docs/plans/phase-24.md steps 6 to 14 and docs/reviews/p24-scripts-report.md. Never push with --all or --mirror; delete the refs/backup/p24 refs once the push is confirmed. A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md. **`p25` and `p26` do not go into `main` before 1.7.0 is out.**
7. Phase 27: notes of 1.8.0 in `p26` with `[figure: step N]` gaps; runs/p27 is read again beside runs/p24 once 1.7.0 is out (docs/reviews/p27-s-report.md).
8. Clean-up through the ClearCache skill (list in item 2700's and 2500's notes; nothing by night that the skill does not mark safe).

## Waiting on Guy (only what blocks a step above)
- (night) The word to push `main` to GitHub for 1.7.0, typed by Guy in this project's chat. Another session passed on at 01:09 that Guy answered there: "Push, reales and uodate the page (readme) when done". A passed-on yes does not count here (Guy's rule), so nothing was pushed. The publish of the release is the second word.
- (night) Leave to publish the updated progress page (the online one is of 2026-12-24 19:43). Passed on the same way: "Yes, replace it". It blocks nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (1903, 2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md
- Live rows on the Mac: runs/p25/i/live.sh, runs/p26/v/live.sh; dev core runs/p25/devcore-mac; PC job runs/p26/pcdev/up/job.sh
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
