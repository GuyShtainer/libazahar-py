<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-29 22:13 (main loop; v1.14.0 is public, tag on 30c81f78, macOS and Windows cores lazpy.8 of v1.10.0, ABI 13, live protocol 12; main is ahead of GitHub, not pushed)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5200: release 1.15.0 | main checkout, on branch release-1.15.0 | main | it is public |
| laz-5300: facts, HOME and suspend | `runs/p53/facts/`, read-only | aad97fffaf348af8a | its report is there |
| laz-5300: facts, live loop and memory | `runs/p53/facts/`, read-only | a4093fdb09e243556 | its report is there |
| laz-5300: facts, Old 3DS against the real one | `runs/p53/facts/`, read-only | ab4b82d57cccd28c6 | its report is there |
| laz-5300: facts, newcomer with our guide | `runs/p53/facts/`, read-only | a5cf86769efadeacb | its report is there |
| laz-5300: facts, faults and network | `runs/p53/facts/`, read-only | a6da2931c638b4a05 | its report is there |
| laz-5300: facts, four extra needs | `runs/p53/facts/`, read-only | a5a4b2daba0910df5 | its report is there |

## Next steps, in order
1. laz-5200: the order is in runs/p51/rel-report.md, "Order of commands". Steps 0 to 4 are done, but GitHub's
   Linux test found one more open handle: first the cause (item laz-5200, last evidence line), then `bash runs/p51/rel/after-push.sh`, then step 6. Guy's yes to push and publish stands for this project: main
   writes `word-push` and `word-publish` itself and never asks.
2. laz-5200 step 4: put the numbers in for every `TODO(` of docs/release-notes/v1.15.0.md; step 6 beside it: the release-legal-audit agent (opus).
3. After the release: laz-5100 (see that GitHub shows "Cite this repository", close it), close laz-4500, 4600, 4900; delete the branches 51-core
   and release-1.15.0 on GitHub.
4. laz-500: the ask in runs/p51/ask-old3ds.md (Old 3DS in the emulator against a real one); one message back to the session "Bw2-3ds".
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
