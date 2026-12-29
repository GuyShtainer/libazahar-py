<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 00:33 (main loop; v1.15.0 is public, tag on 4cb6d276, cores lazpy.9, ABI 14; 53-int = 9a4834fb, ABI 15)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5300: the newcomer test of the guide | worktree 53-int, runs/p53/53-new | a586df8ffb4ef6afc | its report (runs/p53/53-new/report.md) |
| laz-5500: release texts, gate and PC scripts | worktree 53-text | a50eb96af5a5a8796 | its report (runs/p53/53-text/report.md) |
| laz-5300: the one as-built review of everything joined | worktree 53-rev | a6f202cf5a50044e3 | its report (runs/p53/53-rev/report.md) |

## Next steps, in order
1. laz-5300: fix what the review calls a blocker and what the newcomer test shows; join 53-text.
2. Freeze the core once: version lazpy.10, core_pin, the worker's version check, NOTICES (mknotices), pins, the Mac, Windows and Linux builds; record
   tests/data/p11-golden.json again with the final test app (frame 1 is 90 ticks off, nothing else).
3. The full suite once, Windows and Linux through branch core-lazpy10-rc, the legal audit, release 1.16.0 (laz-5500; scripts runs/p53/rel, open points in its TODO.md).
   Guy's yes to push and publish stands for this project: main writes the word files itself and never asks.
4. The plan of laz-5400: both consoles' numbers are in and compared (`runs/p53/measured/FINDINGS.md`).
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.
6. laz-1900: M1, how long a saved state takes on a quiet Mac; with the next speed run.

## Waiting on Guy (only what blocks a step above)
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; it holds back only pip install. The steps: `docs/plans/phase-43.md` section 4, to be sent with the RealSteps skill.

## Pointers
- Plan `docs/plans/phase-53.md`; briefs `runs/p53/briefs/`; reports `runs/p53/53-*/report.md`; core candidate `runs/p53/cores/lazpy10-rc1.dylib`
- The last release: `docs/status/lazpy/5-done/5200-release-1-15-0.md`, scripts in runs/p51/rel; a fault in a release: `docs/plans/phase-27.md` section 8
- Shared with other projects: build-core/ here and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check (the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- To clear with ClearCache: runs/p51/core/tmp, the leftovers of runs/p53/53-k1, the worktrees of lanes that are taken in, worktrees rel51 and 51-core.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
