<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-30 00:10 (main loop; v1.15.0 is public, tag on 4cb6d276, cores lazpy.9, ABI 14)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-5300 L2, second part: app events, HOME held, network switch in Python | worktree 53-l2, branch 53-l2b | a7880ed1d28dc22cc | its report; then into 53-int |
| laz-5300: trial core builds for Windows and Linux | GitHub, branch core-lazpy10-rc | main | both runs end |

## Next steps, in order
1. laz-5300: join 53-l2b on 53-int (`git diff --binary 6576d515 53-l2b | git apply --index --3way`), then L3's second part (agent ac96735b76cfee8c3): command
   line and live verbs for events, resume, close-app, net, --stay, --home hold, --net, --app-memory; also live inject before the first frame is refused, a help
   row for turning the short start text off, a clear text for backtrace() right after a reboot.
2. L4 (a4b21d8763ae7b72a): the guide's part for lazpy.10; the test app's jump key without a HOME Menu.
3. A newcomer test, one opus as-built review, then the core is frozen (version, NOTICES, pins, three builds), the full suite once, the legal audit, release 1.16.0.
   Guy's yes to push and publish stands for this project: main writes the word files itself and never asks.
4. Compare the Old model with a real Old 3DS when its file is there (`runs/p53/measured/`); then the plan of laz-5400.
5. laz-4300: rebuild the wheel from the 1.15.0 tag, a clean legal audit, then the accounts, TestPyPI, PyPI.
6. laz-1900: M1, how long a saved state takes on a quiet Mac; with the next speed run.

## Waiting on Guy (only what blocks a step above)
- Two presses on the Old 3DS to start the measuring app (the console project has the steps).
- PyPI and TestPyPI accounts and a few GitHub clicks, about 15 minutes; it holds back only pip install. The steps: `docs/plans/phase-43.md` section 4, to be sent with the RealSteps skill.

## Pointers
- Plan `docs/plans/phase-53.md`; briefs `runs/p53/briefs/`; reports `runs/p53/53-*/report.md`; core candidate `runs/p53/cores/lazpy10-rc1.dylib`
- The last release: `docs/status/lazpy/5-done/5200-release-1-15-0.md`, scripts in runs/p51/rel; a fault in a release: `docs/plans/phase-27.md` section 8
- Shared with other projects: build-core/ here and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change.
- On the PC stay: the published 1.15.0 of the install check (the next release's state check), D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red.
- To clear with ClearCache: runs/p51/core/tmp, the leftovers of runs/p53/53-k1, the worktrees of lanes that are taken in, worktrees rel51 and 51-core.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
