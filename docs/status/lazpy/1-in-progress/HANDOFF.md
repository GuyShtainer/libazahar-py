<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 17:29 SLOWSTOP DONE (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
Nothing. No lane is open; local main holds everything. v1.6.0 is staged from f7705935 but not published (no tag, no draft); GitHub's main is c97d5047.

## Next steps, in order
1. Fix the test hook that fires too early (item 1700, evidence of 2026-12-23, "cause of the verdict test's 180 s"): in examples/verdict.py the freeze after LAZ_VERDICT_STOP_AFTER
   must wait until the first frames have run. Look at the kill hook beside it too. Proof: tests/python/test_verdict_live.py green, and once with the freeze forced
   into the first frame, red on the old hook. Afterwards no stopped worker may be left (`pgrep -fl libazahar`, state T in `ps`).
2. Finish the three red Mac rows, with `sh tools/maclock.sh take <lane>` held. No bound is loosened. Load was 42 to 82 on 2026-12-23, so if it isn't under 10,
   use the fallback S9 in docs/plans/phase-14.md section 4 (row 9a) instead of waiting for hours.
   - Row 5: `bash runs/p17/main/f2-quiet.sh > runs/p17/main/f2q.sum` (two state times were red: 5.32 and 5.55 s, bound 2.5).
   - Row 9a: the clone had 2 failed of 1730 (test_state_boot 9.45 s, and the verdict test), and its skips check did not run. Make runs/p17/clone/main.bundle again from
     main, then `sh runs/p17/clone/mac.sh 9a`: 78 minutes with the build at that load.
   - Row 9c: `sh runs/p17/clone/mac.sh 9c` had 1 failed (test_state_boot 3.43 s).
3. Then the last commit, `sh runs/p17/stage.sh` (only the build-files line of SHA256SUMS may change) and `sh runs/p17/pre.sh runs/p17/pre3 < runs/p16/bin/needles.txt`.
   No commit between that and the tag. A change in core/, host/, the Makefile, NOTICES or the release notes needs a new look by the release-legal-audit agent first.
4. Row 12: `bash runs/p17/push.sh v1.6.0`, `bash runs/p17/publish.sh draft`, then `bash runs/p17/publish.sh go`. The refusals were tried on 2026-12-23, the real run was not.
5. Row 13: the checks on the tag (docs/plans/phase-14.md section 4), the PC clone from GitHub, and the publish commit P3 (its list is in item 1700, line "row 11").
6. Row 14: ask Guy about switching the PC's shared install to the release build. Message both projects that use it before any switch; until then never overwrite the main checkout's
   build-core/ (another project's PC jobs compare build.inputs with it). Then hours, items 1700 and 1660 to 5-done, ClearCache for runs/p17 and worktree rel17.
7. Gen3D wasn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
Granted (Guy 2026-12-23, words in item 1700): push libazahar-py main and publish v1.6.0 after the audit, which passed. Not granted: the PC's shared
install on the release build, deleting remote branches. The PC folders to leave alone are in docs/briefs/p17-pc.md; no PC restart before asking 3DS-MCP.
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
Nothing blocks. A quiet hour on the Mac would help step 2. Ask later: move the PC's shared install to the v1.6.0 build; delete GitHub's branches linux-ci and p9 after
the tag; why Windows Explorer on the PC grew to 52.8 GB twice in two days; brew unpin openssl@3 (only after the release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md, docs/status/lazpy/1-in-progress/1660-amiitool-notice.md (credits).
- Plan: docs/plans/phase-17.md (differences and order), docs/plans/phase-14.md section 4 (the steps), audit runs/reviews/release-legal-audit-v1.6.0.md.
- Release core: .claude/worktrees/rel17/build-core/azahar_lazpy_libretro.dylib (sha256 0451569e...). live-remote-out/ in the repo root is another project's; leave it.
- Mac clone results: runs/p17/clone/mac/clone.log, pytest1.log, runs/p17/clone/sim.out; the frozen worker's stack: runs/p17/clone/verdict-hang/sample.txt.
- PC inputs with sums: runs/p17/pc-inputs.txt; test app sums: runs/p17/main/testapps.txt; the clone job's sums: runs/p17/pc9b/sums.txt.
- Counts the release cores must reach: docs/status/lazpy/5-done/1600-phase-16-guest-devices.md; the way back on the PC's shared install: its evidence of 2026-12-23 11:04.
- Release commands: docs/map/runners.md lines 41 to 96. Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
