<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-29 13:17 SLOWSTOP (main loop; v1.14.0 is public, tag on 30c81f78, macOS and Windows cores lazpy.8 of v1.10.0, ABI 13, live protocol 12)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-4300: the code is out; left: rebuild the wheel, compare it with the audited one, then the accounts, TestPyPI, PyPI | item file; runs/p50/audit.md | main | the wheel is compared; then it waits for the accounts |
| laz-4500, laz-4600, laz-4900: all merged on main (69f29ac8, host 14); the one opus as-built review of phases 45, 46 part 2 and 49 part 2 runs | brief runs/p51/briefs/51-review.md, its report runs/p51/review/report.md | aa3dcf37c1f1aff4f | the report is written and its findings are acted on |
| laz-4900: core lazpy.9 built for release: Mac (done, kept in runs/p51/core9; build-core/ holds lazpy.5 for the other projects), Windows and Linux on GitHub from branch 51-core (runs 52505297750, 52505302438) | runs/p51/core/report.md | main | all three are built, downloaded to runs/p51/ci; left: G3a, R2 and M5 once on the Windows PC after the review, and G3c on a quiet Mac |
| SlowStop is on: these finish, nothing new starts. Quiet speed run of the new core (background task bm68sm8hy), then one try of the Windows check on the Mac (bk50m1wju, waits for the Mac lock) | laz-4900; runs/p51/core/quiet-g3bc.log, runs/p51/pcgate/mac.log | main | both logs end with an rc line |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-500: an open ask of a user goes first, if one came in (its item file). None is open now.
2. After the review: the release of 1.15.0 with copies of the runs/p50 scripts; the `shift` and `moved` test apps go to the PC clone check too.
3. 1.15.0: one new core for which code ran (laz-4500), busy ticks (laz-4600 part 2) and the New 3DS's fast mode (laz-4900 part 2). No question to him.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. On the PC stay: D:/lazpy/p50/gh (the published 1.14.0, for the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-* (the live install is in C:/lazpy/STAMP.json), everything of other projects.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; it holds back only pip install. The steps: `docs/plans/phase-43.md` section 4, to be sent with the RealSteps skill.

## Pointers
- Items: docs/status/lazpy/1-in-progress/; the review: docs/reviews/p41-47-review.md; notes: runs/p50/notes.md; the last release: docs/status/lazpy/5-done/5000-release-1-14-0.md and runs/p50 (the scripts to copy for the next one); a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
