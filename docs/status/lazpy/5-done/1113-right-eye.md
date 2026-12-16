---
id: laz-1113
title: lazpy
order: 1113
kind: step
parent: laz-1200
page: -
hours: -
---
# Right-eye (3D) image

## What it is
M host: the core renders it with side-by-side-full; a new crop gives the third screen for stereo tests. (rank 14 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-15 22:18 Spike S2 (af0ed1c5dcbfa1ed5, 22:09-22:18): SHIP. side-by-side-full factor 2 frame 800x960, content rows 240..719: left-top (0,240,400,240), right-top (400,240,400,240), bottom (40,480,320,240) plus a copy at (440,480,320,240), as predicted; right eye 0x203060 in 2D and 3d at factor_3d 0 and 100; 2D left and bottom equal factor-1 shots (0 px), right eye differs only in the counter box (app draws it left only, main.c:263); touch x>=140 stale 139 (B1 confirmed, touch refused); cost +12% frame time at load 48-50, no reliable RSS premium. Hack 7da4f19, branch deleted. Report docs/reviews/p12-s2-report.md. L1 launched (a68ffdbdb07337c76, brief docs/briefs/p12-L1.md).
- 2026-12-15 23:23 L1 host side merged eddc960 (lane a68ffdbdb07337c76, 22:18-23:21, report docs/reviews/p12-stereo-host-report.md): ABI 9 AZH_SCREEN_RIGHT/ALL, stereo crop from citra_render_3d (allow-list; factor 2 required), right PNG, layout 172 -> 174 rows. Lane: `test-host: 308113 checks, 0 failed`, fast `860 passed, 21 skipped`, live `11 passed`, golden `1 passed`; 8 planted faults RED. Joined with L2 at merge (azhost.h ABI line, HOST-API.md both sections, test_motion >= 8, layout 174). Main gate running.
- 2026-12-16 00:03 L3a stereo Python (lane a948bb906cd8fdf88, report docs/reviews/p12-stereo-py-report.md) merged 7428d85: fast "879 passed, 18 skipped, 172 deselected"; 5 planted faults all RED. Emulator tier not run on the Mac (S1 held the lock); run on the PC by the main loop.
- 2026-12-16 00:11 L3a emulator tier on the PC (lazpy.3 core, DLL from main): first run 2 failed of 41 (test spawned `python -I -m libazahar`, -I drops PYTHONPATH; test assumed right_eye() leaves earlier screens() views alone, but it reuses the map top slot). Test fixed, right_eye docstring says so; test_p12_stereo_py_live.py "3 passed in 4.70s" and "3 passed in 4.46s". Mic host + mic py live + stereo host + golden + p12 app all passed in those runs (39 passed). Mac fast after both merges "907 passed, 19 skipped, 176 deselected".
- 2026-12-16 00:18 E end-to-end merged (lane a6df12e87f8f0c1be, 00:04-00:11, report docs/reviews/p12-e2e-report.md): tests/p11_e2e.py --phase 12 adds check 9 right eye and check 10 mic, tests/data/p12-golden.json. Lane: Mac `E2E: 10/10 PASS`, RED fires; main fast after merge `929 passed, 18 skipped, 176 deselected`. PC run pending.
- 2026-12-16 00:23 L4 live protocol 5 merged (lane aaa86e45a1810e78d, 00:04-00:17, report docs/reviews/p12-live-report.md): live start --stereo / --mic FILE, shot replies carry right when stereo, status shows stereo and mic, mic.wav copied into the session, recipe and replay carry both flags. Lane: fast `920 passed`, live gate tests/python/test_p12_live_live.py passed (replayed right PNG sha equal, 12/12 mic rows), 7 planted faults RED. Main fast after merge `940 passed, 18 skipped, 177 deselected`. PC run pending.
- 2026-12-16 00:25 PC run of E and L4 (runs/p12/pc2/run.log, PC core lazpy.3, DLL built from 70d12ff): `E2E: 10/10 PASS` (9 right eye left 0x202020 right 0x203060, 10 mic 87.00 samples/frame, 29 rows equal in two runs); test_p12_live_live.py + test_p12_e2e_cli.py + test_p12_stereo_py_live.py `25 passed in 9.28s`.
- 2026-12-17 00:51 Closed with phase 12 (laz-1200 Evidence): shipped, Mac and PC E2E, PC live restaged 22:06.

## Pointers
- docs/research/feature-gap.md (rank 14 and its area table, with citations).

## Lessons and notes
- Deferred from phase 11 to the phase 12 host wave (docs/plans/phase-11.md D1, section 10): lowest value of the top 15 after the mic, and no requester asked.
- Needs a spike on the side-by-side-full layout (core_settings.cpp:534-557, :1023-1035) and a new crop; host/crop.c:9-30 handles only the default layout. No core patch expected.
