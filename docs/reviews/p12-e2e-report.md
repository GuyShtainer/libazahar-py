# p12-e2e report (laz-1113 right eye, laz-1114 mic), branch p12-e2e from 89b5642 (+ brief commit 8874bd0)
Commits: 55f58e0 (tests/p11_e2e.py checks 9, 10, --phase, --only, write_golden; tests/python/test_p12_e2e_cli.py, 14 tests),
ec1f5bb (tests/data/p12-golden.json, storage rows). Nothing pushed, nothing on main.

## Gate lines (word for word)
- fast: "929 passed, 18 skipped, 175 deselected, 27 warnings in 249.53s (0:04:09)" (0 failed)
- Mac run (lock taken for this run only, released): `python3 -I tests/p11_e2e.py --phase 12 --out runs/p12/e2e-lane/mac`
  E2E 9 right eye: PASS left 0x202020 and right 0x203060 with 4 marker corners each, bottom equals factor 1
  E2E 10 mic: PASS 87.00 samples/frame (offset), 87.34 (non-zero count), 29 rows equal in two runs
  "E2E: 10/10 PASS" (checks 1-8 also PASS; load was 35-43 on the Mac)
- RED (live): LAZ_E2E_PLANT_RED=1 --only 10 (second run hears the ramp shifted by one sample):
  "E2E 10 mic: FAIL CheckFailed: the runs differ at frame 20: {... 'first': 0 ...} vs {... 'first': 1 ...}" then "E2E: 0/1 PASS".
  Unit RED: mic_verdict fails a planted changed row / missing row / flat or doubled slope (test_p12_e2e_cli.py).
- tests/data/p12-golden.json written by the run (600 log lines, 4 png digests); golden_diff vs p11-golden: 0 forbidden differences, identical.

## Design notes
- Check 9: stereo=True 120 frames; left/right 400x240, bottom 320x240; stereo_check.check_eye (bg colours + marker corners) on both eyes;
  bottom pixel-equal to a non-stereo run (same seed, ticks override 0). Left/right != each other.
- Check 10: generated 48 kHz ramp WAV, test app mic=1 hook, 300 frames, twice; slope from the guest's mic rows (write offset and non-zero
  count, 86-88 per frame); the two runs' rows equal row for row.
- --phase 11 (default) unchanged: 8 checks; --phase 12 = 10; --only N,... (3,4,5 need 2, refused with exit 2); docstring/--help no longer say "eight".
  --phase 12 writes tests/data/p12-golden.json only when check 8 passes (check 8 still compares to p11-golden).
- No anchor contradicted. Not used: S2's full-frame rects (the Shot PNGs are already cropped by L1/L3a).

## Unproven / notes
- Mac only; PC run not done (command: `python3 -I tests/p11_e2e.py --phase 12 --out runs/p12-e2e/pc`).
- Output is in MAIN runs/p12/e2e-lane/ (mac, mac-red, logs); storage rows added for it, the worktree and this report.
- tools/storage_check.py run inside the worktree reports "path gone" for all MAIN-only runs rows (it looks in the worktree); not caused by this lane.
- `dl` symlink in the worktree is untracked (ignored pattern is dl/ only); do not add it.
