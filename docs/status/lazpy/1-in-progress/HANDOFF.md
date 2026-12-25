<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 02:25 (main loop, night mode since 00:53)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2500: the repaired tests on the lazpy.6 release core (sha 25057cda…); waits for the Mac lock, which another project holds | worktree `core-180`, runs/p27/fixed.sh, log runs/p27/fixed/log there | main | it prints "rc" |
| laz-2510: fix for a repeated TCP connect (core patch 0041): Windows proven, now widened to a refused connect on every host; brief `docs/briefs/p25-connect.md` | worktree `p25-c`, output runs/p25/connect | a736f756e0ac898e6 | its report /tmp/libazahar-py-p25-c-report.md is finished |

Branch tips: `p26` 00906f14 (holds `p25` 7c5567d9 and `main` up to c5ee3b6e), `p26-v` 4f2eb3c0, `p25-c` 5fff3eb3; `core-180` stands on 00906f14, its core and host files are those of a87705bf. Old tips before the history clean-up: refs/backup/p24/<branch>. Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. laz-2500: read runs/p27/fixed/log in `core-180`. Only test_state_boot may be red there (a time bound under load). The full gates of 02:20 are read (item 2500).
2. laz-2510 reports: read the diff and the after words of both machines, file the report in docs/reviews, merge `p25-c` into `p26`. Then one opus as-built look at the final patch, the legal look at 0041 and the licence sweep. Tell the asking session (BW2-3DS) the result.
3. After that merge the Mac release core of lazpy.6 is made again in `core-180` (patch series changes; 18 to 25 minutes), then runs/p27/after-build.sh: gates and full suite on the final tree. Until then keep the present build-core folder and patched tree there.
4. The shipped Windows core comes only from GitHub's core-win64 job (phase 27); the PC rows of phases 25 and 26 are green on the PC's own core (17 and 14 passed).
5. When the load is under 10 (51 at 02:24): gate_f2's two time bounds and test_state_boot; the old and new host's picture cost (closes laz-1903), runs/p20/lv/v4_cost.py (closes laz-2000), tools/rewind_cost.py (closes laz-2100), tools/speed_table.py lazpy.5 against lazpy.6 (laz-2500). Figures go to docs/research/phase-19-measurements.md.
6. Phase 24, only after Guy's own push word: write runs/p24/word-push, `bash runs/p24/push.sh p1`, then docs/plans/phase-24.md steps 6 to 14 and docs/reviews/p24-scripts-report.md. Never push with --all or --mirror; delete the refs/backup/p24 refs once the push is confirmed. A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md. **`p25` and `p26` do not go into `main` before 1.7.0 is out.**
7. Phase 27: notes of 1.8.0 in `p26` with `[figure: step N]` gaps; add the connect fix to them; runs/p27 is read again beside runs/p24 once 1.7.0 is out (docs/reviews/p27-s-report.md).
8. Clean-up through the ClearCache skill (list in item 2700's and 2500's notes; nothing by night that the skill does not mark safe).

## Waiting on Guy (only what blocks a step above)
- (night) The word to push `main` to GitHub for 1.7.0, typed by Guy in this project's chat. Another session passed on at 01:09 that Guy answered there: "Push, reales and uodate the page (readme) when done". A passed-on yes does not count here (Guy's rule), so nothing was pushed. The publish of the release is the second word.
- (night) Leave to publish the updated progress page (the online one is of 2026-12-24 19:43). Passed on the same way: "Yes, replace it". It blocks nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1903, 2000, 2100, 2400, 2500, 2510, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md
- Live rows on the Mac: runs/p25/i/live.sh, runs/p26/v/live.sh; dev core runs/p25/devcore-mac; PC job runs/p26/pcdev/up/job.sh
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
