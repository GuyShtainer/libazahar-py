<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 16:13 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Item | Where | Agent id | Stops when |
|---|---|---|---|---|
| Release v1.6.0, row 7: the runner simulation on the PC (row 6 is all green) | laz-1700 | brief docs/briefs/p17-pc.md; logs runs/p17/pc/logs, report runs/p17/pc-report.md | a9b752055aa052161 | its report |
| Release v1.6.0, row 9b: fresh clone of the staged release on the PC, waits for the PC lock, then about an hour | laz-1700 | runs/p17/pc9b/clone.sh (sent with runs/p8/bin/pc to p17-9b), output runs/p17/clone/pc.out | main | `clone_check rc 0` in pc.out |
| Release v1.6.0, rows 9a and 9c: fresh clone and runner simulation on the Mac (holds the Mac lock) | laz-1700 | runs/p17/clone/mac.sh, output mac.out and sim.out beside it | main | `clone_check rc 0`, `sim rc 0` |
| Release v1.6.0, row 5: gate_f2 again on a quiet Mac; every other Mac gate passed | laz-1700 | runs/p17/main/f2-quiet.sh, result in f2q.sum (waits up to 5 hours for a load under 10) | main | `f2q rc 0` |

The release core is .claude/worktrees/rel17/build-core/azahar_lazpy_libretro.dylib (sha256 0451569e...). live-remote-out/ in the repo root belongs to another project's runs; leave it.

## Next steps, in order
1. Read the results of the four rows above. A red row: once more alone, then its cause; no bound is loosened. gate_f2 had 2 red state times (5.32 and 5.55 s, bound 2.5) at load 87.
   If its script gives up (exit 7), start it again or use the fallback for a Mac that stays busy: S9 in docs/plans/phase-14.md section 4, row 9a.
2. A fix goes in first (a change in core/, host/, the Makefile, NOTICES or the release notes needs a new look by the release-legal-audit agent). Then the last commit,
   `sh runs/p17/stage.sh` (only the build-files line of SHA256SUMS may change), and `sh runs/p17/pre.sh <outdir> < runs/p16/bin/needles.txt`. No commit between that and the tag.
3. Row 12: `bash runs/p17/push.sh v1.6.0`, then `bash runs/p17/publish.sh draft` (tag, push the tag, draft release, download, compare; it refuses unless main is pushed and
   the staged files are of that commit), then `bash runs/p17/publish.sh go`. Its refusals were tried on 2026-12-23; the real run is still ahead.
4. Row 13: the checks on the tag (docs/plans/phase-14.md section 4), the PC clone from GitHub, and the publish commit P3 (its list is in item 1700, line "row 11").
5. Row 14: ask Guy about switching the PC's shared install to the release build. Before a switch, message both projects that use it. Until then never overwrite the main
   checkout's build-core/ (another project's PC jobs compare build.inputs with it). Then hours, items 1700 and 1660 to 5-done, ClearCache for runs/p17 and worktree rel17.
6. Gen3D isn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
Granted (Guy 2026-12-23, words in item 1700): push libazahar-py main and publish v1.6.0 after the audit, which passed. Not granted: the PC's shared
install on the release build, deleting remote branches. The PC folders to leave alone are in docs/briefs/p17-pc.md; no PC restart before asking 3DS-MCP.
Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
Nothing blocks. Ask later: move the PC's shared install to the v1.6.0 build; delete GitHub's branches linux-ci and p9 after the tag; why
Windows Explorer on the PC grew to 52.8 GB twice in two days; brew unpin openssl@3 (only after the release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Plan: docs/plans/phase-17.md (differences and order), docs/plans/phase-14.md section 4 (the steps), audit runs/reviews/release-legal-audit-v1.6.0.md.
- Items: docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md, docs/status/lazpy/1-in-progress/1660-amiitool-notice.md (credits).
- PC inputs with sums: runs/p17/pc-inputs.txt; test app sums: runs/p17/main/testapps.txt; the clone job's sums: runs/p17/pc9b/sums.txt.
- Counts the release cores must reach: docs/status/lazpy/5-done/1600-phase-16-guest-devices.md; the way back on the PC's shared install: its evidence of 2026-12-23 11:04.
- Release commands: docs/map/runners.md lines 41 to 96. Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
