<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 20:28 (main loop). 1.18.0 is public and closed (main on GitHub is 6c23f17e). 1.19.0: branch release-1.19.0 (worktree .claude/worktrees/rel60), version commit b6dbde88, not pushed yet.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6000: the full Mac test set of 1.19.0 on the release core built at 20:21 (gates-mac.sh; holds the Mac lock since 20:21:18) | Mac | main | runs/p60/rel/gates-mac.run says == done BAD=... |
| laz-6000: waits for that; only if BAD=0 it writes word-push, pushes the branch release-1.19.0 (push.sh p1) and starts GitHub's builds (ci-start.sh) | Mac | main | runs/p60/rel/ci.ids exists, or p1.run shows a refusal |

## Next steps, in order
1. laz-6000, after ci.ids exists: after-push.sh (waits for GitHub's builds, fetches, stages, pins commit, pre), or after-push-local.sh if GitHub gives no Mac runner; then push.sh p2, chain.sh (GitHub's tests and both installs), the legal check by a release-legal-audit agent (audit.ok). If Mac tests are red only on B7 (a time ratio, limit 1.02), run it alone. Fill the TODO(result) marks from the logs: lines 130, 158, 159, 160 of docs/release-notes/v1.19.0.md and STATUS.md line 21. Check three claims of the notes: "Eighteen files", the "same bytes as v1.0.0" list, "a lazpy.12 state loads on Windows" (runs/p60/report-x64.md line 17). Publishing needs Guy's own yes, in a card.
2. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). Both are busy with another session's tests; it writes here when one is free, one at a time. Then, per console: manifest accepted (see Waiting on Guy), live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (which file on which console; never -mvd on an Old). All builds share one title id, so copy the results off before the next install. runs/p56/measured2/measure2.toml is valid and copied to the manifest folder of both consoles, still pending.
3. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
4. Clean-up through ClearCache, own project only (29.68 GB of the 30 allowed at 16:27, runs/p55/report-clean.md). Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
5. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- The measuring app's manifest, accepted by him at the guard window for n2 and for o1, with unattended mode off. Ask when a console is free, with checked steps. Holds back only step 2.
- Progress page not republished since 2026-12-31 18:25: the publish at 19:29 was refused for want of his approval. docs/progress.html is current. Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 3.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0, being made; the notes and the STATUS section are drafted there); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
