---
id: laz-1114
title: lazpy
order: 1114
kind: step
parent: laz-1200
page: -
hours: -
---
# Microphone from a WAV

## What it is
M host: the core reads the libretro mic interface; feed it from a file. (rank 15 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-15 22:15 Spike S3 (aeb5e6d9d57d80b36, 22:09-22:14): SHIP with the rate documented. Interface asked once per boot and per state load; read_mic(128) once per frame from frame 12; samples in order, steps 1-2 mean 1.4712 (expected 1.4666), one wrap at 32768; two runs md5-identical (59 rows); guest gets 86.998 samples/frame vs ~545 needed at 32.7 kHz (~6.3x slow); all callbacks on the run thread; a load closes and reopens the mic outside retro_run (10-frame gap). Hack e1dc00f, branch deleted. Report docs/reviews/p12-s3-report.md. Design frozen (brief docs/briefs/p12-L2.md); L2 launched (a2aefe505a8a45f8e). Read-size patch filed for phase 13.
- 2026-12-15 22:53 L2 host side merged f92a79c (lane a2aefe505a8a45f8e, 22:15-22:43, report docs/reviews/p12-mic-host-report.md): ABI 9 azh_mic_feed / azh_mic_info, host/mic.c (exact int64 due(n), 8 MiB cap) + host/mic_cb.c, `azhost run --mic RAW`. Lane: emulator gate `4 passed` (87.000 samples per frame, slope 1.471, two runs identical, file and raw loads restart at 0, no feed no interface), 7 planted faults RED. Main gate after merge: `test-host: 308234 checks, 0 failed`, `check-obinary: ok 11 open() sites`, `test-version ok`, fast `864 passed, 18 skipped, 159 deselected`. Left: L3b Python/CLI WAV side, the emulator gate on main, PC D2.
- 2026-12-16 00:03 L3b mic Python (lane ab769f99ac7ea2f43, report docs/reviews/p12-mic-py-report.md) merged edbab37: unit "29 passed", 6 planted faults RED; after the join with L3a: "108 passed" (cli, api, both p12 py files), docs_check clean. Emulator tier on the PC by the main loop.
- 2026-12-16 00:11 L3b emulator tier on the PC: test_p12_mic_py_live.py passed in the two 41-test runs (only the 2 L3a test bugs failed). Mac rerun of test_p12_mic_host.py after the Windows fix "3 passed in 18.83s".
- 2026-12-16 00:18 E end-to-end merged (lane a6df12e87f8f0c1be, 00:04-00:11, report docs/reviews/p12-e2e-report.md): tests/p11_e2e.py --phase 12 adds check 9 right eye and check 10 mic, tests/data/p12-golden.json. Lane: Mac `E2E: 10/10 PASS`, RED fires; main fast after merge `929 passed, 18 skipped, 176 deselected`. PC run pending.
- 2026-12-16 00:23 L4 live protocol 5 merged (lane aaa86e45a1810e78d, 00:04-00:17, report docs/reviews/p12-live-report.md): live start --stereo / --mic FILE, shot replies carry right when stereo, status shows stereo and mic, mic.wav copied into the session, recipe and replay carry both flags. Lane: fast `920 passed`, live gate tests/python/test_p12_live_live.py passed (replayed right PNG sha equal, 12/12 mic rows), 7 planted faults RED. Main fast after merge `940 passed, 18 skipped, 177 deselected`. PC run pending.
- 2026-12-16 00:25 PC run of E and L4 (runs/p12/pc2/run.log, PC core lazpy.3, DLL built from 70d12ff): `E2E: 10/10 PASS` (9 right eye left 0x202020 right 0x203060, 10 mic 87.00 samples/frame, 29 rows equal in two runs); test_p12_live_live.py + test_p12_e2e_cli.py + test_p12_stereo_py_live.py `25 passed in 9.28s`.
- 2026-12-17 00:51 Closed with phase 12 (laz-1200 Evidence): shipped, Mac and PC E2E, PC live restaged 22:06.

## Pointers
- docs/research/feature-gap.md (rank 15 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 12 host wave (docs/plans/phase-11.md D1, section 10): rank 15 of 15, and no requester asked.
- The host refuses GET_MICROPHONE_INTERFACE (host/env.c:229). The core polls the mic every retro_run, so feeding a WAV needs a sample-pacing design tied to emulated time, not wall time. No core patch expected.
