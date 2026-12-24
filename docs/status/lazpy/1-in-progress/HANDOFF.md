<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 00:00 (main loop)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2500: first Windows dev build of the new core, ABI 12 host, one boot (sonnet; it waits on its own PC job; build, export check and ABI 12 passed, the boot is left) | the PC under its lock, C:/lazpy/w/p25; Mac folder runs/p25/pcdev | ab9c65d68794a70f5 | its report /tmp/libazahar-py-p25-pcdev-report.md |
| laz-2600: lane V, five live boots on the new core (sonnet) | worktree p26-v from efe85f26, docs/briefs/p26-lanes.md "V" and its last part | ad73dee80b2f8d4ed | its report /tmp/libazahar-py-p26-v-report.md |
| laz-2400: the 1.7.0 release scripts and both audit briefs, dry runs only (sonnet) | runs/p24/, brief docs/briefs/p24-scripts.md | afb695f9dceb27bd6 | its report /tmp/libazahar-py-p24-scripts-report.md |
| laz-2700: lane N, licence lines of all patches (sonnet) | runs/p27/, docs/briefs/p27-lanes.md "N" | aab03ace1e035aae1 | its report /tmp/libazahar-py-p27-n-report.md |
| laz-2700: lane T1, staging and release check (sonnet) | worktree p27-t1 from p25 38e936fd, same brief "T1" | a497ce0be59f2c93c | its report /tmp/libazahar-py-p27-t1-report.md |
| laz-2700: lane S, release scripts of 1.8.0, dry runs only (sonnet) | runs/p27/, same brief "S" | ad4648515f8e2eb85 | its report /tmp/libazahar-py-p27-s-report.md |
| laz-2700: lane T2, clone check with the lazpy.5 core (sonnet) | worktree p27-t2 from p25 38e936fd, same brief "T2" | a71fe1bffe45dc111 | its report /tmp/libazahar-py-p27-t2-report.md |

Branch tips: `p25` 38e936fd (live tests and the guide), `p26` efe85f26 (`p25`, all lanes up to C3). `p25-i` 5cf67580 is merged; its worktree holds a built host and phase 25's fault scripts use it. Nothing is pushed.

## Next steps, in order
Limits for this session (Guy 2026-12-24 19:45): "I give you 1 more expensive agent and 6 more cheap ones. So you can plan and do phases in parallel": 2 opus and
12 sonnet or haiku at once; no opus runs now. Guy's test rule for every brief (20:07): each test necessary, the set minimal, started from the quickest state. The PC stays on tonight (Guy 22:40).
1. Phase 26: when lane V is back, read and merge it into `p26`; then the guide texts (from docs/reviews/p26-c2-report.md, p26-c2b-report.md, p26-c3-report.md; `stems` also refuses armed breakpoints and watchpoints), the PC runs, the as-built review (opus, one). If `back` stays red: risk 4 of docs/plans/phase-26.md.
2. Phase 25: act on the PC build's report. Then, after lane N, the release builds and gates (keep the whole build-core folder with `cp -Rp`, OpenSSL 3.6.5 and the patched tree; order: sweep, history clean-up, Mac release core), and `tools/speed_table.py` on a quiet machine. docs/HOST-API.md has no ABI 12 section yet.
3. Phase 27: read and merge T1 and T2 into `p25`, then `p25` into `p26`, before those branches' history is rewritten. Lane D waits for phase 26's texts. Lane S gets a second look at runs/p24/ once 1.7.0 is out.
4. Phase 24: read the scripts lane; write runs/p24/merged.txt; then the history clean-up of `main` (item 2400, runs/p24/rewrite.sh, docs/plans/phase-24.md step 2; Guy was told 23:57) when no lane writes on `main`; then the source audit (opus); then ask Guy for the push. After the clean-up nothing is merged between `main`, `p25` and `p26` until those are rewritten with the same script and base.
   A Mac host zip built here must not say "GitHub-hosted runner" in its SOURCE.md.
5. Clean-up through the ClearCache skill: runs/p25/faultcore, finished phase folders on the PC and the runs/p19/scene/ tries on the Mac; copy the core out of D:/lazpy/p8/p19 first.

## Waiting on Guy (only what blocks a step above)
- Leave to publish the updated progress page (the online one is of 2026-12-24 19:43). About 10 quiet minutes on the Mac for speed tests (items 1903, 2000, 2100). Neither blocks a step above.
- Later: the word to push and the word to publish 1.7.0, each on its own.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (2000, 2100, 2400, 2500, 2600, 2700); plans docs/plans/phase-24.md to phase-27.md; reviews docs/reviews/p27-review.md, docs/reviews/p25-i2-report.md
- Live rows and faults of the new core: runs/p25/i/live.sh, runs/p25/i/faults.sh; fault build: runs/p25/faultbuild.sh
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
