<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-25 10:16 (main loop; v1.7.0 is public since 10:03; 1.8.0 is merged into the local `main`, not pushed)

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| laz-2700: source audit of 71e08cd0 (plan step 5) | main checkout, read-only | a1cbaf00facfc1486 | runs/p27/audit-source.md has a verdict; SHIPPABLE: ask Guy for the push of branch `release-1.8.0` |
| laz-2500: quiet-Mac speed figures, waits for a load under 8 | runs/p25/quiet/out.log | main | every step has its .ok file, or 8 hours are over |

Tips: `main` 71e08cd0 plus records (all of 1.8.0; `p26` is in it). `core-180` stands on 15f870d3 and holds the Mac release core of 1.8.0 (e0cce535…). Do not run `make` in the main checkout while the quiet run is measuring: it uses build/libazhost.dylib.

## Next steps, in order
Agents: the global rule of 2026-12-25 (1 expensive and 3 cheap at once). Guy's test rule: each test necessary, the set minimal, started from the quickest state.
1. Phase 27 (docs/plans/phase-27.md). Steps 1 and 2 are done. **Nobody pushes `main` until 1.8.0 is public** (step 14); the first push goes to the branch `release-1.8.0`, on Guy's word. The Mac core is carried from `core-180` (vars.sh points there): keep that worktree. Still to do in runs/p27: pre.sh and publish.sh write and compare only HEAD in the ok files; add the digest of SHA256SUMS as runs/p24/lib.sh `need_ok` does, then run test-dry.sh. The notes have `[figure: step N]` gaps, filled in step 9.
2. The Mac's open speed figures: the script waits in the background. Its figures go into docs/research/phase-19-measurements.md; they close laz-1903, laz-2000 (v4) and laz-2100 (rewind). gate_f2's two time bounds by hand, before 1.8.0 is published.
3. Clean-up: the six folders in runs/p24/helpers/six.txt (0.8 GB) hold patch drafts and notes of phase 16, so they are deleted only on Guy's yes. Then runs/p24's clones (clone-mac, pub-mac, dl, pc-pay) and D:/lazpy/p24 and D:/lazpy/p8/p24-* on the PC, through ClearCache.
4. BW2-3DS knows the connect fix and the way round it; tell it when a released core has the fix (1.8.0).
5. After 1.8.0, small: check_after_wireless in tests/p16_e2e_checks.py clears one of its state's three files. Not before: a changed test voids the full suite as release proof.

## Waiting on Guy (only what blocks a step above)
- Nothing now. Later: his word for the push of 1.8.0, and his word to publish it.

## Pointers
- Items: docs/status/lazpy/1-in-progress/ (500, 1903, 2000, 2100, 2500, 2700); plans docs/plans/phase-25.md to phase-27.md
- Live rows on the Mac: runs/p25/i/live.sh, runs/p26/v/live.sh; end-to-end and fixture again: runs/p27/again.sh in `core-180`
- Sessions of this project open in this folder: .claude/settings.local.json hides the skills and tools it never used.
- Rules: docs/map/rules.md; commands: docs/map/runners.md; storage: docs/storage/README.md
