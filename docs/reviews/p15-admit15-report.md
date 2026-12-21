admit15 (laz-1510 L2b): branch admit15, worktree .claude/worktrees/admit15, one commit e7d2cd4 on d9fd2c4.
Changes: _live_win.free_commit_gb() + seam LAZ_LIVE_FREE_COMMIT_GB (needs LAZ_LIVE_TESTING=1), COMMIT_PER_SESSION_GB=0.6 placeholder, comparison after RAM in check_ram; _live_sd._place stats before os.link; test_live_spawn_win (passing case sets both seams; new commit test 13, Windows-only reading test 14 skipped on Mac); test_live_sd test 16; time.sleep(1) removed from test_live_exits test_k (5 consecutive passes without it); USING.md, runners.md.
Gate: "58 passed, 8 skipped in 89.34s" (test_live_sd, test_live_spawn_win, test_live_exits). libazahar.__file__ was the worktree's.
Faults: commit comparison removed -> RED (test_low_commit_headroom...); stat after link -> RED (test_a_source_changed_right_after_its_link_is_seen). Both reverted.
Unproven: test 14 and the Windows start test (skipped on Mac); the 0.6 GB commit constant is a placeholder for the PC lane; no emulator run.
Not done: status item move / docs/hours.tsv / storage rows (main checkout read-only for me).
