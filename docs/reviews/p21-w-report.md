# phase 21, lane W (the wiring): DONE

Branch p21-w (worktree .claude/worktrees/p21-w), not pushed, no emulator booted, no make:
- 1d2d30c7 rewind: Emulator(rewind=), back(), and what a load leaves behind (laz-2100)
- d15999fb docs: rewind, not yet run on the real core (laz-2100)

## Test lines
- `PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -B -m pytest -q -rs -p no:cacheprovider -m "not slow" tests/python/test_p21_*.py tests/python/test_p20_*.py tests/python/test_audio.py tests/python/test_api.py`
  -> `86 passed, 1 skipped, 13 deselected in 21.12s` (skip: `tests/python/test_p20_doctor.py:43: needs Windows: the Restart Manager`)
- V3 (test_p20_live.py) edited, collected only (`5 tests collected`), NOT run.
- `mkmap.py --check` exit 0; `map_check: OK: 160 files read, 27 top-level entries and 37 scripts covered, generated lists current`
- docs_check: the last 8 lines all PASS (numbers, forbidden, gated, quickstart, steps, links, first-paragraph, images)
- `status_check: OK: 148 status files, 739 ledger rows each claimed once, entry file and page current`

## Planted faults (each: `1 failed, 3 deselected`, undone: `1 passed, 3 deselected`)
- U6 no LogHook.changed: RED
- U6 no "state save k=" entry: RED
- U7 load_state: _stop = None before the request: RED
- U7 load_raw_state: the same: RED
- Gap row, the changed() call removed: RED (`assert {} == {0: (b'AAA', ...`)

## Changes worth knowing
- test_p20_split.py (not in my list): one match= text, forced by the new wireless text "copy N has a hook, freeze,
  recording or rewind=: remove it before joining".
- Gap: host/guestdev.c azh__events_at applies events in list order and stops at the first refused one; on a shared
  frame the camera events come first (_device_events), and camera arguments are checked before the batch, so
  _Loop.send counts camera events with frame <= refused. A core that refused a camera call inside a batch would be
  over-counted (not expected; unproven).
- emulator.py checks rewind= before any folder (same text as attach's check, two places).

## Open for the main session
- GdbServer.__init__ / serve refusal and its U5 row (when 21 and 22 meet); USING 12k's "Refused" list then gains gdb.
- STOP_IS_BREAK unchanged (step 0 not in).
- Nothing has run on a real core: V1, V2, V3, V4 are lane L's. USING 12k, STATUS and the release notes say so and
  carry no cost figures; lane L adds the table to 12k and drops those sentences as rows pass.
- Item laz-1904's closing paragraph, item files, docs/status, hours.tsv: not touched.
- docs/storage/in-use.tsv: not touched. It needs the row for /tmp/libazahar-py-p21-w-report.md if not already there
  (and runs/p21/w, unused by me). No row for <workdir>/rewind: it lives inside run folders.
- USING 12k text on cheats and writes to code after a load is inferred, as in the plan.
