# laz-1900 phase 19, lane T2: M2, does saving a state change the run?

Commit on p19-t2 (not pushed): tools/save_effect.py (see git log -1).
Sums: core 0451569ebd73, host 20596f0bf419; testapp-3d f076f4a2c53f, testapp-tone 8ab4b6a21840, REAL 9299f4ec3ad2.
Mac, loaded (load 27-31). Not a timing run. status_check --strict-handoff OK, map_check OK.

## Runs (MAIN/runs/p19/mac/m2/; run.sh takes the lock as p19-t2, one scene per invocation)
- plant/   : --plant poke --scene testapp-3d (N1, N2, F)
- testapp-3d/, tone/, REAL/ : the real run, once each; save_effect.json, out.txt, four host logs
The plan writes one command for three scenes; it was run as three (one per scene) so the lock is per scene.
Each scene has its own JSON. Work folders (SD copies) were deleted by the script; none left.

## Planted fault, RED (word for word)
  planted: watch_word at 0x00125dac written after frame 700, in block 00100000+0003c000:00002; memory F against N1: 1 block(s) differ, first 00100000+0003c000:00002; poked block named: yes
app f076f4a2c53f  scene testapp-3d: FAIL (F)
machine loaded (load 29.37060546875 -> 31.23095703125)
FAIL
Green without the plant (testapp-3d of the real run): "app f076f4a2c53f  scene testapp-3d: PASS" / "PASS".
Only memory differed in the plant: the poked word is not shown or logged by the app. In F the second batch was split
at frame 100 to make the write (only in the planted run).

## Real run: N2, F, R against N1, all "same" in every column
| scene | pictures | log rows | sound (batches) | SD files | 64 KB blocks | back() vs F@1200 (pictures, log, SD) | verdict |
|---|---|---|---|---|---|---|---|
| testapp-3d | 18 (18 distinct) | 2098 | 3, all zero: says nothing | 2 | 2087 (11 regions, 136404992 B) | 6, 1498, 2 same | PASS |
| tone | 18 (1 distinct, black: says nothing) | none compared | 3, not zero, all different | 2 | 2088 (11 regions, 136404992 B) | 6, -, 2 same | PASS |
| REAL | 18 (18 distinct) | none compared (its logs are in the SD list) | 3, not zero | 33 | 2140 (12 regions, 139755520 B) | 6, -, 33 same | PASS |
Every save: k=0 (frame_total unchanged over it). State bytes: testapp-3d 221358-221652, tone 210413-213274,
REAL 12657621-12667897.

## Unproven / limits
- One run per way per scene, one Mac, one core build. Equal here does not promise equal for every app.
- k=0 counts VBlanks only; that the guest stood still is not proven by it (the equal results are the evidence).
- Memory was compared at frame 1800 only (by design); a difference that healed before then is seen only through
  pictures, log, sound, SD.
- back() tested with nothing held at frame 600 and on file states only; sound and memory were not compared there.
- Regions come from domains(): IPC mapping and plugin framebuffer are not probed. Not register/GPU-internal state.
- Windows: the script has not run there (the PC's run is testapp-3d only; needs LAZ_HOST, LAZ_APPS if apps are not in
  <tree>/build). The "loaded" word there is "unknown" unless run under quiet_run.py.

## Left for the main loop
- mkmap after the merge (new script tools/save_effect.py).
- docs/storage/in-use.tsv: row for /tmp/libazahar-py-p19-t2-report.md (MAIN/runs/p19 is mapped already).
- Move the table into docs/research/phase-19-measurements.md.
