<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 18:07 (main loop; v1.8.0 is public since 2026-12-25 13:39, tag on 19b1225f, core lazpy.6, ABI 12, live protocol 9)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3100 Mac release core of 1.9.0, then its gates and the full suite | .claude/worktrees/rel31, runs/p31 | main | build.exit 0, gates-mac BAD=0 |
| laz-3100 third legal look, what main adds to the audited branch (opus, reads only) | main d188d0ea | a4e8481497a39af5f | section "Third look" in /tmp/libazahar-py-p31-audit-source.md |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-3100 (plan docs/plans/phase-31.md, route phase-27.md): Mac release core in `.claude/worktrees/rel31` (faults off), NOTICES.md from its build, `runs/p31/gates-mac.sh` with the full suite once, a short legal look at what the audit has not seen, then `runs/p31/word-push` and the push of `release-1.9.0` only (Guy's yes, conditions in item 3000), GitHub builds, tests on both machines, staging, file audit. Then stop: publishing needs Guy. Row O1 (log cost, closes laz-3000 and M1 of laz-1900) needs a quiet Mac.
2. Clean-up through ClearCache, own project only. The six old phase 16 folders are gone (Guy's yes, 2026-12-25; project 11.09 GB). The Mac's release copies are gone (2026-12-25, 2.4 GB). The PC's release copies are gone too (2026-12-25, 3.9 GB). Next clean-up (phase 29 has measured): the rows of docs/storage/unused.tsv and the merged lanes p25, p25-i, p26, p26-v. Keep runs/p25/devcore-mac (lazpy.6) until row S1 is done. Keep D:/lazpy/p17/pc/fixture-v1.6.0, runs/release and the worktree `core-180` (the release core's build).
3. The curl line in tools/build-core.sh goes with the new core (lane A, part 2).
4. laz-1900: M1, saving a state on a quiet Mac, is the one open row; it is taken with row O1 of phase 30.

## Waiting on Guy (only what blocks a step above)
- Publishing 1.9.0 (laz-3100): his own word, asked when the files are staged. The push of `release-1.9.0` has his yes (2026-12-25), on the conditions in item 3000.
- (night) May the two leftover PowerShell searches on the PC be stopped (PID 22344 and 23048, both from an earlier session of this project, running since 2026-12-24)? They use two full cores and make every speed test on the PC "loaded". Recommended: yes.
- NIGHT DECISION 2026-12-26 04:02: lighter save states (faster rewind) without a quiet speed run: into 1.9.0 or not? | took: left out, next version (rule set 02:13, before any number) | others: put them in unmeasured; hold 1.9.0 until a quiet run | switch costs: about 3 h: merge `p30-states`, texts, new Mac and Windows cores, all release tests | work: 3706744d, 2384c84a

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3000); the release: docs/status/lazpy/5-done/2700-phase-27-release-1-8-0.md; a fault in 1.8.0: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p27's scripts; vars.sh is the only file with version names.
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
