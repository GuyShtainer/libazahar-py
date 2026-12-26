<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 18:07 (main loop; v1.8.0 is public since 2026-12-25 13:39, tag on 19b1225f, core lazpy.6, ABI 12, live protocol 9)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3000 row S1 on a quiet Mac (runs/p30/s1q.sh, result in runs/p30/s1q/out.log) | runs/p30/s1q | main | one quiet run is judged, or 08:00 |
| laz-3100 second legal look at the final 0037 (opus, reads only) | branch p30-states | a4e8481497a39af5f | section "Second look" in /tmp/libazahar-py-p31-audit-source.md |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-3000 (plan section 4): the call log and the draw list are joined in `p30`; step 3 is done on the Mac and the PC (rows C1 to C5 and D1 pass on both); step 4 is done, the as-built review found no blocker, its fix round is done; the PC dev build and row S1 on the PC run; then step 6 (O1, licence look, release core, gates, full suite once), merge `p30` and `p31` into main, laz-3100 up to the push; merge `p30-0037` only if the quiet row S1 says PASS. S1 is not judged yet: three tries were too loaded; look at the idle load first (item 3000, last evidence line), then start `runs/p30/s1q.sh` in the background (it starts under load 4.5). After a PASS: cut the kept buffers of 0037 (review finding 5), bring back guide commit 2690d90b and the 0026 notice, one Windows build. Then steps 4 to 6 of the plan. Guy said yes to building; the push and the release (laz-3100) need his own word each.
2. Clean-up through ClearCache, own project only. The six old phase 16 folders are gone (Guy's yes, 2026-12-25; project 11.09 GB). The Mac's release copies are gone (2026-12-25, 2.4 GB). The PC's release copies are gone too (2026-12-25, 3.9 GB). Next clean-up (phase 29 has measured): the rows of docs/storage/unused.tsv and the merged lanes p25, p25-i, p26, p26-v. Keep runs/p25/devcore-mac (lazpy.6) until row S1 is done. Keep D:/lazpy/p17/pc/fixture-v1.6.0, runs/release and the worktree `core-180` (the release core's build).
3. The curl line in tools/build-core.sh goes with the new core (lane A, part 2).
4. laz-1900: M1, saving a state on a quiet Mac, is the one open row; it is taken with row O1 of phase 30.

## Waiting on Guy (only what blocks a step above)
- Publishing 1.9.0 (laz-3100): his own word, asked when the files are staged. The push of `release-1.9.0` has his yes (2026-12-25), on the conditions in item 3000.
- (night) May the two leftover PowerShell searches on the PC be stopped (PID 22344 and 23048, both from an earlier session of this project, running since 2026-12-24)? They use two full cores and make every speed test on the PC "loaded". Recommended: yes.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3000); the release: docs/status/lazpy/5-done/2700-phase-27-release-1-8-0.md; a fault in 1.8.0: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p27's scripts; vars.sh is the only file with version names.
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
