<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 15:30 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Item | Where | Agent id | Stops when |
|---|---|---|---|---|
| Release v1.6.0, rows 4a and 4b: GitHub builds the Windows core and both host binaries from P1 = c97d5047 (origin/main) | laz-1700 | core-win64 51344021098, host-bin 51344027476; waiter `bash runs/p17/build-wait.sh runs/p17/builds.txt 51344021098 51344027476` (starts host-bin again when no Mac runner was free) | main | both green |
| Release v1.6.0, row 5: gate_f2 again on a quiet Mac; every other Mac gate passed | laz-1700 | runs/p17/main/f2-quiet.sh, result in f2q.sum (waits up to 5 hours for a load under 10) | main | `f2q rc 0` |

The release core is .claude/worktrees/rel17/build-core/azahar_lazpy_libretro.dylib (sha256 0451569e...). live-remote-out/ in the repo root belongs to another project's runs; leave it.

## Next steps, in order
1. gate_f2's state time was 5.3 and 5.6 s (bound 2.5) at load 87; no bound is loosened. If the script gives up (exit 7), start it again or use the fallback
   for a Mac that stays busy: S9 in docs/plans/phase-14.md section 4, row 9a.
2. Both builds green: artifacts to runs/p17/attested, runs/p17/host-win and runs/p17/host-mac; verify each with `gh attestation verify`; read gate_f2.txt, compare build.inputs with
   rel17's, and read the credits (amiitool, bimg, glslang) in NOTICES-windows-x64.md. GitHub's main stays at c97d5047 until both have started; local commits are fine.
3. Rows 6 and 7: dispatch lane pc17 (sonnet), brief docs/briefs/p17-pc.md, with BASE = local main and the DLL's sha256. 3DP's long PC run is done; two small lanes of its may hold one copy each, so the lane counts all copies before each start.
4. Row 8: `tools/mkrelease.sh --inherit v1.0.0 --win-artifact ... --host-artifact-win ... --host-artifact-mac ... --out runs/release/v1.6.0` with LAZ_REL_CORE, LAZ_REL_INPUTS and LAZ_REL_BUILD
   from rel17; then `python3 -I runs/p17/pins.py` (dry run passed), docs/CI.md:53, commit, restage. tools/release_check.py:63 and :285 look in <repo>/build-core, so check with a repo that links rel17's.
5. Rows 9 to 14 as in docs/plans/phase-17.md: clones pass `--p16-apps` and `--old4-core`; row 10 is runs/p17/pre.sh; row 11 audits the staged files; pushes go through runs/p17/push.sh <tag>.
6. Never overwrite the main checkout's build-core/ before the PC install moves (another project's PC jobs compare build.inputs with it). At row 12 ask Guy about switching the PC's
   shared install to the release build, and message both users of the install before a switch.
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
- PC inputs with sums: runs/p17/pc-inputs.txt; test app sums: runs/p17/main/testapps.txt.
- Counts the release cores must reach: docs/status/lazpy/5-done/1600-phase-16-guest-devices.md; the way back on the PC's shared install: its evidence of 2026-12-23 11:04.
- Release commands: docs/map/runners.md lines 41 to 96. Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
