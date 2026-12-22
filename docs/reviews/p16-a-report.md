# libazahar-py p16-a report (laz-1630 lane A, Sonnet, Mac)

## Verdicts
- **F2 PASS.** Today's lazpy.4 core, the .3dsx opens both services: mode=camera camInit=0 (setup calls and StartCapture all 0, 28 captures in 180 frames);
  mode=nfc nfcInit=0, nfcStartScanning=0, tag state 2 (searching) reached; mode=both nfcInit=0 and camInit=0, same 28 captures. No `.cia` needed.
- **F1 PASS, both contexts.** Blank camera, app waiting for a capture (g_camnfc.waiting=1, count=6, wait_rc 0) at save. Then 120 frames, one at a time,
  comparing (count, crc, waiting) per frame and the whole SD log: unbroken run, load in the same process, load in a new process with the same workdir path.
  ctx=a: all equal (count 6..25, 34 log lines each). ctx=b: all equal (count 6..25, 37 log lines each). No hang, no crash, no timeout.
  Section 3 expected a size fault with B: **not seen**.
- Check can fail: the unbroken sequence shifted by one frame (the "one frame fewer" case) differs from the loaded run, so the compare is not blind (both ctx).

## Limits of that proof (what I did not check)
- The blank picture is constant (CRC 91875CCC in a and b), so a wrong-size or wrong-context copy in the core would not change the app's CRC; the app logs its own
  asked byte count, not the core's. The B-context size fault is therefore **not excluded**, only unseen. T5 (real picture, ctx=b) stays the proof of that.
- Load was in the same save drain state (SaveInfo.k = 0), so a save with k>0 drain frames was not tried. Captures come about every 6 frames, so one completes
  about every 6 frames; the save landed in a wait, as asked, but I did not choose a frame near a completion event.
- Never ran on a real console; no NFC tag was placed (no core patch yet), so tag reading, app-area writing and `again=1` paths of the app are built but untested.
- Mac load was 52-57 (other lanes); no timing was measured. PC not used.
- Source reading for the pass: `cam.cpp:27-47` re-calls StartReceiving on load when `is_receiving` was saved; the run shows that did not break the count, so
  the dropped/duplicated completion event the plan feared did not show on this blank-picture path. Not proven it cannot happen for another timing.

## Commits (worktree .claude/worktrees/p16-a, branch p16-a, identity Guy Shtainer no-reply)
- 834d406 testapp-camnfc/ (Makefile, README, source/main.c; libctru only, own app id 0x4C5A0001, no tag data)
- 4273e94 the hooks, one commit: top Makefile target + .PHONY, `camnfc_app` fixture + CORE_FIXTURES, winlive skip lines for the three planned live files,
  `camnfc_app` in LAZ_OPTIONAL_INPUTS of macos-live.yml and test-windows-live.yml
- 599f44e tests/gate_p16_a.py (the F1/F2 script) and the storage rows
- last: map names the app (map_check had failed after the first commit; fixed)
Gate: `make testapp-camnfc` clean (-Wall -Wextra -Werror); skips_check self-test 22/22; docs_check all PASS; map_check OK;
script lines `gate_p16_a f2: PASS ...`, `gate_p16_a f1 ctx=a: PASS`, `gate_p16_a f1 ctx=b: PASS`. Logs: main checkout runs/p16/a/{f1,f2}.log (+ states, rc).
(fast.txt and w7.txt got no lines: no new live test exists yet, so nothing shows there.)

## What the plan must change
1. Section 3 F1/F2: mark both passed on lazpy.4 (blank camera); F2 fallback (.cia +0.3 h) not needed.
2. F1 pass is weaker for the size fault: C1 must keep T5 with a real picture and ctx=b (picture of non-uniform pixels and a different A size) and also compare the
   core's delivered bytes, not only the app's CRC. Keep the "cancel receive on load" patch as optional, not planned work, unless T5 fails.
3. Section 4.5 as built: `mode=both` exists (nfc then camera); `exit_at` means captures (camera) or "end after the first tag step" (nfc); `write=1`,
   `again=1` replace the "press A" / "B = reset and scan again" wording (no input handling in the app; script drives it by control file). T8 "press A" should say `write=1`.
4. The app needs `LAZ_HOST` pointing at the main checkout's build/libazhost.dylib when run from a worktree (no host built there).
5. Tests that use `camnfc_app` get (app, elf) like `probe_app`; the app's per-frame loop is paced by the camera event, not VBlank (one capture per ~6 guest frames here).
6. Plan 2.1 text "67 ms of guest time" matches: 20 captures in 120 frames is 6 frames each, so about 100 ms at 60 fps; worth a second look at the default rate (not measured further).
