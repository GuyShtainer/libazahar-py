# p13-ex report (laz-1300, lane E2: one example for the debug API)
Worktree .claude/worktrees/p13-ex, branch p13-ex from 06a6c1a. Commit 054ebe0 (identity no-reply, hooks passed). Not merged, not pushed.
Files: examples/debug_break.py (56 lines), examples/README.md (+1 bullet), docs/USING.md 12d (+1 line), tests/python/test_debug_break_live.py.
API matched USING 12d: no stop-rule trigger.
Example output (LAZ_CORE=build-core lazpy.4 dylib):
  stopped by breakpoint: pc=0x1019d4 r0=120
  after step(1): reason=frames pc=0x1019d8
  stopped by watchpoint: addr=0x125dac value=0xc0ffee96 size=4 pc=0x101cf8 pc_exact=True
  debug_break ok
Gate:
- new test, LAZ_REQUIRE_EMULATOR=1: "1 passed in 1.83s"
- plant (reason string "breakpoint" -> "breakpointX" in the example): RED, "1 failed in 1.12s"; reverted (git diff clean)
- pytest -m "not slow" tests/python: "1048 passed, 18 skipped, 193 deselected in 156.89s (0:02:36)"
- tools/docs_check.py: rc 0, PASS links / first-paragraph / images
Logs: runs/p13/ex/{new-test,plant,fast,docs}.log (main checkout).
Open items: item file 1300 not touched (no Evidence line, no hours.tsv row, no storage rows for runs/p13/ex or the worktree: main loop to book). Untracked `dl` symlink in the worktree (gitignore has "dl/"); not committed. Test skips on a core without lazpy_break exports (or fails under LAZ_REQUIRE_EMULATOR=1). No mkmap/map_check run for the new files.
