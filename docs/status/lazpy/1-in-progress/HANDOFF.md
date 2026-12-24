<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-24 17:56 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-1700, main: publishing v1.6.0 (step 1 below; GitHub's runs on 778ab2f2 are read). If this line is still here in a new session, look first at `gh release view v1.6.0` and `git ls-remote --tags origin`.

## Next steps, in order
1. First read GitHub's test runs on main at 778ab2f2 (`gh run list`): they had just started when this session ended, and must be green.
   Then publish v1.6.0 (Guy's yes is in item 1700). Commit everything first, then no commit until the tag:
   `sh runs/p17/stage.sh` (only the build-files line of SHA256SUMS may change), `sh runs/p17/pre.sh runs/p17/pre3 < runs/p16/bin/needles.txt` (the known 37 history hits
   are the only FAIL allowed), `bash runs/p17/push.sh v1.6.0`, `bash runs/p17/publish.sh draft`, `bash runs/p17/publish.sh go`. The refusals were tried, the real run was not.
   A change in core/, host/, the Makefile, NOTICES or the release notes needs a new look by the release-legal-audit agent first.
2. The publish commit P3: `python3 -I runs/p17/p3.py '<Mac clone result, from item 1700>'` writes the texts in README, STATUS, docs/CI.md and the CI example. Read the diff, run the docs
   tests, commit, push with push.sh.
3. Row 13, the checks on the tag (docs/plans/phase-14.md section 4): run the workflows test-windows-live and macos-live on v1.6.0 with `host: release`, then `host: build`.
4. When the PC is on again (Guy shut it down on 2026-12-23): the PC's fresh clone from GitHub at v1.6.0, `clone_check --no-build`. Ask 3DS-MCP before any PC restart.
5. Row 14: ask Guy about switching the PC's shared install to the release build. Message both projects that use it before any switch; until then never overwrite the main checkout's
   build-core/ (another project's PC jobs compare build.inputs with it). Then hours, items 1700 and 1660 to 5-done, ClearCache for runs/p17 and worktree rel17.
6. Gen3D wasn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
Granted (Guy 2026-12-23, words in item 1700): push libazahar-py main and publish v1.6.0 after the audit, which passed. Not granted: the PC's shared
install on the release build, deleting remote branches. The PC folders to leave alone are in docs/briefs/p17-pc.md; no PC restart before asking 3DS-MCP.
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
Nothing blocks. Ask later: move the PC's shared install to the v1.6.0 build; delete GitHub's branches linux-ci and p9 after
the tag; why Windows Explorer on the PC grew to 52.8 GB twice in two days; brew unpin openssl@3 (only after the release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Items: docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md, docs/status/lazpy/1-in-progress/1660-amiitool-notice.md (credits).
- Plan: docs/plans/phase-17.md (differences and order), docs/plans/phase-14.md section 4 (the steps), audit runs/reviews/release-legal-audit-v1.6.0.md.
- Release core: .claude/worktrees/rel17/build-core/azahar_lazpy_libretro.dylib (sha256 0451569e...). live-remote-out/ in the repo root is another project's; leave it.
- Mac clone results: runs/p17/clone/full9a.sum (whole suite) and parts-9c.sum (runner simulation); logs in runs/p17/clone/mac/parts-9a and parts-9c. Repeat: runs/p17/clone/full9a.sh, 6 minutes.
- PC inputs with sums: runs/p17/pc-inputs.txt; test app sums: runs/p17/main/testapps.txt; the clone job's sums: runs/p17/pc9b/sums.txt.
- Counts the release cores must reach: docs/status/lazpy/5-done/1600-phase-16-guest-devices.md; the way back on the PC's shared install: its evidence of 2026-12-23 11:04.
- Release commands: docs/map/runners.md lines 41 to 96. Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
