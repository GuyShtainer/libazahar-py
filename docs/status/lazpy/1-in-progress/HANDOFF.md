<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 14:49 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Item | Where | Agent id | Stops when |
|---|---|---|---|---|
| Release v1.6.0, row 3m: GitHub's four test runs on the corrected P1 (origin/main; the first P1 e6d9e020 was red in test-windows and test, both fixed) | laz-1700 | GitHub; `bash runs/p17/ci-wait.sh <sha> runs/p17/ci-p1b.txt` | main | all four green, test-windows-live says `RESULT: PASS` |
| Release v1.6.0, row 4c: the Mac release core, built at P1 in a separate checkout | laz-1700 | .claude/worktrees/rel17 (Mac lock lane rel17), build-core/build.log and build.exit there | main | build.exit says 0; then release the Mac lock |

Cores lazpy.5 (dev builds): Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll, also on the PC's shared install.
live-remote-out/ in the repo root belongs to another project's runs; leave it.

## Next steps, in order
1. P1 = the commit origin/main is at (the push that fixed e6d9e020's two red runs, item 1700). The Mac core was built at e6d9e020; no core input changed since.
2. All four runs green: plan rows 4a to 14, in order. 4a and 4b are dispatched at P1 (attestations are permanent), so main on GitHub stays at P1 until both have started.
3. The release core lives in .claude/worktrees/rel17, not in the main checkout: another project needs the PC to keep matching build-core/build.inputs
   (its PC runs last into the evening of 12-23). Never overwrite the main checkout's build-core/ before the PC install moves. Gates take LAZ_CORE and
   `--build-dir` from rel17; staging takes LAZ_REL_CORE, LAZ_REL_INPUTS, LAZ_REL_BUILD, or runs inside rel17 at the release commit (tools/release_check.py:63 and :285 look in <repo>/build-core).
4. PC inputs with sums: runs/p17/pc-inputs.txt. The test apps go to the PC after row 5 rebuilds them.
5. runs/p17/pre.sh is ready for row 10; rows 9a and 9b pass `--p16-apps` and `--old4-core`.
6. At row 12 ask Guy about switching the PC's shared install to the release build. Message both users of the install before a switch.
7. Gen3D isn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
Granted (Guy 2026-12-23, words in item 1700): push libazahar-py main and publish v1.6.0, only after the audit. Not granted: the PC's shared
install on the release build, deleting remote branches. On the PC leave D:/lazpy/build/rosalina-mcp and D:/lazpy/tools alone; no restart
before asking 3DS-MCP. Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
Nothing blocks. Ask later: move the PC's shared install to the v1.6.0 build; delete GitHub's branches linux-ci and p9 after the tag; why
Windows Explorer on the PC grew to 52.8 GB twice in two days; brew unpin openssl@3 (only after the release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Plan: docs/plans/phase-17.md (differences and order), docs/plans/phase-14.md section 4 (the steps), review docs/reviews/p17-review.md.
- Items: docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md, docs/status/lazpy/1-in-progress/1660-amiitool-notice.md (credits).
- Counts the release cores must reach: docs/status/lazpy/5-done/1600-phase-16-guest-devices.md; the way back on the PC's shared install: its evidence of 2026-12-23 11:04.
- Release commands: docs/map/runners.md lines 41 to 96. Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
