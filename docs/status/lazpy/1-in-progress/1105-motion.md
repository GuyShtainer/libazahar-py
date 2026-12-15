---
id: laz-1105
title: lazpy
order: 1105
kind: step
parent: laz-1100
page: -
hours: -
---
# Gyro and accelerometer

## What it is
M host: the core implements motion through the libretro sensor interface; our host refuses it (host/env.c:230). (rank 6 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-15 18:24 L5a (host side, ABI 7 to 8) launched: one sonnet builder (a006f1f9c2bd2b680), brief docs/briefs/p11-motion-a.md, worktree .claude/worktrees/p11-motion, branch p11-motion from main 77c560abb8.
- 2026-12-15 18:40 L5a handed back (a006f1f9c2bd2b680; branch p11-motion 181dfc5..af8c696): make check, make ok; "test-host: 308088 checks, 0 failed"; planted RED: gyro in deg/s, accel x/y swapped, neutral z 0 (held and script), 14-field line accepted. azhost under the Mac lock, 15-field script with citra_enable_motion=enabled: accel exact (500/-250/-750 mg -> 256/-128/-384), gyro signs right and non-zero; 7-field script az -512 enabled, 0 by default; 14-field exits 2. NOT green: pytest not-slow 3 failures (Python still packs 9-int records: test_exact_args x2, test_held_after_an_early_stop) and test_p11_golden fails ("input record 1: frame is outside 1..frames"). Report /tmp/libazahar-py-p11-motion-a-report.md.
- 2026-12-15 18:41 DECISION (main loop): L5a does not merge alone (main would go red); L5b builds on branch p11-motion in the same worktree and both merge together. The plan's gyro band is not a gate: the core scales gyro by wall-clock frame time (unpaced 96 fps: 0.01-0.09x of the 60 Hz value; with a 16 ms pace 1.0-1.5x, where the 57x deg/s fault also lands near 1x), so L5b gates on gyro sign + non-zero and measures the paced band once; the scale pin stays item 1115. L5b launched: one sonnet (ab148537288b08794), brief docs/briefs/p11-motion-b.md.

## Pointers
- docs/research/feature-gap.md (rank 6 and its area table, with citations).

## Lessons and notes
- None yet.
