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
- 2026-12-15 18:55 L5b handed back (ab148537288b08794; branch p11-motion af8c696..4e4871f): Motion item, Held neutral accel z -1000, 15-int records, Emulator(motion=True) / run --motion / set_input(motion=), parse_script 7/9/15 fields, positional Held fixed in _live_steps and the recipe stride, USING 4a and 6b. Planted RED: neutral z 0, 9-field line packed with motion garbage, motion=True without the option. Accel exact 256/-128/-384, neutral 0/0/-512; gyro axes: app gx<-x, gy<-z, gz<-y (same sign; L5a's '-y' was wrong); paced 16 ms 1.41-1.50x, unpaced 0.01-0.09x. Golden needed no re-record. Report /tmp/libazahar-py-p11-motion-b-report.md.
- 2026-12-15 18:56 merged into main c224336 (L5a + L5b); main gate at load 11-20: "test-host: 308088 checks, 0 failed"; fast "803 passed, 17 skipped, 150 deselected"; under the Mac lock test_p11_motion_live + test_p11_golden + test_p11_app_live "12 passed in 11.02s". Worktree and branch removed. Stays in progress until D3 (Windows). Notes for lane F / L7b: the live recipe writes only 7 or 9 fields (L7b); after a 15-field line, a later 7/9-field line keeps motion in Python but resets it to neutral in the C reader (untested live).
- 2026-12-15 19:15 D3 (a6a619085f56b2074, PC, main c2243364d8): "test-host: 308097 checks, 0 failed"; "LAYOUT check_layout passed; host abi 8 python abi 8 n_fields 170"; ABI 8 DLL D:\lazpy\live\host\c2243364d8\libazhost.dll sha256 193b6947ed54c6a29aedce968d4c850c15c13f4a2fc820feed5bb7d5daed233b; Windows azhost motion: 15-field accel exact ax=256 ay=-128 az=-384, gyro gx=4 gy=8 gz=-6 (signs right); 7-field 0 0 -512 / default 0 0 0; 14-field exit 2. test_p11_motion + test_p11_motion_live pass on the PC. Fast tier "1 failed, 792 passed, 27 skipped" and phase-11 files "2 failed, 266 passed, 1 skipped": both failures are live search --narrow equal VALUE, "unrecognized arguments" on the PC (Python 3.10 argparse; laz-1110, not motion). Motion DONE on Mac and PC. Report /tmp/libazahar-py-p11-d3-report.md, log runs/p11/d3/job.log.

## Pointers
- docs/research/feature-gap.md (rank 6 and its area table, with citations).

## Lessons and notes
- None yet.
- 2026-12-15 (L5a/L5b, measured): the core scales gyro by wall-clock frame time: unpaced (~96 fps) the guest sees
  0.01-0.09x of the 60 Hz value, paced 16 ms/frame 1.0-1.5x; at that pace a deg/s-for-mdps (57x) fault also lands near
  1x, so the band catches nothing until the scale is pinned (1115). Accel: mg*512/1000 exact; neutral az -512.
  Gyro axes in the test app: gx<-x, gy<-z, gz<-y, same signs. A host ABI bump that changes the input record size
  cannot merge without the Python packing (main goes red: "input record 1: frame is outside 1..frames"): host and
  Python halves of a record change merge together.
