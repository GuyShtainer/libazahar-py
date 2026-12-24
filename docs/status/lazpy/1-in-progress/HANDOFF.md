<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 00:49 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2600: three small fixes of the re-check, by the main loop | worktree `p26` (branch at 927e3138, nothing edited yet) | main | fixes committed on `p26`, tests green |

Branch tips: `p25` 4c125849, `p26` 927e3138 (holds `p25`; the fix round and the 1.8.0 release notes are in). `p25-i` and `p26-v` sit on those tips with built hosts for the live files (runs/p25/i/live.sh, runs/p26/v/live.sh). Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once; running agents are in the table. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Phase 24: the source audit says SHIPPABLE. Ask Guy for the push of `main`; after a yes write runs/p24/word-push and run runs/p24/push.sh p1 (it runs the key-byte history scan itself). Order after it: docs/plans/phase-24.md steps 6 to 14 and docs/reviews/p24-scripts-report.md. Never push with --all or --mirror; delete refs/backup/p24/main once the push is confirmed. **Merge nothing between `main` and `p25` or `p26`** until those two are rewritten with runs/p24/rewrite.sh in one run. Undo of the clean-up until the push: `git reset --keep refs/backup/p24/main`.
   A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md.
2. Phase 26: the re-check says ship with changes, no blocker (docs/reviews/p26-recheck-report.md). Fix SHOULD 1 to 3 in `python/libazahar/_live_holder.py` of `p26` (exact lines in the report), NIT 5 in `_stems.py`, one USING sentence for NIT 6; MINOR 4 may wait (item 2600). `FakeRecording` in `tests/python/fakeemu.py` gets the same error property as `Recording`; new rows go in tests/python/test_p26_live_verbs.py, seen red first. Then `git -C .claude/worktrees/p26-v merge --ff-only p26`, `make all` there, and sh runs/p26/v/live.sh LOG tests/python/test_p26_live.py.
3. PC: the first Windows build of the new core passed everything (31 live rows, items 2500 and 2600) at c6f8436a. After step 2 repeat only the live files: a new bundle of `p26` in runs/p26/pcdev/up, bring C:/lazpy/w/p26 forward, then `sh runs/p8/bin/pc runs/p26/pcdev/up p26-dev job.sh check`.
4. Phase 25 release core: keep the whole build-core folder with `cp -Rp`, OpenSSL 3.6.5 and the patched tree; order: licence sweep `runs/p27/licence-sweep.py p25`, history clean-up, Mac release core; `tools/speed_table.py` on a quiet machine.
5. Phase 27: the release notes of 1.8.0 are in `p26` with `[figure: step N]` gaps, filled as the steps run. The scripts in runs/p27 are read again beside runs/p24 once 1.7.0 is out (docs/reviews/p27-s-report.md, item 2700).
6. Clean-up through the ClearCache skill: runs/p25/faultcore, finished phase folders on the PC and the runs/p19/scene/ tries on the Mac; copy the core out of D:/lazpy/p8/p19 first.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 2026-12-24 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000, 2100). Neither blocks a step above.
- The word to push `main` to GitHub for 1.7.0 (the audit is clean). Later, on its own: the word to publish.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md; review docs/reviews/p26-asbuilt-review.md
- Live rows and faults of the new core: runs/p25/i/live.sh, runs/p25/i/faults.sh; fault build: runs/p25/faultbuild.sh
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
