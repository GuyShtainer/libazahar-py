<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 17:03 (main loop; v1.8.0 is public since 2026-12-25 13:39, tag on 19b1225f, core lazpy.6, ABI 12, live protocol 9)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2800: revision of the plan of 1.9.0 (brief docs/briefs/p28-revise.md) | docs/plans/roadmap-3.md | ae1fdde6b179b0603 (opus) | rev 1 answers all 23 findings |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. laz-2800, Guy 2026-12-25: "Plan them all. Good ideas" (five ideas, in the item). The plan is written: docs/plans/roadmap-3.md, rev 0 (phases 29, 30, 31; 7 to 14 h). Its review is done (docs/reviews/roadmap-3-review.md: 0 blockers, may be built after the revision); the revision runs. Then open item 2900 and build phase 29 from rev 1. Tell Guy that `who_drew` (the search for the draw behind a point) is cut, the plain draw list stays. Guy's three choices are in the item (draw list may wait; the call log shows everything; lighter states are built even under 30 %): the revision builds them in, two go against rev 0's advice.
2. Clean-up through ClearCache, own project only. The six old phase 16 folders are gone (Guy's yes, 2026-12-25; project 11.09 GB). The Mac's release copies are gone (2026-12-25, 2.4 GB). The PC's release copies are gone too (2026-12-25, 3.9 GB). Next clean-up, once phase 29 has measured (it may need their dev core): .claude/worktrees/_evidence and the merged lanes p25, p25-i, p26, p26-v. Keep D:/lazpy/p17/pc/fixture-v1.6.0, runs/release and the worktree `core-180` (the release core's build).
3. Small test fixes, next version: the 14 live tests that stop in setup on GitHub's Linux and Windows machines for want of the source-built app (item 2700, lessons); check_after_wireless in tests/p16_e2e_checks.py clears one of its state's three files; the curl line in tools/build-core.sh with the next core.
4. laz-1900: M1, saving a state on a quiet Mac, is the one open row. laz-1904 is part of laz-2800's plan.

## Waiting on Guy (only what blocks a step above)
- Nothing now.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 1904, 2800); the release: docs/status/lazpy/5-done/2700-phase-27-release-1-8-0.md; a fault in 1.8.0: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p27's scripts; vars.sh is the only file with version names.
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
