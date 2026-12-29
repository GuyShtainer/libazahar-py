<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-29 21:00 (main loop; v1.14.0 is public, tag on 30c81f78, macOS and Windows cores lazpy.8 of v1.10.0, ABI 13, live protocol 12; main is ahead of GitHub, not pushed)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-4900: GitHub builds the Windows and Linux cores and runs the Windows tests, branch 51-core at d95aa211 | runs 52593185108, 52593188888, 52593187557 | main | all three end |
| laz-4500: the last Mac gates of the fixed core | runs/p51/fix/gates.sh, logs g-*.log there | main | it prints PASS or FAIL |
| laz-4500: release tools, scripts (runs/p51/rel) and texts of 1.15.0, new cores and Linux files together for the first time | .claude/worktrees/51-rel | ae64adb45a7eecef7 | runs/p51/rel-report.md is written |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-5100: text done and legally checked. After the 1.15.0 push: see that GitHub shows "Cite this repository", then close the item.
2. laz-500: an open ask of a user goes first, if one came in (its item file). None is open now.
3. laz-4500, laz-4900: the review fixes are merged (fbe2f1d7; runs/p51/fix/report.md). A new patch 0045 is made by hand: runs/p51/core/mkpatch.py would drop its fix.
4. Core lazpy.9: the Mac one is runs/p51/fix/core9; Windows and Linux come from the runs above, into runs/p51/ci-fix. runs/p51/core9 and runs/p51/ci are from before the fix.
5. Gates: Mac as above; on the Windows PC runs/p51/pcgate/pcgate.py once, inside the clone check of the release.
6. The release of 1.15.0 (laz-4500, laz-4600 part 2, laz-4900 part 2) with the scripts of runs/p51/rel (order in runs/p51/rel-report.md); the `shift` and `moved` test apps go to the PC clone check too. Push and publish without a question once the gates pass, then tell Guy. Delete branch 51-core on GitHub after it.
7. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.
8. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; it holds back only pip install. The steps: `docs/plans/phase-43.md` section 4, to be sent with the RealSteps skill.

## Pointers
- Items: docs/status/lazpy/1-in-progress/; notes and review nits left over: runs/p50/notes.md; the last release: docs/status/lazpy/5-done/5000-release-1-14-0.md and runs/p50 (scripts); a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Core gates: runs/p51/core/report.md, run.sh and gate.py there (they use worktree 51-core and the ABI 13 host in runs/p50/gh-mac: keep both until step 5 is done). Python side: runs/p51/py/report.md
- Shared with other projects: build-core/ here and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: D:/lazpy/p50/gh (the published 1.14.0, for the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50/clone, D:/lazpy/p8/p51-red.
- To clear with ClearCache once the fix lane is done: runs/p51/core/tmp. The release leftovers of 1.14.0 were cleared 2026-12-29 21:0x; the scripts that sat in them are in runs/p50/keep-scripts, notes in runs/p41/keep.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
