<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 00:18 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2500: first Windows dev build of the new core, ABI 12 host, one boot (sonnet; it waits on its own PC job; build, export check and ABI 12 passed, the boot is left) | the PC under its lock, C:/lazpy/w/p25; Mac folder runs/p25/pcdev | ab9c65d68794a70f5 | its report /tmp/libazahar-py-p25-pcdev-report.md |
| laz-2600: as-built review of phase 26 (opus) | reads branch `p26` at 659d4f2e | a5dc89341955369ef | its report /tmp/libazahar-py-p26-asbuilt-review.md |
| laz-2500: corrections to the interface docs, then merge `p25-api` into `p25` and `p25` into `p26` | worktree p25-api, branch `p25-api` d46edd5a; list in item 2500 | main | merged, docs_check passes |
| laz-2400: history clean-up of `main` (gates passed on da77aa5d; merged.txt written) | docs/plans/phase-24.md step 2, runs/p24/rewrite.sh | main | map committed, `gates.sh map` and `gates.sh` pass |

Branch tips: `p25` cadfcbe7 (slider fix), `p26` f4ea43e5 (`p25`, all lanes, lane V, the lid fix, the settled guide lines). `p25-i` and `p26-v` are merged; their worktrees hold built hosts for the live files (runs/p25/i/live.sh, runs/p26/v/live.sh). Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once; running agents are in the table. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Phase 26: act on the as-built review (row above); then the PC runs, on a PC core built with the new patch 0032.
2. Phase 25: act on the PC build's report; the open-frame guard for the setters (item 2500, last line). Next are the release builds and gates (keep the whole build-core folder with `cp -Rp`, OpenSSL 3.6.5 and the patched tree; order: licence sweep `runs/p27/licence-sweep.py p25`, history clean-up, Mac release core), and `tools/speed_table.py` on a quiet machine.
3. Phase 27: lane D (release notes) waits for phase 26's texts. The scripts in runs/p27 are read again beside runs/p24 once 1.7.0 is out (list: docs/reviews/p27-s-report.md, item 2700).
4. Phase 24: the order is in docs/reviews/p24-scripts-report.md "Order for the main session": the history clean-up of `main` (item 2400, runs/p24/rewrite.sh, docs/plans/phase-24.md step 2; Guy was told 2026-12-24 23:57); `gates.sh map` and `gates.sh`; the suite; the source audit (opus, runs/p24/audit-source.md); then ask Guy for the push. After the clean-up nothing is merged between `main`, `p25` and `p26` until those are rewritten with the same script and base.
   A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md.
5. Clean-up through the ClearCache skill: runs/p25/faultcore, finished phase folders on the PC and the runs/p19/scene/ tries on the Mac; copy the core out of D:/lazpy/p8/p19 first.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 2026-12-24 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000, 2100). Neither blocks a step above.
- Later: the word to push and the word to publish 1.7.0, each on its own.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md; reviews docs/reviews/p27-review.md, docs/reviews/p25-i2-report.md
- Live rows and faults of the new core: runs/p25/i/live.sh, runs/p25/i/faults.sh; fault build: runs/p25/faultbuild.sh
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
