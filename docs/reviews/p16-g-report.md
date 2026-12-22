# lane G report (p16-g), tip 2accb55 on b95c58c
Verdict: DONE with one miss: the 2048x2048 filter-4 load took 14.9 s (brief asked "a few seconds").
Gate: `64 passed, 7 skipped in 3.48s` (rc=0, only Windows-only skipped); `tools/docs_check.py` exit 0.
Plants: filter 4 treated as filter 2 -> RED (5 failed, 21 passed), removed. RAM 0.9 -> 0.6 -> RED (2 failed: the 3.8 and 4.7 tests), removed.
Load time: pure-Python Paeth on random 2048x2048 RGB, all rows filter 4: 24 s first draft, 14.9 s after a per-channel tight loop. It is serial per pixel; numpy would not remove that. Real files use mixed filters and are faster.
Unproven: test_one_gb_free_is_exit_13 ("need 2.9 GB") is Windows-only; runs on the PC later. Tests at :166 and :194 kept their values and pass.
Files: python/libazahar/_picture_in.py, tests/python/test_picture_in.py (26 tests), _live_win.py, test_live_spawn_win.py, docs/USING.md:944. `grep "0\.6 GB"` in python and USING.md: no hits left.
Main loop wires: docs/map/runners.md:123 "2 GB + 0.6 GB per copy" -> 0.9 (commit part stays).
in-use.tsv rows (path, owner, made, frees_when):
.claude/worktrees/p16-g	lane G	2026-12-22	p16-g merged
/tmp/libazahar-py-p16-g-report.md	lane G	2026-12-22	report read
(scratch /tmp/g/ also holds a 12 MB big.png; delete it.)
