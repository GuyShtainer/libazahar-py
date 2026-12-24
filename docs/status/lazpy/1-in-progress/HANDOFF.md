<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 01:11 (main loop, night mode since 00:53)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2500: the changed patches applied with no fuzz, then the Mac release core of lazpy.6 set up in its own worktree | worktree `p26`, scratch folder | main | the build log ends and `build.exit` says 0 |

Branch tips: `p26` a87705bf (holds `main` and `p25`), `p26-v` 5656aa20 (to be moved forward with `merge --ff-only p26`), `p25` and `p25-i` 7c5567d9. Old tips before the history clean-up: refs/backup/p24/<branch>. Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Prove the notice edits: all 36 patches of `p26` apply with fuzz 0 to the pinned source (only the files they touch), in a scratch folder.
2. The Mac release core from the clean `p26` tip, in its own worktree with its own `dl/azahar-src` (only src-nokeys.tar.xz copied; the main checkout's build-src is lazpy.5's and stays): `sh tools/build-core.sh --detach`, OpenSSL 3.6.5. Keep the whole build-core folder and its patched tree. The worktree and folders get a row in docs/storage/in-use.tsv.
3. Its gates: phase-27.md section 2 and phase-25.md section 6 (gate_f2 with --build-dir and --tree, e2e, full suite in parallel parts, test_exact_inputs_live.py).
4. The PC's clone has the ids from before the clean-up: the next run there needs a new clone (runs/p26/pcdev/up/job.sh all). The host changed after the PC's last run (0f0abf3b), so it needs one more pass with the release core.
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
