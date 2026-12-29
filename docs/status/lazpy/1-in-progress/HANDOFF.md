<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-29 10:08 (main loop; v1.13.0 is public, tag on 86105043, core lazpy.8 of v1.10.0, ABI 13, live protocol 11; main has 12)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-4200, laz-4600, laz-4100, laz-4300, laz-4700, laz-4900 part 1: all merged; one opus as-built review of them together | brief runs/p41/briefs/review-asbuilt.md, result runs/p41/review-asbuilt.md | a30376d84804f0d57 | the review is in → main fixes the findings, then the release round |
| laz-4300: package done and proven on the Mac and Windows; left: legal audit on the 1.14.0 files, then Guy's account steps, then TestPyPI | item file | main | the release round of 1.14.0 |
| laz-4700: G5 and G6 are met, the texts are changed; left: staging in the release round | order in runs/p41/47-c-report.md | main | 1.14.0 is out |
| laz-4200: `compare` and `speed` as commands on the two real apps | runs/p41/hand-cs.sh, runs/p41/hand-cs/ | main | rc 0 and the pictures looked at → Evidence |
| laz-5000: the 1.14.0 release round; notes drafted | item file | main | the review's fixes are in → copy runs/p40 to runs/p50, stage |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-500: an open ask of a user goes first, if one came in (its item file). None is open now.
2. Roadmap 6 (`docs/plans/roadmap-6.md`), seven ideas, Guy said yes to all on 12-29: no question to him. All parts of 1.14.0 are on main; now the one as-built review, then the release round.
   laz-4900 part A is on main for 1.14.0; its part 2 is for 1.15.0 (step C1 first, on the PC). Guy 12-29 on the audit of 47-a's test apps: "Skip legal check" (that one check only; the release and PyPI audits stay).
3. 1.14.0: `hunt --map`, comparison, speed watch part 1, pip install, both consoles part 1, Linux if green. 1.15.0: one new core for which code ran, busy ticks and the New 3DS's fast mode.
4. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
5. On the PC stay: D:/lazpy/p40/gh (the published 1.13.0, for the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-* (the live install is in C:/lazpy/STAMP.json), everything of other projects.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; it holds back only pip install. The steps: `docs/plans/phase-43.md` section 4, to be sent with the RealSteps skill.

## Pointers
- Items: docs/status/lazpy/1-in-progress/; the review: docs/reviews/p41-47-review.md; notes: runs/p41/notes.md; the last release: docs/status/lazpy/5-done/4000-phase-40-release-1-13-0.md and runs/p40/notes.md (the scripts to copy for the next one); a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
