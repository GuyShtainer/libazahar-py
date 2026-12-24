# laz-2500: the live results into the user guide

You are a sonnet lane. Work only in the worktree `.claude/worktrees/p25` (branch `p25`); commit there with exact
paths, no push, no other branch, no agents. Commit trailer: `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`.

The guide of the new controls was written before anything ran on the new core. Every sentence that needed a real run
carries a mark `<!-- p25 live: L1 -->` to `L6` (23 lines: `grep -rn 'p25 live' docs README.md STATUS.md`). The live
rows now pass on the Mac (17 passed) and so does the state test (1 passed).

For each mark:
1. Read the sentences it covers and the row that should prove them: `tests/python/test_p25_live.py` (L1 to L5),
   `tests/python/test_state_cores_live.py` (L6). Judge by what the row asserts, not by its name.
2. Proven: remove the mark. Differs from what the row shows: correct the sentence, then remove the mark.
3. No row asserts it: keep the sentence only if the code plainly does it (name file and line in the report), and
   say in the guide that it is not tested on the real core. Never upgrade a claim. List each one in the report.

Also:
- Where the guide says what was tested, the honest words are: on a Mac, with this project's own test apps; Windows
  and Linux not yet; no real 3DS.
- If the guide lacks it, one line: `voices`, `gpu` and `cheats` objects kept from before a Wireless link refuse
  inside the link (read `python/libazahar/` for the exact error).
- `python3 -I tools/mkmap.py` at the end (one stale line in `docs/map/gen/targets.md`).

Checks, once, at the end: `python3 -I tools/docs_check.py`, `python3 -I tools/map_check.py`, and
`grep -rn 'p25 live' docs README.md STATUS.md` prints nothing. No emulator run and no build.

Never write a path from this Mac, a private project's name or a game's name into a tracked file.
Report to `/tmp/libazahar-py-p25-marks-report.md` (at most 40 lines): a table mark, verdict, change; the claims no row
proves; the check lines; the commit. Reply in at most 10 lines.
