<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 00:28 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2600: fixes of the as-built review (sonnet) | worktree `p26-fix`, brief docs/briefs/p26-fixes.md | a88f4483e8e9a80a5 | its report /tmp/libazahar-py-p26-fix-report.md |
| laz-2500: Windows build of `p26` c6f8436a, boot, live files of phases 25 and 26 | PC, C:/lazpy/w/p26; log runs/p26/pcdev/job.log | main | the log ends with "lock released" (about 20 minutes) |

Branch tips: `p25` 4c125849, `p26` c6f8436a (holds `p25`). `p25-i` and `p26-v` sit on those tips with built hosts for the live files (runs/p25/i/live.sh, runs/p26/v/live.sh). Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once; running agents are in the table. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Phase 24: the source audit says SHIPPABLE. Ask Guy for the push of `main`; after a yes write runs/p24/word-push and run runs/p24/push.sh p1 (it runs the key-byte history scan itself). Order after it: docs/plans/phase-24.md steps 6 to 14 and docs/reviews/p24-scripts-report.md. Never push with --all or --mirror; delete refs/backup/p24/main once the push is confirmed. **Merge nothing between `main` and `p25` or `p26`** until those two are rewritten with runs/p24/rewrite.sh in one run. Undo of the clean-up until the push: `git reset --keep refs/backup/p24/main`.
   A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md.
2. Phase 26: when the fix lane is back, read its diff, merge `p26-fix` into `p26`, one opus re-check of the blocker (freeze on an unmapped address), then `p26-v` forward, `make all`, the 14 live rows.
3. PC: read runs/p26/pcdev/job.log; a red row goes to its item; write the result into items 2500 and 2600 and the "Windows not yet" lines of USING. After Python-only fixes repeat only the live files: `runs/p8/bin/pc runs/p26/pcdev/up p26-dev job.sh check`, with the tree in C:/lazpy/w/p26 brought forward first.
4. Phase 25, small: the C tool and host.log still pass on the core's "must be decrypted" text (host/api.c `boot_game`); swap it as the Python layer does.
5. Phase 25 release core: keep the whole build-core folder with `cp -Rp`, OpenSSL 3.6.5 and the patched tree; order: licence sweep `runs/p27/licence-sweep.py p25`, history clean-up, Mac release core; `tools/speed_table.py` on a quiet machine.
6. Phase 27: lane D (release notes) waits for phase 26's texts. The scripts in runs/p27 are read again beside runs/p24 once 1.7.0 is out (docs/reviews/p27-s-report.md, item 2700).
7. Clean-up through the ClearCache skill: runs/p25/faultcore, finished phase folders on the PC and the runs/p19/scene/ tries on the Mac; copy the core out of D:/lazpy/p8/p19 first.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 2026-12-24 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000, 2100). Neither blocks a step above.
- The word to push `main` to GitHub for 1.7.0 (the audit is clean). Later, on its own: the word to publish.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md; review docs/reviews/p26-asbuilt-review.md
- Live rows and faults of the new core: runs/p25/i/live.sh, runs/p25/i/faults.sh; fault build: runs/p25/faultbuild.sh
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
