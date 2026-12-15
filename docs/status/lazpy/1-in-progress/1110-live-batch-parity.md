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
  must search again before the next narrow. Reset equals a fresh boot is proven only on the test app.
