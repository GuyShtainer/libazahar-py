# phase 21, lane J (journal and ring): DONE

Branch p21-j, commit e491ae35 (rewind: the journal and the ring of saved points, pure (laz-2100)). Not pushed.
Files: python/libazahar/_journal.py (286 lines), tests/python/test_p21_journal.py (150 lines). Nothing else.

## Test lines
- `PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs -m "not slow" tests/python/test_p21_journal.py`
  -> `2 passed in 0.22s`
- `python3 -I tools/docs_check.py` -> all PASS, rc 0
- `python3 -I tools/status_check.py --strict-handoff` -> `status_check: OK: 148 status files, 739 ledger rows each claimed once, entry file and page current`
- No emulator booted, no whole suite.

## Planted faults (each in _journal.py, run alone on its row, then undone: `1 passed, 1 deselected`)
All RED (`1 failed, 1 deselected`):
- U1 leave out Touch.up: `AssertionError: assert {101: Held(bu...` (held states per frame)
- U1 event one frame late: `assert (113, 'nfc_place', (b'tag',)) == (112, 'nfc_place', (b'tag',))`
- U1 keep the open frame's record: `assert [101, 102, 10...107, 111, ...] == [101, 102, 103, 104, 107, 111]`
- U1 (extra) keep records that never ran: `assert [101, 102, 10...107, 112, ...] == [...]`
- U1 poke before its frame: `assert [(100, 'nfc_r...8, True), ...] == [(100, 'nfc_r...9, True), ...]`
- U2 evict the newest: `assert [PosixPath('point-50')] == [PosixPath('point-0')]`
- U2 find goes through a break: `AssertionError: assert ([] == []` (the line that also asserts find(36) is None)
- U2 recorded() starts at O: `assert [(1, <Buttons...0, gyro_z=0))] == []`

## For lane R: how the module reads the plan where it was silent
- pieces(): a poke "after target" (made once target had ended, after_frame == target) is left out, as cut_after drops it.
- A point reaches min(journal.end, broken_at): a break_at() past the journalled end reaches no further than the end.
- Ring.evict counts point.bytes + journal.bytes + each picture object of the points' tables once; not sd_bytes, so
  Point.bytes must be the walk of ALL the point's files. A picture held by both a journal poke and a point table counts twice
  (too high, never too low).
- Beyond the brief's names: Journal.frame / .inputs / .exact / .pokes ((after_frame, op, args)) are public;
  Journal.exact_at(frame); Journal.held_at raises ValueError before the first entry; MAX_RUN = 100_000.
- Journal.end is moved by add_part and cut_after only. add_poke takes "after frame" and the worker's args.
- cut_after() on the ring cuts the newest remaining journal unconditionally; call it only with a reachable target (back()).

## Open / unproven
- Nothing against a real host: whether the replayed pieces repeat a run is V1/V2.
- An event on the first frame of a part that continues an open frame would be journalled twice; the plan makes that a
  break in the Rewinder (R), the journal does not filter it.

## Text for docs
None from this lane (the module is private; USING text comes with W). The module map (tools/mkmap.py) needs the two new
files: main session. Storage row for this report file: main session.
