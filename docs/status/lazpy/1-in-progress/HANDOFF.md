<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 11:56 (main loop; v1.7.0 is public; 1.8.0's branch `release-1.8.0` is on GitHub since 10:41; its released files are built from a58a940f, P1; `main` there is still b8d94afd)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2500: quiet-Mac speed figures; then the two comparisons with 1.6.0 (runs/p25/quiet-old/old.sh) | runs/p25/quiet/out.log, runs/p25/quiet-old/out.log | main | every step has its .ok file, or 8 hours are over |

Tips: `main` 71e08cd0 plus records (all of 1.8.0; `p26` is in it). `core-180` stands on 15f870d3 and holds the Mac release core of 1.8.0 (e0cce535…). Do not run `make` in the main checkout while the quiet run is measuring: it uses build/libazhost.dylib.

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Phase 27 (docs/plans/phase-27.md). Steps 1 to 9 are done; the Linux result is in the texts. Put the speed figures in if they are ready (no `make` or clone check while they run). Then in this order: commit (that is P2); `bash runs/p27/stage.sh runs/release/v1.8.0`; `sh runs/p27/pre.sh` (check 12's history hits: runs/p27/check12.accepted does not exist yet; compare with 1.7.0's list before accepting any); step 11: `bash runs/p27/clone-mac.sh` (it writes no line in install.ok: main adds `mac <HEAD> <digest>` after a pass) and `bash runs/p27/send-pc.sh` (writes the pc line itself); step 12: the audit of the staged files. No commit between P2 and the tag. The quiet-Mac time limits are green. The notes promise STATUS the results of the fresh installs: write them with P3. **Nobody pushes `main` until 1.8.0 is public** (step 14); the first push goes to the branch `release-1.8.0`, on Guy's word. The Mac core is carried from `core-180` (vars.sh points there): keep that worktree. The ok files in runs/p27 hold HEAD and the digest of SHA256SUMS; test-dry.sh is green (20 cases). The notes have `[figure: step N]` gaps, filled in step 9.
2. The Mac's open speed figures: the script waits in the background. Its figures go into docs/research/phase-19-measurements.md; they close laz-1903, laz-2000 (v4) and laz-2100 (rewind).
3. Clean-up: the six folders in runs/p24/helpers/six.txt (0.8 GB) hold patch drafts and notes of phase 16, so they are deleted only on Guy's yes. Then runs/p24's clones (clone-mac, pub-mac, dl, pc-pay) and D:/lazpy/p24 and D:/lazpy/p8/p24-* on the PC, through ClearCache.
4. The project that asked for the connect fix knows the way round it; tell it when 1.8.0 is out.
5. After 1.8.0, small: the Linux live tests that take the wrong test app (2700, lessons); check_after_wireless in tests/p16_e2e_checks.py clears one of its state's three files. Not before: a changed test voids the full suite as release proof.

## Waiting on Guy (only what blocks a step above)
- Nothing now. Later: his word to publish 1.8.0 (step 13). His word of 2026-12-25 10:40 covers the branch and fixes to it, not `main`, no tag, no release.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1903, 2000, 2100, 2500, 2700); plans docs/plans/phase-25.md to phase-27.md
- Live rows on the Mac: runs/p25/i/live.sh, runs/p26/v/live.sh; end-to-end and fixture again: runs/p27/again.sh in `core-180`
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
