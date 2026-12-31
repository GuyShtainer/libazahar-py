<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-31 21:25 (main loop). 1.18.0 is public and closed (main on GitHub is 6c23f17e). 1.19.0: branch release-1.19.0 (worktree .claude/worktrees/rel60), final commit 4f98ac33 staged and checked (pre.ok); on GitHub up to 2a127a2d. Not published.
This file, in worktree .claude/worktrees/54-int (branch 54-int), is the current one; the copy on main in the main folder is older. Paths under runs/ are in the main folder.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-6000: fresh installs of the staged 1.19.0 files on the Mac and the PC (installs.sh, log runs/p60/rel/installs.run) | Mac and PC | main | runs/p60/rel/install.ok has a mac and a pc line equal to pre.ok |
| laz-6000: legal check of 4f98ac33 and its 18 files, brief runs/p60/briefs/AUDIT-1.md, report runs/p60/audit-1.md | Mac, read-only | aac3c42031df0dbba | the report's first line gives the verdict |

## Next steps, in order
1. laz-6000: when the legal check says SHIPPABLE for the commit and digest in runs/p60/rel/pre.ok, copy that line into audit.ok. When install.ok has both lines, both installs are done; do not run chain.sh, it would install again.
2. laz-6000, publishing, only after Guy's own yes in a card: write word-publish, push.sh p2, then final.sh (GitHub's tests on the commit, both installs, legal check, publish). Then the published texts on main and the branch deletion, as 1.18.0 did (push.sh main and p3).
3. laz-5600, consoles: Guy said yes at 20:16 to installing the measuring app on n2 (New) and o1 (Old). At 20:43 neither was free: someone plays on n2, and o1 hangs on a black screen since 20:22 and needs a hand on its POWER button. The session using them writes here when one is free, one at a time. Then, per console: manifest accepted (see Waiting on Guy), live view first, install, run, copy 3ds/measure2/ to runs/p56/measured2/, tell that session. Read first: runs/p56/measured2/RULES.md (limits) and runs/p56/measure2/report.md (which file on which console; never -mvd on an Old). All builds share one title id, so copy the results off before the next install. runs/p56/measured2/measure2.toml is valid and copied to the manifest folder of both consoles, still pending.
4. laz-4300, once Guy writes "accounts done": pypi.yml with ref v1.16.0 to TestPyPI, an install from there on the Mac and the PC, then PyPI (Guy presses Approve). Compare each upload with runs/p43/v1.16.0/src/dist.
5. Clean-up through ClearCache, own project only (29.68 GB of the 30 allowed at 16:27, runs/p55/report-clean.md). Once lazpy.15 is tested on the PC: 57-l1, 58-k, 60-f. The branches 53-k1, 53-k2, 53-l1, 53-l2, 53-l4, 57-j, 58-v and 60-t hold commits not found in a kept branch: compare their content first.
6. laz-6100 (4-not-started/6100): one of our 3DS ports asks for a stick path in live, a pad profile and a measure of smooth motion. Plan it after the lazpy.15 release.

## Waiting on Guy (only what blocks a step above)
- The measuring app's manifest, accepted by him at the guard window for n2 and for o1, with unattended mode off. Ask when a console is free, with checked steps. Holds back only step 3.
- Progress page not republished since 2026-12-31 18:25: the publish at 19:29 was refused for want of his approval. docs/progress.html is current. Blocks nothing.
- PyPI and TestPyPI: his two accounts with a pending publisher each (steps given in the chat 2026-12-30; plan docs/plans/phase-43.md section 4). Holds back only step 4.
- Blocks nothing: the old commits of 1.17.0 can still be found on GitHub, also through seven old Actions runs. Two steps in runs/p54/audit-2.md section 5: his request to GitHub Support, and his word to delete those runs.

## Pointers
- Items: 5600, 5700, 5800, 6000, 500 and 4300 beside this file; the four small core parts left out are in 4-not-started/2590.
- Release scripts: runs/p56/rel/ (1.18.0), runs/p60/rel/ (1.19.0; logs after-push.run, pre/relcheck.log); a fault in a release: docs/plans/phase-27.md section 8. lazpy.15 on the PC: runs/p60/report-x64.md.
- Records are committed from 54-int with `runs/p55/save.sh "message"` (page, both checks, commit; stops at a failed check).
- Shared with other projects: build-core/ in the main folder and C:/lazpy on the PC hold lazpy.5 (C:/lazpy/STAMP.json); tell the other sessions before any change. Our runs in the PC's Linux stay under 3 GB each.
- On the PC stay: the published 1.15.0 of the install check, D:/lazpy/p32/fixture-v1.10.0 and fixture-v1.9.0, C:/lazpy/deploy-*, D:/lazpy/p60x. To clear there: D:/lazpy/p40/gh, D:/lazpy/p50, D:/lazpy/p8/p51-red, D:/lazpy/p58f.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
