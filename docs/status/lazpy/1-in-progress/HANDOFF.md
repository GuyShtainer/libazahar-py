<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 00:23 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2400: source audit of 1.7.0 before the push (opus) | reads `main`, brief runs/p24/audit-source.md | a5eb52b95ddcd631d | its report runs/reviews/release-legal-audit-v1.7.0-source.md |
| laz-2500: the host refuses the new setters while a frame is open | branch `p25`, host/controls.c | main | committed on `p25` and merged into `p26` |

Branch tips: `p25` 68824c46, `p26` 636e0da4 (holds `p25`). `p25-i` and `p26-v` are merged; their worktrees hold built hosts for the live files (runs/p25/i/live.sh, runs/p26/v/live.sh). Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once; running agents are in the table. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Phase 26: a sonnet builds the review's fixes from docs/briefs/p26-fixes.md in a new worktree `p26-fix` from `p26` (all findings accepted); then one opus re-check of the blocker, then the 14 live rows on the Mac.
2. Phase 25, the guard: in host/controls.c `gate()` gets a third argument as in host/guestdev.c; the eight setters (lid, battery, POWER, voice mask, texture watch, slider, steps, cheat) and `azh_read_phys` refuse an open frame with `AZH_FRAME_OPEN_MSG`, before the arguments. Test in tests/hostfake/test_controls.c (its `azh__dbg_midframe` stub returns 0 today); texts: "When" and "Order of checks" of the ABI 12 section in docs/HOST-API.md, the comment in host/azhost.h, one line in USING.
3. PC: one new build of `p25` with that host and today's patch 0032, then its boot and the live files of phases 25 and 26 (job: runs/p25/pcdev/up/job.sh; it wants an empty C:/lazpy/w/p25, at most 1 other emulator copy, and the lock D:/lazpy/p8/pc.lock).
4. Phase 24: when the audit says SHIPPABLE, ask Guy for the push; the order after it is in docs/plans/phase-24.md and docs/reviews/p24-scripts-report.md. **Merge nothing between `main` and `p25` or `p26`** until those two are rewritten with runs/p24/rewrite.sh in one run. Undo of the clean-up until the push: `git reset --keep refs/backup/p24/main`.
   A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md.
5. Phase 25 release core: keep the whole build-core folder with `cp -Rp`, OpenSSL 3.6.5 and the patched tree; order: licence sweep `runs/p27/licence-sweep.py p25`, history clean-up, Mac release core; `tools/speed_table.py` on a quiet machine.
6. Phase 27: lane D (release notes) waits for phase 26's texts. The scripts in runs/p27 are read again beside runs/p24 once 1.7.0 is out (docs/reviews/p27-s-report.md, item 2700).
7. Clean-up through the ClearCache skill: runs/p25/faultcore, finished phase folders on the PC and the runs/p19/scene/ tries on the Mac; copy the core out of D:/lazpy/p8/p19 first.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 2026-12-24 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000, 2100). Neither blocks a step above.
- Later: the word to push and the word to publish 1.7.0, each on its own.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md; review docs/reviews/p26-asbuilt-review.md
- Live rows and faults of the new core: runs/p25/i/live.sh, runs/p25/i/faults.sh; fault build: runs/p25/faultbuild.sh
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
