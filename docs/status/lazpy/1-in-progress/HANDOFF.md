<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-29 07:37 (main loop; v1.13.0 is public, tag on 86105043, core lazpy.8 of v1.10.0, ABI 13, live protocol 11)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-4100: explorer trial, gate G1 (brief runs/p41/briefs/41-A.md) | runs/p41/trial, Mac lock | ab8eb517a1cf14c48 | it reports G1 |
| laz-4300: fetch and the wheel are on main; next the same on Windows, from the built wheel (runs/p41/43-ab/dist) | running: runs/p41/43-pc/job.sh, result runs/p41/43-pc.run | main | both print ok |
| laz-4700: GitHub's Linux job builds the test apps itself, first real run | branch 47-a on GitHub, run 52456262938 | main | the run ends: green → 47 B, merge; red → fix in worktree 47-a |
| laz-4900: Rev 1 of the plan for both consoles, after its review (runs/p41/review-49.md) | runs/p41/plans/phase-49.md | a67f82bbd91faba16 | it reports; then file the plan and start 49-A after 43-AB is merged |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-500: an open ask of a user goes first, if one came in (its item file). None is open now.
2. Roadmap 6 (`docs/plans/roadmap-6.md`), seven ideas, Guy said yes to all on 12-29: no question to him. After round 1: 41 A2 and step T (one small lane), 47 B, then round 2 as in its section 5.
   The plan for laz-4900 is reviewed; its part A joins 1.14.0. Guy 12-29 on the audit of 47-a's test apps: "Skip legal check" (that one check only; the release and PyPI audits stay).
3. 1.14.0: explorer, comparison, speed watch part 1, pip install, both consoles part 1, Linux if green. 1.15.0: one new core for which code ran, busy ticks and the New 3DS's fast mode.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. On the PC stay: D:/lazpy/p40/gh (the published 1.13.0, for the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-* (the live install is in C:/lazpy/STAMP.json), everything of other projects.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; it holds back only pip install. The steps: `docs/plans/phase-43.md` section 4, to be sent with the RealSteps skill.

## Pointers
- Items: docs/status/lazpy/1-in-progress/; the review: docs/reviews/p41-47-review.md; notes: runs/p41/notes.md; the last release: docs/status/lazpy/5-done/4000-phase-40-release-1-13-0.md and runs/p40/notes.md (the scripts to copy for the next one); a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
