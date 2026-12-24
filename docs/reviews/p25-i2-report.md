# p25 lane I, part two: live rows on lazpy.6 (Mac, 2026-12-24)

Verdict: all 17 live rows and the state test PASS on the first run. No test was changed, no guess corrected.
Fault runs: only the host fault H6 was run (RED, green after restore). The 8 core faults were NOT run: there is no
fault core (no LAZPY_FAULT text in the dev dylib, no other new dylib under runs/p25). The brief says the main
session builds it.

Worktree p25-i at 5cf67580, clean; no new commit (nothing to change).
Core: runs/p25/devcore-mac/build-core/azahar_lazpy_libretro.dylib, sha256 ca228622..., says 2126.2-lazpy.6, boots.
Host: built 23:25, nothing in host/ newer; rebuilt twice for H6 (plant, restore). Each run under maclock p25-i,
lock free at the end. build/testapp.3dsx copied from runs/p25/H (ignored by git).

## Rows (logs in runs/p25/i/)
l1.log: 7 passed, 10 deselected in 5.34s: battery, slider, steps, cheat, cycles, code_write, sleep
l2-5.log: 10 passed, 7 deselected in 14.01s: l2_asleep_state, l2_allow_again, l2_power, l3_power_home,
  l4_mute, l4_ramp, l4_after_sleep, l5_list, l5_depth, l5_read
states.log: test_s4_states_cross_lazpy5_and_lazpy6 PASSED, 1 passed in 36.45s
  l6 control(lazpy.5)=220,411f04a6734c forward=same lazpy.6 control=same back=same plant=False
  median of 20 in-memory loads: lazpy.5 798.27 ms, lazpy.6 555.76 ms (also in l6-load-times.txt). Slow in absolute
  terms on both cores; lazpy.6 is not the slower one. Not compared with any earlier baseline.
Kept state: runs/p25/states/asleep (+ .sd, .meta, .recipe.txt), made by l1.log's run.

## Faults
H6 (host/controlsev.c:213 azh__range_hit `&& 0`): test_l1_code_write FAILED, ('51','51') == ('51','52')
  (f-h6.log: 1 failed, 16 deselected in 6.36s). Restored: PASSED (f-h6-green.log: 1 passed in 5.18s).
Not run, need the fault core (CORE=<path> overrides the core in runs/p25/i/live.sh):
  CORE=<fault> LAZPY_FAULT=<name> sh runs/p25/i/live.sh f-<name>.log tests/python/test_p25_live.py -k <row>
  battery->test_l1_battery, slider->test_l1_slider, cheat->test_l1_cheat, accept->test_l1_sleep,
  allow->test_l2_allow_again (add LAZ_P25_ASLEEP=<M>/runs/p25/states/asleep), power->test_l3_power_home,
  mix->test_l4_ramp, cube->test_l5_list (test_l5_read goes red too).
  Green after = the rows above on the normal core.

## Findings
- No fault in host, python or core patches seen; no may-drop patch misbehaved.
- The session's "primary working directory" was switched to worktree p26-c2 mid-task; I stayed in p25-i by
  absolute paths and touched nothing in p26-c2.
