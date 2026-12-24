<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 01:47 (main loop, night mode since 00:53)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2500: full Mac gates on the lazpy.6 release core (sha 25057cda…), started 01:39 (runs/p27/gates-mac.sh through after-build.sh) | worktree `core-180`, runs/p27/gates.out and runs/p27/gates/ there | main | "gates rc" is printed |
| laz-2510: Windows fix for a repeated TCP connect (core patch 0041), brief `docs/briefs/p25-connect.md` | worktree `p25-c`, output runs/p25/connect | a736f756e0ac898e6 | its report /tmp/libazahar-py-p25-c-report.md is written |

Branch tips: `p26` and `p26-v` 4f2eb3c0 (hold `main` up to c5ee3b6e and `p25`); `core-180` stands on it too, its core and host files are those of a87705bf; `p25-c` is cut from it; `p25` and `p25-i` 7c5567d9. Old tips before the history clean-up: refs/backup/p24/<branch>. Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Read the gates in `core-180`. They end with BAD=1 even when all else is green: their first step (gate_f2) ran with wrong folders, since fixed in the script. e2e is read: 38 of 40, the red row is the golden record, made old by the test app, not by the core (item 2500); record it again on `p26` (tests/python/test_p11_golden.py with LAZ_P11_GOLDEN_RECORD=1, core and app of `core-180`, then tests/golden_diff.py). The same row is red in the suite. Read suite and fixture on their own. gate_f2 run alone is green but for two time bounds of a state save (load 49): repeat it on a quiet Mac. Then `runs/p27/source-check.sh`. Keep the whole build-core folder and its patched tree there until 1.8.0 is public.
   When laz-2510 reports: read its diff, keep it unmerged. Taking it into 1.8.0 costs a new Mac release core and these gates again.
2. The shipped Windows core comes only from GitHub's core-win64 job (phase 27); the PC rows of phases 25 and 26 are green on the PC's own core (17 and 14 passed).
3. Speed figures when the load is under 10 (48 at 01:43): the old and new host's picture cost (closes laz-1903), runs/p20/lv/v4_cost.py (closes laz-2000), tools/rewind_cost.py (closes laz-2100), tools/speed_table.py lazpy.5 against lazpy.6 (laz-2500). Figures go to docs/research/phase-19-measurements.md.
4. Phase 24, only after Guy's own push word: write runs/p24/word-push, `bash runs/p24/push.sh p1`, then docs/plans/phase-24.md steps 6 to 14 and docs/reviews/p24-scripts-report.md. Never push with --all or --mirror; delete the refs/backup/p24 refs once the push is confirmed. A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md. **`p25` and `p26` do not go into `main` before 1.7.0 is out.**
5. Phase 27: notes of 1.8.0 in `p26` with `[figure: step N]` gaps; runs/p27 is read again beside runs/p24 once 1.7.0 is out (docs/reviews/p27-s-report.md).
6. Clean-up through the ClearCache skill (list in item 2700's and 2500's notes; nothing by night that the skill does not mark safe).

## Waiting on Guy (only what blocks a step above)
- (night) The word to push `main` to GitHub for 1.7.0, typed by Guy in this project's chat. Another session passed on at 01:09 that Guy answered there: "Push, reales and uodate the page (readme) when done". A passed-on yes does not count here (Guy's rule), so nothing was pushed. The publish of the release is the second word.
- (night) Leave to publish the updated progress page (the online one is of 2026-12-24 19:43). Passed on the same way: "Yes, replace it". It blocks nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1903, 2000, 2100, 2400, 2500, 2510, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md
- Live rows on the Mac: runs/p25/i/live.sh, runs/p26/v/live.sh; dev core runs/p25/devcore-mac; PC job runs/p26/pcdev/up/job.sh
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
