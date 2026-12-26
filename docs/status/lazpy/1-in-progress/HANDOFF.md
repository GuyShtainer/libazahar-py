<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-26 18:18 (main loop; v1.10.0 is public since 2026-12-26 18:06, tag on 3548fa4f, core lazpy.8, ABI 13, live protocol 10)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-3300: roadmap 4, what the next version brings (opus, brief `runs/p33/brief-plan.md`) | runs/p33/roadmap-4.md | a386ea6f1ddb3cbae | the draft is written |
| laz-3300, beside it: clean-up after 1.10.0 on both machines (sonnet) | runs/, the PC; report /tmp/libazahar-py-cleanup-1100-report.md | ade75522db55ad94c | the report is written |

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. When the clean-up reports: drop the rows it names from `docs/storage/in-use.tsv`, commit.
2. When the draft is there: one adversarial opus review (result `runs/p33/review.md`), revise, `docs/plans/roadmap-4.md` and `docs/reviews/roadmap-4-review.md`, commit, then build its first phase without asking (Guy 2026-12-26: "keep building next").
3. laz-1900: M1, how long a saved state takes on a quiet Mac; nothing waits for it, take it with the next speed run.
4. laz-500: the open asks of users, in its item file.

## Waiting on Guy (only what blocks a step above)
- Nothing.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1900, 3300); the release: docs/status/lazpy/5-done/3200-phase-32-faster-rewind.md; a fault in a release: docs/plans/phase-27.md section 8, "After publishing"
- Next release: copy runs/p32's scripts; vars.sh is the only file with version names; raise the RAM start limit in clone-pc.sh (item 3200, lessons).
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
