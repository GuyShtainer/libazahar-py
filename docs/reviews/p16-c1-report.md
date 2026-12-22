# Lane C1 report: core patch 0021 (camera), branch p16-c1

Verdict: PASS. Branch tip 480f032 (one commit on b95c58c): core/patches/0021-lazpy-camera.patch (358 lines) and tests/gate_p16_c.py. Nothing else touched. Not merged, not pushed.

## Gate lines (final run, on <DEV>/build-core/azahar_lazpy_libretro.dylib from the full step-0 build; "applied 22 patches, 0 rejects")
gate_f2 (--only keyblob,symbols --extra-names lazpy_camera_frame): `PASS symbols.ours the 25 retro_* names plus the 12 lazpy_* names`, `PASS symbols.stock exactly the 25 retro_* names`, `gate_f2: 0 FAIL, gate_c.failed 0`, exit 0.
gate_p16_c:
T1: PASS guest crc 70F69D45 = script's 70F69D45 on 4 captures
T2: PASS corners 554D 1595 FF1D 95E2 = by hand
T3: PASS t3-cam0 DA896A2A; t3-cam2 CDF34AC6; t3-cam1-default D587E8F0; t3-cam1-none 97F600D2
T4: PASS 3 logs equal (56 lines), A and B both seen
T4b: PASS capture 3 = B AB023AD0, not A DE6F6662
T5: PASS a: saved at frame 15 (k=0, count 2), 3 runs equal, crc 70F69D45; b: saved at frame 18 (k=0, count 2), 3 runs equal, crc 70F69D45
OLD: PASS state loaded, 20 captures, the picture 70F69D45 shown
gate_p16_c: 7 passed, 0 failed (exit 0)
Logs: runs/p16/c1/final-f2.log, final-gate.log.

## Planted faults (each built, run on its row, removed)
- swap R and B in RGB565 -> T1 RED (guest crc 289CDB97, want 70F69D45)
- swap U and V -> T2 RED (corners ff4d 2b95 6b1d 01e2)
- ignore camera id -> T3 RED (t3-cam2 crc DA896A2A, want CDF34AC6)
- launch::async back -> T4b RED (next capture = A)
- LoadCameraImplementation `contexts[0]` back -> T5 RED (a: the run after a load in the same process differs from the unbroken one)
None survived. Logs plant-*.log in runs/p16/c1. (First ctx0 attempt aborted on my search string matching 3 places; redone with the coordinator's string.)

## Convert time (temporary timer, not in the patch), 640x480: RGB565 0.28 ms (flip 0.30); YUV 1.37 ms (flip 1.30). Under 2 ms: no cache.

## Findings
- The guest's `count` goes up one or more frames BEFORE its `crc` is computed (CRC of 192 KB takes guest time), and the SD log lags the guest by frames. So rows read the guest's crc only after the next `waiting` (T4b first failed on this; fixed in the test, core is right).
- YUV is full-range Rec.601 (matches the Qt model's tables: Y 0..255, U/V centred on 128), integer: Y=(77R+150G+29B+128)>>8, U/V with +32896 bias. Hand work in the T2 docstring.
- Patch is 358 lines (brief estimated ~230): the new file is 190.
- T5 saves came out at k=0 in both points; both saved with guest waiting=1. T5 compares unbroken continuation, same-process load, and a new process.
- Step 3 as built: `const auto& context = camera.contexts[camera.current_context]` replaces the four `contexts[0]` in LoadCameraImplementation. No serialize changes. On state load Module::serialize already calls StartReceiving when `is_receiving`, so the empty-future path only occurs after a driver re-init; the `.valid()` guards cover it (not separately tested).
- The old-core state is made by `--make-old-state --old-state FILE --core <lazpy.4 core>`; its work folder is FILE.work (a state holds its saver's SD path); the OLD row reuses that folder and rewrites it, so it stays in place.

## Unproven
Emulator runs only; no hardware. Real apps that poll differently from our test app, both lenses at once (stereo), trimming, effects, sizes other than ctr/ds, `.valid()` empty-future path, YUV fitted pictures other than T2's one shape. Core still calls itself lazpy.4.

## State of the machine
<DEV> = runs/p16/devcore-a, built clean with 0021 (no plants, no timer), ready for C2 (its core/patches holds 0000-0021). Mac lock released (status free). No processes of mine running. Scratch outputs in runs/p16/c1/out deleted except the two T5 states.

## For the main loop to wire
1. core/README.md patch-table row:
`| `0021-lazpy-camera.patch` | Camera: export `lazpy_camera_frame(cam, rgb, w, h)` (cam 0 outer right, 1 inner, 2 outer left; 0 ok, -3 bad argument; NULL clears); a "lazpy" camera factory (new file `citra_libretro/lazpy_camera.cpp`) fits the picture to the guest's size (fill, centred crop, nearest pixel, whole numbers), applies the guest's flip, converts to RGB565 or YUV422 (Rec.601); the CAM service reads the frame at the completion event on the emulation thread (deferred, not async), tolerates an empty capture after a state load, and `LoadCameraImplementation` uses the active context. No serialize change |`
Export lists 12 -> 13 so far (`lazpy_camera_frame`); until the 21 edit use `gate_f2.py --extra-names lazpy_camera_frame`.
2. docs/storage/in-use.tsv (path, owner, made, frees_when; tab separated):
`.claude/worktrees/p16-c1	laz-1630 lane p16-c1 (C1)	2026-12-22	lane merged`
`runs/p16/devcore-a	laz-1630 core dev tree (C1 built, C2 continues)	2026-12-22	laz-1630 core freeze done`
`runs/p16/c1	laz-1630 lane c1: plant logs, two T5 states, old state, scripts	2026-12-22	laz-1630 merged and states in the library`
`/tmp/libazahar-py-p16-c1-report.md	laz-1630 lane c1 report	2026-12-22	report read`
3. Save-state library (core = <DEV>/build-core/azahar_lazpy_libretro.dylib of this build; app = build/testapp-camnfc.3dsx from main, control `mode=camera cam=0 size=ctr fmt=rgb565 ctx=b`, picture seed 11 set by `lazpy_camera_frame`; recipe = tests/gate_p16_c.py row T5, part a/b):
- runs/p16/c1/out/t5a/s.state (+ .sd, .meta): camnfc app, capture 2 done, saved right after waiting turned 1 (frame 15), context B active, camera picture set (T5 picture); fits the lazpy.4-named core with patch 0021.
- runs/p16/c1/out/t5b/s.state: same, saved on the last frame before the count goes 2 -> 3 (frame 18).
- runs/p16/c1/states/old.state (+ .work): made with the lazpy.4 core (runs/p16/core-lazpy4), camnfc app, cam=0 ctr rgb565, waiting at count 2; for the OLD row.
These states hold their saver's work path (out/t5a, out/t5b, states/old.state.work), so load them from there or re-make them from the recipe.
Run the gate from <WT>: `python3 -I tests/gate_p16_c.py --host build/libazhost.dylib --core <core> --app build/testapp-camnfc.3dsx --elf build/testapp-camnfc.elf --out <dir> --old-state <file>` under the Mac lock.
