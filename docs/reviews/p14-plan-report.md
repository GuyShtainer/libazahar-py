# laz-1400 phase 14 plan report (opus planner, 2026-12-18)

Plan written: docs/plans/phase-14.md (231 lines, rev 0, needs its one opus review loop before execution).
Nothing committed, pushed, dispatched or run; no emulator, no PC.

## Steps (one line each)
1. Preflight: step items 1401-1414, runs/p14 storage rows, PC and Mac inputs listed, a trial pushcheck on origin/main..main (15 min).
2. Lane rel15 (sonnet): live job gets LAZ_LIVE_ROUTE=b, a junit file and skips_check --list winlive (new list); test_live_windows route-a tests take the route_a fixture; a `source_app` optional input; release_check RELEASE_REV "4" (N2) and g13 commit-map lines; clone_check --app-dir (45 min).
3. Lane docs15 (sonnet, beside 2): 1.5.0 in pyproject and __init__, notes covering phases 10-13, README, STATUS, USING, HOST-API, CI.md (40 min). 3m: merge, gates, pushcheck, P1, test-windows green.
4. At P1: 4a a new core-win64 dispatch (26 min, attested lazpy.4 DLL); 4b host-bin (2 min); 4c a fresh Mac build-core --build (30-55 min); 4d N1 mknotices so NOTICES.md lists 0000-0020.
5. Mac gates on the new dylib: gate_f2, old fixtures, p11_e2e --phase 13 (31/32 + 1 skip, golden equal), mkfixture v1.5.0.
6. PC lane pc15 on the attested DLL: host build, fixtures, --phase 13 E2E, mkfixture v1.5.0 (win32).
7. PC runner simulation: the live job's pytest line with the release app (no ELF), route b, the optional inputs, winlive list.
8. mkrelease --inherit v1.0.0 with the artifact and both host zips; fetch.sh pins (REL_TAG v1.5.0, four lazpy.4 or host sums); restage.
9. Fresh clones: Mac (quiet, load under 10) and PC (with --app-dir, stock core, lazpy.2 core, fixture; w7).
10. Pre-push release_check (runs/p9/911/pre2.sh adapted to runs/p14/pre.sh, needles on stdin).
11. release-legal-audit, fixes outside core/, restage, final pre-push.
12. pushcheck, P2, CI green, annotated tag, gh release create, download back and compare.
13. After publishing: dispatch test-windows-live and macos-live (release + build), PC no-compiler clone from GitHub, docs to published, P3.
14. New PC deploy-win and deploy-py folders, tell 3DS-MCP, 3DP and Gen3D, switch the STAMP, close (hours, items, ClearCache, handoff, page).

## Findings that shape the plan
- No attested lazpy.4 DLL exists: the last core-win64 run is 47047057862 (12-03, p9, lazpy.3). A new dispatch is needed; core-win64.yml already lists the 12 exports.
- Mac dylib 7edec3b9 matches today's core/ (every patch line and the PIN-nokeys line in build.inputs equal the files), but head=4702af6 is a commit id from before the rewrite (now ff215b6). The plan rebuilds fresh (D2); flip: ship it and add a g13 line.
- The source test app has moved on (f076f4a2 vs the pinned v1.0.0 app ba106998, which has no ELF and no hooks). test_p13_debug_live hard-fails without build/testapp.elf. The plan keeps v1.0.0's app in the release, adds a `source_app` optional input and a clone_check --app-dir (D3); flip: ship the new app and its ELF (+2 h tooling).
- The live CI jobs cannot run on a candidate (fetch.sh pins the unpublished release). A PC runner simulation stands in before the tag (D4).
- test-windows-live.yml has no event condition on its live job, though 912 says a push skips it. check: read run 50258213478's job list.
- The handoff and phase 13 say "v1.6" for the fixture and release; the version is v1.5.0 (v1.4.0 is the latest tag).

## Open risks
- More tests may depend on the source app than L1 finds (step 7 or 9b shows it).
- Mac load can break the clone's time bounds (911.4); the clone needs a quiet Mac.
- The live dispatches could still be red after publishing; the answer is a CI-only fix commit.
- An audit fix inside core/ means both cores are rebuilt (+1.5 h).
- check: where the PC copies of the v1.0.0 and v1.4.0 fixtures live; which deploy-win folder the STAMP's native stanza names today; Gen3D's own states on lazpy.4.

## Housekeeping for the main loop
- This /tmp report needs a row in docs/storage/in-use.tsv (rule 10).
- docs/plans/phase-14.md is new: run mkmap and map_check, and add the plan to laz-1400's Pointers.
