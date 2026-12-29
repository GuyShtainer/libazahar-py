<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-29 22:59 (main loop; v1.14.0 is public, tag on 30c81f78, macOS and Windows cores lazpy.8 of v1.10.0, ABI 13, live protocol 12)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5200: release 1.15.0 | main checkout, on branch release-1.15.0 | main | it is public |
| laz-5300 L1: quiet crashes, errors that name the place | worktree 53-l1 | affc0b40c1999c904 | its report; then merge --squash |
| laz-5300 L2: reboot, faults, picture | worktree 53-l2 | a7880ed1d28dc22cc | its report |
| laz-5300 L3: live and command line | worktree 53-l3 | ac96735b76cfee8c3 | its report; A9 needs L2 |

## Next steps, in order
1. laz-5200: the order is in runs/p51/rel-report.md, "Order of commands". Steps 0 to 5 are done; the first legal audit (`runs/p51/audit.md`) asked for other wording in the
   records. Now: stage.sh, pre.sh, installs.sh, the audit's re-check, push p2, ci-gate.sh (both test workflows on HEAD), release-all.sh, steps 9 and 10. Guy's yes to push and
   publish stands for this project: main writes the word files itself and never asks.
2. laz-5300: L4 steps 1 to 3 are done (53-l4 at 06d3c3fe, agent a4b21d8763ae7b72a goes on with the guide once L1 to L3 are in). K1 (brief `runs/p53/briefs/K1.md`, sonnet) when no install runs; K2 after K1's clone is ready; slice A after L1 to L4 are merged.
3. After the release: laz-5100 (see that GitHub shows "Cite this repository", close it), close laz-4500, 4600, 4900; delete the branches 51-core,
   51-fd-diag and release-1.15.0 on GitHub.
4. laz-5300: compare the Old model with a real console once its numbers are in (`runs/p53/facts/measure-ask.md`); more in `runs/p53/private-notes.md`.
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.
6. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
Notes: patch 0045 has a part made by hand, runs/p51/core/mkpatch.py would drop it. The Mac gates of the fixed core passed 21:12 (runs/p51/fix/g-*.log).

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; it holds back only pip install. The steps: `docs/plans/phase-43.md` section 4, to be sent with the RealSteps skill.

## Pointers
- Items: docs/status/lazpy/1-in-progress/; notes and review nits left over: runs/p50/notes.md; the last release: docs/status/lazpy/5-done/5000-release-1-14-0.md and runs/p50 (scripts); a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Core gates: runs/p51/core/report.md, run.sh and gate.py there (they use worktree 51-core and the ABI 13 host in runs/p50/gh-mac: keep both until step 5 is done). Python side: runs/p51/py/report.md
- Shared with other projects: build-core/ here and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: D:/lazpy/p50/gh (the published 1.14.0, for the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50/clone, D:/lazpy/p8/p51-red.
- To clear with ClearCache once the fix lane is done: runs/p51/core/tmp. The release leftovers of 1.14.0 were cleared 2026-12-29 21:0x; the scripts that sat in them are in runs/p50/keep-scripts, notes in runs/p41/keep.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
