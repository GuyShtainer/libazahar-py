<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-29 08:24 (main loop; v1.13.0 is public, tag on 86105043, core lazpy.8 of v1.10.0, ABI 13, live protocol 11; main has 12)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-4100: `hunt --map` is built (41-b, 15ce716d) and read; a hand run on two real apps from the lane | runs/p41/map-hand.sh, result runs/p41/map-hand.run | main | MAP-HAND-RC 0 and the pictures agree → merge 41-b, remove the lane; else fix |
| laz-4200, laz-4600: scene player, then gate G2 (430 quiet pieces), then `compare` and `speed` | brief runs/p41/briefs/42-46.md, worktree 42-a | a25514345f2826128 | G2 handed back → main decides command or fallback, sends it on to steps 4 and 5 |
| laz-4300: package done and proven on the Mac and Windows; left: legal audit on the 1.14.0 files, then Guy's account steps, then TestPyPI | item file | main | the release round of 1.14.0 |
| laz-4700: the joined main is checked (runs/p41/golden-main.sh, fast.sh), then pushed; GitHub runs test-linux and test-windows on it | main checkout; runs/p41/ci-wait.sh main SHA | main | green → G5 is met; red → read the log. Worktree 47-a is merged and can go |
| laz-4700: released files for Linux (steps C, D) | brief runs/p41/briefs/47-CD.md, worktree 47-c | af258bcea7d14e712 | handed back → main reviews, pushes the lane, starts its jobs in the order of the report |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-500: an open ask of a user goes first, if one came in (its item file). None is open now.
2. Roadmap 6 (`docs/plans/roadmap-6.md`), seven ideas, Guy said yes to all on 12-29: no question to him. Now round 2: 41-b part 2 and 42-a (phase 42 and 46 part 1), then one opus as-built review with 43 and 49 part 1.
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
