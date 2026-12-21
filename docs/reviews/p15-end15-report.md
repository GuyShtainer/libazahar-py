# end15 report
Branch end15 (worktree .claude/worktrees/end15), base d9fd2c4, never pushed, main not merged in.
Commits: 130a4fb (holder D7), 99b2062 (live.py :433/:439, test_p15_end.py tests 8-12,15, USING.md folder paragraph), 562cf8e (laz-1500 pending release).
Gate 1 (laz-1510 files + neighbours): 107 passed, 6 skipped (needs-core), 0 failed.
Gate 2 (adds test_p15_pending, test_live_steps, test_p11_live2b, test_p13_live): 191 passed, 6 skipped, 0 failed (runs/p15/end15/gate2.log).
Planted faults, test_p15_end.py: A end.json outside _quietly RED (8,9,15); B traceback not logged before _end RED (8); C short reply left out RED (11); D comment flushes again RED (12a,12b); E continue kept at live.py:433 RED (15). Commit-check fault is admit15's.
laz-1500 fault (drop pending items from the run inputs): RED, 4 failed (a,b,c,f), 4 passed.
Unproven: no emulator run; test 7a/7b and the guest-side 9-vs-10 frame effect are for main after merge. Not hardware.
