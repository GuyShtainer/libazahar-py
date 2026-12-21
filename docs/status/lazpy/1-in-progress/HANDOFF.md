<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 00:58 (main loop; v1.5.0 is published)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|
| Live CI on 42ecce4: test-windows-live 50919661535, macos-live 50919665810 and 50919670084 (laz-1400 step 13) | GitHub | main | all three completed; read their summary lines |

- live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (laz-1400 step 13) Read the three CI runs: windows-live `RESULT: PASS`, macos-live 0 failed and 0 errors. A red run gets a CI-only
   fix (Guy: yes); anything touching released files asks Guy. Push main only after they finish (a push may start new runs):
   the gated push of the "published" docs, runs/p14/push-7.txt, needles at <scratchpad>/needles.txt (P3).
   Then the PC no-compiler clone from GitHub at v1.5.0: clone_check `--no-build` with clone4.sh's other arguments.
2. (laz-1400 step 14; Guy: "Yes, switch and tell them") PC switch, plan section 8. Build first with DRY=1:
   `deploy_win.py` (CORE_DLL = runs/p14/attested DLL, AZHOST_EXE and HOST_DLL from the v1.5.0 Windows host zip,
   BUILD_INPUTS = runs/p14/attested/build.inputs), then `deploy_py.py` (CLONE = a PC clone at tag v1.5.0 with the zip's
   libazhost.dll in build\, BASE = 42ecce4, CORE_FROM = the new deploy-win folder, INPUTS = the same file). Back up STAMP.json.
   Tell 3DS-MCP, 3DP and Gen3D before the switch; then lazfp Mac = PC, py stamp_mismatch empty, `GATE lane-pc PC PASS`.
   The last such deploy is described in the laz-1300 Evidence, 12-17 01:04.
3. Close: delete main-before-g13/p14rw/p14rw2/p14rw3 (their old ids are checked), ClearCache for own data (runs/p14 scratch, PC
   D:\lazpy\p14), republish the page, move laz-1400 to 5-done.
4. (laz-1500, laz-1510) Fill <sha> in docs/briefs/p15-{combo15,end15,admit15,pc15}.md with origin/main and start the three Mac lanes.

## Waiting on Guy (only what blocks a step above)
- GitHub Support request: the text and the 5 old commit ids are ready in runs/p14/purge/ (request.txt, old-ids.txt); Guy sends it.
- Older, not blocking: brew unpin openssl@3 (after the
  release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Item: docs/status/lazpy/1-in-progress/1400-release-v1-5-0.md (every step's Evidence). Plan: docs/plans/phase-14.md
  (section 4 steps, 6 pins, 7 legal, 9 tests). Review: docs/reviews/p14-review.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Local backup branches main-before-g13 and main-before-p14rw: never push; delete after publishing.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
