---
id: laz-1109
title: lazpy
order: 1109
kind: step
parent: laz-1100
page: -
hours: -
---
# Title info from the app's SMDH

## What it is
S Py: mGBA's game_title/game_code equivalent from the icon data, for reports and pool bookkeeping. (rank 10 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-15 09:03 wave 1 lane started from plan Rev 1 (docs/plans/phase-11.md section 5).
- 2026-12-15 09:49 merged 96ea34e (lane p11-app 7bbbdbc..77aa484): title.py (3DSX, CIA, NCCH, NCSD), TitleInfo, title_info and Emulator.title exported, `info APP [--json]`, opt-in test app hooks cheatword/kbd/motion. Gate: fast tier 675 passed, 18 skipped; test_p11_app_live.py 5 passed (title 'lazpy test app'; default run has no hook lines; cheat logs word=1a2b3c4d; kbd once; motion every 10 frames); old vs new test app default run 90 frames: log lines after the start line and 4 PNG hashes equal. Planted REDs: SMDH offset RED, hook without key RED (host_test). Motion-enable RED not provable until the host feeds motion (L5a). Report /tmp/libazahar-py-p11-app-report.md.
- 2026-12-15 11:02 done: D2 on the PC (main ebbb875f34, DLL D:\\lazpy\\live\\host\\ebbb875f34, sha 82463944...): test-host 308070 checks 0 failed; check_layout passed (host abi 7, python abi 7, 165 fields); PC not-slow tier 745 passed 27 skipped; the 17 phase 11 test files with slow 225 passed 1 skipped (no lsof on Windows).

## Pointers
- docs/research/feature-gap.md (rank 10 and its area table, with citations).

## Lessons and notes
- None yet.
