# laz-1300: one example for the debug API (lane p13-ex, worktree .claude/worktrees/p13-ex, branch p13-ex from main 06a6c1a453)

NIGHT DECISION work: Guy left "examples for the debug API" open (lane E2); the night rule takes the recommended option
(add one example). The lane stays UNMERGED until Guy says good morning, so keep it to its own commits.

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md`.
Commands: `docs/map/runners.md` (Mac section). API: `docs/USING.md` section 12d (lines ~721-734) and the code it
names. House style for examples: `examples/README.md` (stdlib + package only, prints `<name> ok` last, one plain line
and non-zero exit on failure, core from `LAZ_CORE`; "our core only" examples print `needs our core: see README, Two
cores` and exit 3, as `examples/memory_watch.py` does). Test app symbols: `tests/p13_watch_cost.py` shows how to read
an address from the ELF (g_cheat_word); the phase 13 checks in `tests/p11_e2e.py --phase 13` show bp_target / watch_word use.
Item: `docs/status/lazpy/1-in-progress/1300-*.md`.
Stop rule: if the API differs from USING 12d, stop and report (that is a doc bug to report, not to fix here).
Never commit on main; commit in the lane. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only, one emulator job at a time under the Mac lock (`sh tools/maclock.sh wait p13-ex 1800`, release in a
trap). Never kill another session's processes. No window ever.
Disk: run output in <MAIN>/runs/p13/ex/ only (MAIN = /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py).
Core: MAIN/build-core/azahar_lazpy_libretro.dylib (fresh lazpy.4, sha 7edec3b9…); never runs/p9/devcore-mac (stale).
Setup: `git worktree add -b p13-ex .claude/worktrees/p13-ex main`, then symlink vendor, dl, build, build-core from MAIN
as earlier lanes did (check how with `ls -la` on MAIN first; read-only use).

## Steps
1. **examples/debug_break.py**: boot the test app; set a breakpoint on `bp_target` (address from the ELF symbol), run
   until the stop, print the reason, PC and r0 from `regs()`, `step(1)` and show PC moved, remove the breakpoint;
   then a write watch on `watch_word`, run to its stop, print address/value/size and `pc_exact`; continue and check
   frames still advance. Our core only (exit 3 with the standard line on another core). Under ~80 lines.
2. **examples/README.md**: one bullet in the same style. **USING 12d**: one line pointing at the example.
3. **Test**: add it to the test that runs the examples (find it: `grep -ln examples/ tests/python/*.py`, or add a small
   slow test beside `test_verdict_live.py`), skip on a core without `lazpy_break`. Plant: break the expected reason
   string in the example; the test goes RED; revert.
4. **Gate**, once: the new test with `LAZ_REQUIRE_EMULATOR=1`, plus `python3 -m pytest -q -m "not slow" tests/python`
   and `python3 -I tools/docs_check.py` if it exists. Full output to logs in runs/p13/ex/.

## Hand-back
Write the full report to `/tmp/libazahar-py-p13-ex-report.md`: commits, gate lines word for word, the plant RED or
SURVIVED, the example's output. Reply in about 15 lines: verdict, gate lines, open items, the report path.
