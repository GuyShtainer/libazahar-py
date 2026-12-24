# laz-2300: the fixes of phase 23's as-built review (lane X)
Standing rules: the "All lanes" section of `docs/briefs/p23-lanes.md`, all of it. **The findings, with the exact change for each, are in
`docs/reviews/p23-asbuilt-review.md`; its text wins over this page.** S1 to S8 and N1 to N9 are accepted. N10 is the main session's.
Worktree and branch: `.claude/worktrees/p23-x`, `p23-x`, from `p23`. Commit trailer `Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>`.
No emulator, no build, nothing on the PC. If a change turns out wrong or impossible, stop and report.
**Files:** `python/libazahar/_romfs.py`, `_appfile.py`, `_ncch.py`, `_patch.py`, `title.py`, `emulator.py` (only the lines S2, S4 and S5 name), `live.py` (only S6), `docs/USING.md` (section 12m and the error table), `docs/plans/phase-23.md` (only the sentence S5 changes), the phase 23 test files except `test_p23_live.py`.
**Do not touch** `test_p23_live.py`, `conftest.py` and the workflows: lane L is working in them.
- S2: one function gives the ids to look at (the exact id, and the base id for an update-type id); it runs on the named file before the copy is made and on the copy after it, both before anything boots.
- S3: the fixed scratch name follows the rule of the three names that exist (a link is removed, never followed).
- S5: `final` goes only once this call has replaced it.
- N3: say the memory use in 12m; the limit stays.
- N5: one sentence in 12m; no host change.
**Tests, few and small:** the rows S7 lists and no others: (1) the fake-host test of `Emulator(app, patch=..., mods=...)`, (2) `.elf` with `patch=`, (3) the three single rows; one row each for S4 (the SD card is still whole) and S5 (the good copy is still there); one for S6 (no traceback in the error). S3 and N1, N7, N8 share existing rows where one fits.
**Planted faults:** `mods` not handed on; the second check of S2 left out; the limit of S1 looked at after the write; `final` removed on every error; the plain check left out of `live.start`. Each seen red, undone, green.
**Gate:** the phase 23 test files, `test_title.py`, `test_live*.py` and `test_api.py`; `python3 -I tools/docs_check.py`.
Report: `/tmp/libazahar-py-p23-x-report.md`, format as in `docs/briefs/p23-lanes.md`. Hand back in about 15 lines.
