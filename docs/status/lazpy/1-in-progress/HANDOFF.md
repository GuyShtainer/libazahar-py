<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-29 09:36 (main loop; v1.13.0 is public, tag on 86105043, core lazpy.8 of v1.10.0, ABI 13, live protocol 11; main has 12)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-4200, laz-4600: gate G2 missed on Quiet, so `compare` without a verdict (plan 42 section 4, fallback), then speed watch part 1 | brief runs/p41/briefs/42-46.md, report runs/p41/42-a-report.md, worktree 42-a | a25514345f2826128 | lane handed back green → main merges, then the as-built review |
| laz-4300: package done and proven on the Mac and Windows; left: legal audit on the 1.14.0 files, then Guy's account steps, then TestPyPI | item file | main | the release round of 1.14.0 |
| laz-4700: G5 is met; a second test-linux run with the hunter, map and call log tests | run id in runs/p41/linux2.id | main | green → the "Linux not yet" texts (list in the item); red → read the log |
| laz-4700, gate G6: released files for Linux are merged; GitHub runs core-linux and host-bin, then linux-released with their run ids | run ids in runs/p41/g6.ids; order in runs/p41/47-c-report.md | main | all three green → stage them for 1.14.0; red → fix (they have never run before) |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-500: an open ask of a user goes first, if one came in (its item file). None is open now.
2. Roadmap 6 (`docs/plans/roadmap-6.md`), seven ideas, Guy said yes to all on 12-29: no question to him. Now round 2: 42-a (phase 42 and 46 part 1); `hunt --map` and the Linux files' tools are on main, then one opus as-built review with 43 and 49 part 1.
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
