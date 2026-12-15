---
id: laz-1110
title: lazpy
order: 1110
kind: step
parent: laz-1100
page: -
hours: -
---
# Live steps: wait for text, drag, audio, threads

## What it is
S Py: bring live sessions up to the batch API's steps. (rank 11 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-15 09:03 wave 1 lane started from plan Rev 1 (docs/plans/phase-11.md section 5).
- 2026-12-15 09:40 merged 374a7a4 (lane p11-live 43bc1a0..b529fcb): steps until/drag, live do --audio, live threads, LIVE_PROTOCOL 2 with the restart message. Gate: test_p11_live_steps.py 31 passed (fake holder); live under the Mac lock 2 passed in 15.00s (drag rows (20,30)..(220,200), 11 rows; until stopped by sd_text on 'ready f='); planted REDs all 5 RED (drag one short, mid-list until, WAV size counts header, no protocol check, no restart message). After merge: 63 passed (live steps + reset + abi). Left: threads and --audio against the real core, and the PC run in deploy D2. Report /tmp/libazahar-py-p11-live-report.md.
- 2026-12-15 10:27 wave 3 lane L7a started (brief docs/briefs/p11-live2a.md), live verbs for domains, search, reset, title.
- 2026-12-15 11:02 L7a merged 6a880e0 (lane 4bc2ac8..c03a8c5): live domains, search with narrow kept in the holder, live reset with SD snapshot and a new recipe segment, title in session.json and live list; live protocol 3; lane fast 774 passed; live 1 passed (segments before and after the reset replay with 0 pixels differing); golden passed; 4 planted faults RED; after merge main fast tier 779 passed. L4 part ran on the PC in D2. L7b (motion step, start flags, recipe keys) still to come.
- 2026-12-15 19:02 L7b launched (live motion step, start --motion/--cheats/--keyboard-text, recipe keys, 15-field columns): one sonnet (a8991d5bc2a534e95), brief docs/briefs/p11-live2b.md, worktree .claude/worktrees/p11-live2b from main ec518712b8. Mac only, runs beside D3 (PC); merges after D3.

## Pointers
- docs/research/feature-gap.md (rank 11 and its area table, with citations).

## Lessons and notes
- None yet.
- 2026-12-15 (L7a): a `changed` narrow after frames where the searched value did not change empties the kept set; a test
- 2026-12-15 19:13 L7b handed back GREEN (a8991d5bc2a534e95), branch p11-live2b commits bb0d6f1, a57cefe, 9d5940f, 6fc397f: test-host 0 failed; fast "821 passed, 20 skipped"; live tests "12 passed in 39.62s"; 3 planted faults RED; replay hashes equal (top 713fc954, bottom 76c39694). Live protocol 3 -> 4; step motion refused without --motion; keyboard text 1-10 chars, not with --state. Report /tmp/libazahar-py-p11-live2b-report.md. Not merged yet.
- 2026-12-15 19:16 PC bug found by D3 (laz-1105 Evidence): `live search --narrow equal 0x..` exits 2 "unrecognized arguments" on the PC's Python 3.10 (optional VALUE positional is consumed empty before --narrow); fails test_cli_search_and_narrow and test_search_narrow_reset_and_recipe_across_the_reset there, passes on the Mac. Fix after the L7b merge, then a PC rerun of the two tests (D4).
- 2026-12-15 19:22 merged p11-live2b into main a5337f6 + the --narrow fix (--narrow carries OP and VALUE itself; proven under macOS /usr/bin/python3 3.9: old code "unrecognized arguments: 0x10", fixed code {'narrow': 'equal', 'value': 16}; new test test_narrow_value_parses_on_every_python). Main gate at load 13-18: "test-host: 308088 checks, 0 failed"; fast "825 passed, 17 skipped, 151 deselected"; under the Mac lock motion/golden/app/live2a/live2b/live steps/recipe live files "20 passed in 42.97s". Worktree and branch removed. Left: D4 (Windows: L7b files + the two narrow tests), the PC restage (ABI 8 + protocol 4).
- 2026-12-15 19:23 PC live install restaged (main loop): "stage: ok sha=7028228308 host=193b6947 core=cf1319aa" (ABI 8 DLL D:\lazpy\live\host\c2243364d8, live protocol 4); live list ok, every session ended, none touched; 3DP told. (First try reran the old upload: install.sh and locked-install.sh hard-code the PC folder p10-pc-stage, so the pc runner sub-folder must be p10-pc-stage.) 19:25 PC check of L7b + the --narrow fix launched: one sonnet (a2599d8eb330b0251), brief docs/briefs/p11-d4.md (an extra check before R; the plan's final D4 still comes after F).
- 2026-12-15 20:41 PC check of L7b + the --narrow fix (a2599d8eb330b0251, main 7028228308, ABI 8 DLL sha 193b6947.. checked): changed files slow included "78 passed in 218.35s"; test_cli_search_and_narrow passed in every PC run (fix holds on Python 3.10); fast tier "1 failed, 783 passed, 43 skipped, 150 deselected, 16 errors" (errors: build/libazhost.dll not shipped) then under heavy PC load "5 failed, 779 passed ... 15 errors" (the 5 live holder tests passed twice on rerun: "72 passed", load flakes). One load-sensitive phase 10 test, test_live_exits::test_k_a_source_changed_while_the_sd_was_built_fails_the_start, failed 3 of 4 PC runs ("assert (0 == 14)"), passes on the Mac and passed in D3; final D4 reruns it. Installed live tool: start d4pc --motion ok (protocol 4), do with motion + wait 5 exit_code 0 (35 frames), stop ok. Report /tmp/libazahar-py-p11-d4-report.md. DONE: live parity works on Mac and PC.
  must search again before the next narrow. Reset equals a fresh boot is proven only on the test app.
