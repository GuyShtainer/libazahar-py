# Lane e, part one: end-to-end checks 33 to 38 (camera, tags, live session)

**Verdict: PASS on the Mac.** Written by the lane's agent, run by the main loop on 2026-12-22 18:01 to 18:19 from abc1f49, on the rehearsal core
(sha256 starts 70d118f8), at a machine load of 40 to 270. Not covered: the PC, the final lazpy.5 core, checks 39 and 40 (part two).

| Run | Result |
|---|---|
| quick, 33-38 | 6/6 PASS |
| r1, the same on the lazpy.4 core (must fail) | 0/6 PASS, "camera / nfc needs core lazpy.5" |
| r2, the tag file's name planted in the state (must fail) | 36 PASS, 37 FAIL "the state holds 'q7w4.bin'" |
| mac1, `--phase 16` | 37/38 PASS, 1 SKIP (18, covered elsewhere); wrote the golden |
| mac2, `--phase 16` | equal to the golden, 37/38 PASS, 1 SKIP |
| p13, `--phase 13` | equal to its golden, 31/32 PASS, 1 SKIP |

The golden is not committed: part two records it on the final core with all 40 checks. This one is `<MAIN>/runs/p16/e/p16-golden-33to38.json`.
The app files of these runs are in `<MAIN>/runs/p16/e/apps`; do not publish the camnfc and uds ones (an absolute build path is inside).

`<MAIN>` = the main checkout, `<WT>` = `<MAIN>/.claude/worktrees/p16-e`, `<OUT>` = `<MAIN>/runs/p16/e`.

## Commits (branch p16-e, base e0b6ae9, not pushed, not merged, tree clean)
- 25756ee tests/p16_e2e_checks.py: checks 33 to 38
- 0400099 tests/p11_e2e.py (phase table, one `phase_golden` for 13 and 16) and tests/python/test_p12_e2e_cli.py
- abc1f49: no code change

## Done
- Step 0: host and the test apps built in `<WT>/build`; `<OUT>/apps.sha256`. Do not rebuild them (`<WT>/build` is git-ignored).
- Step 1: 16 accepted, 14 and 15 refused, 13 still has 32 checks. Golden test for 13 and 16: written once, then "equal", and a changed value gives
  "DIFFERS from" with exit 1 and leaves the file alone. It uses a stand-in check, no emulator.
- Step 2: 33 camera_picture, 34 camera_change, 35 tag, 36 tag_state, 37 state_no_path, 38 live_devices.
  Checked without an emulator only: both pictures have 96000 different pixels and share none; the check's PNG reads back equal through the product's PNG reader.

## Gate
- fast, on 0400099: "1337 passed, 19 skipped, 225 deselected, 27 warnings in 360.45s (0:06:00)", rc=0 (skips: 18 Windows only, 1 "already nicer than 5")
- docs_check: numbers, forbidden, gated, quickstart, steps, links, first-paragraph, images all PASS

## What the next part must add
- 39 and 40: functions in tests/p16_e2e_checks.py, and two rows in `PHASE16_CHECKS` (line 266). tests/p11_e2e.py needs no edit: table, count and help follow the list.
  The app path: `camnfc` (line 43) is for testapp-camnfc only; testapp-uds needs the same lookup. 39 puts `net_packets` and `net_counts` into `ctx.p16`.
- tests/python/test_p12_e2e_cli.py line 39: the list of names from 33 on gets the two new ones.
- The golden: recorded on the final core with all 40 checks, then committed (`GOLDEN_P16`, tests/p11_e2e.py line 49). Expected keys from 33-38: camera_crc, camera_change_crcs, nfc_results, nfc_appcrc.
- R3 (39 drops every tenth packet). Step 5, the PC: nothing of it was started.

## Findings
1. The brief's `live status` (check 38) is not a command-line verb. The check asks through `live.attach(name).call("status")` in a small process of its own.
2. `status` names the lenses that have a picture, not the picture file. The check wants the three lens names and `tag_on`.
3. testapp-camnfc, -uds and -probe built in `<WT>` differ from `<MAIN>/build` in size and sha256; testapp is identical. The camnfc and uds .3dsx (the two I looked at) each hold
   one string with an absolute build path, so the build folder is the likely cause (not proven). Ship the PC the very files, and do not publish these binaries as they are.
