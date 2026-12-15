---
id: laz-1010
title: lazpy
order: 1010
kind: step
parent: laz-1000
page: -
hours: -
---
# Feature inventory: libmgba-py, mGBA scripting and the 3DS against what we have

## What it is
A full feature list of libmgba-py and the mGBA scripting surface, plus all 3DS-only features (two screens, 3D stereo,
touch, mic, camera, gyro, local wireless, NFC, RTC...), set against libazahar-py today, with a ranked gap list.

## Exit gate
docs/research/feature-gap.md written and cited; the top gaps filed as items.

## Evidence
- 2026-12-15 07:06 Guy: "im certain that when i started this project i asked you to make a list of all the features of mgba-py
  so we would also have everything it has. But of course we need more as its 2 screens but even 3 if we consider the
  3D. And we have wireless, mic, touch etc etc. And i see you missed memory reading, so comon, conduct a research to
  see what more was missed". Opus research agent launched (a86c1298a1eeac283).

- 2026-12-15 07:23 docs/research/feature-gap.md written (agent a86c1298a1eeac283): 132 features in 15 areas, 58 have, 25 partial, 43 missing, 4 not possible on this core (firmware keys/system titles, Home Menu, libretro-API cheats, online services), 2 n/a. Top gaps filed: phase 11 (laz-1100) with steps laz-1101..1114 in 4-not-started.

## Pointers
- docs/USING.md headings (what we have), docs/PLAN.md section 2.5 (API shape from libmgba-py), docs/research/prior-art.md.

## Lessons and notes
- Memory reading exists for runs (USING 12a, ABI 3); live sessions lack it (laz-1008 queued).
