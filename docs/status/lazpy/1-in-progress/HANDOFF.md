<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-29 21:00 (main loop; v1.14.0 is public, tag on 30c81f78, macOS and Windows cores lazpy.8 of v1.10.0, ABI 13, live protocol 12; main is ahead of GitHub, not pushed)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-4500, laz-4900: the review's fixes, core and Python, new Mac core | .claude/worktrees/51-core | a5f87151a1fcc3bd9 | runs/p51/fix/report.md is written |
| laz-5100: legal check of the credit wording (read-only) | main | a5ae135c6eb695d32 | it answers |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-5100: the text is in README, CITATION.cff and USING.md; put in what the legal check asks for, then close the item. It goes public with the 1.15.0 push.
2. laz-500: an open ask of a user goes first, if one came in (its item file). None is open now.
3. laz-4500, laz-4900: the review's fixes. It runs; read its report, merge 51-core. Brief: runs/p51/briefs/51-fix.md (one core fix, two in Python, guide text; docs/reviews/p51-as-built.md). The verdict was "ship with changes", no blocker.
4. Build core lazpy.9 again with that fix: the Mac in an own tree (LAZ_ROOT, never the main checkout's build-core/), Windows and Linux on GitHub from branch 51-core, as runs 52505297750 and 52505302438. The files in runs/p51/core9 and runs/p51/ci are from before the fix.
5. Gates of the new build: on the Mac the 1-tick loop, runs/p51/pcgate/pcgate.py and the instruction count of G3c; on the Windows PC pcgate.py once, inside the release's clone check.
6. The release of 1.15.0 (laz-4500, laz-4600 part 2, laz-4900 part 2) with copies of the runs/p50 scripts; the `shift` and `moved` test apps go to the PC clone check too. Push and publish without a question once the gates pass, then tell Guy. Delete branch 51-core on GitHub after it.
7. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.
8. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.

## Waiting on Guy (only what blocks a step above)
- Progress page not republished since before 2026-12-29 (the publish was refused, "needs its own approval"): his yes, then `~/.claude/bin/republish.sh --apply --overwrite docs/progress.html` with the URL in docs/status/README.md. The committed page is current.
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; it holds back only pip install. The steps: `docs/plans/phase-43.md` section 4, to be sent with the RealSteps skill.

## Pointers
- Items: docs/status/lazpy/1-in-progress/; notes and review nits left over: runs/p50/notes.md; the last release: docs/status/lazpy/5-done/5000-release-1-14-0.md and runs/p50 (scripts); a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Core gates: runs/p51/core/report.md, run.sh and gate.py there (they use worktree 51-core and the ABI 13 host in runs/p50/gh-mac: keep both until step 5 is done). Python side: runs/p51/py/report.md
- Shared with other projects: build-core/ here and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: D:/lazpy/p50/gh (the published 1.14.0, for the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50/clone, D:/lazpy/p8/p51-red.
- To clear with ClearCache at the start of the next session (about 960 MB, release leftovers): runs/p50/{pre,clone-mac,pc-pay,pc-pay2,stage1}, runs/p41/{hand-cs/*/{old,new},map-hand,nin}, runs/p51/core/tmp; the scan of 2026-12-29 was stopped before it listed anything.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
