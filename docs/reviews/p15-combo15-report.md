# combo15 (laz-1500) report
Branch combo15 from d9fd2c4, worktree .claude/worktrees/combo15. Commits: 71082da (step, protocol 7, do-refusal table, pins moved to LIVE_PROTOCOL), afb29e3 (USING.md combo row + protocol paragraph), 7492009 (tests 1-7).
Closing grep `grep -rnE 'protocol.{0,12}== ?6' -i tests`: prints nothing. libazahar imports from the worktree (conftest puts worktree python/ first).
Gate (/usr/local/bin/python3 -m pytest -q on test_live_steps, test_p13_live, test_live_recipe, test_p11_live_steps, test_p11_live2a, test_p15_combo_live): "144 passed, 1 skipped in 84.97s" (the skip is test 7: needs build/testapp-probe, which the worktree lacks; it collects).
Planted faults: release at f+N+1 -> RED (5 failed: tests 1, 2, 3, recipe 6 ...); trailing items skipped -> RED (10 failed incl. the 7b-unit test). Both reverted.
Unproven: tests 7a/7b (live probe app, emulator) were not run; the probe app is at runs/p9/905/ in main, so copy to build/ and run under the Mac lock. Circle read values (113, -75) and ZR = ir_keys 0x8000 are taken from the plan/Buttons enum, unverified live. Faults for 7a/7b not run for the same reason.
Not done: status item laz-1500 (Evidence/move) and hours.tsv left to the main loop (shared files, other lanes).
