# Phase 21 fix round (laz-2100): report

Branch p21 in .claude/worktrees/p21. No emulator, core build or PC used. Nothing pushed.

## Commits
- a6699cb3 merge main into p21 (rewind's guide section is 12n)
- 030ddf2a code and host tests
- b79f2e20 guide and storage row
- 8d08995c V1d and tools/rewind_cost.py

## Checks
- test_p21_rewind, test_p21_wiring, test_p21_journal, test_p22_gdb, test_api: 59 passed, 7 skipped.
- docs_check: all PASS. map_check: OK. release_check.notes_wording_findings on the notes: [].
- storage_check from the worktree fails: paths that live only in MAIN look gone there; it also names
  /tmp/libazahar-py-p24-t1-report.md and p25-p2-report.md as unmapped (not this lane's).
- test_p21_live.py and tools/rewind_cost.py were parsed only, not run.

## Planted faults (saved copy put back each time; 59 passed again)
- S1, settle after the cutters:        [a cutter raises]  assert [1, 100, 200, 300] == [1, 100, 200]
- S1, no settle when interrupted:      [an interrupt]     assert [1, 100, 200, 300] == [1, 100, 200]
- S2, no refusal in GdbServer:         AssertionError: a port was opened
- S4, no break at reset:               [reset-...-break]  assert [(1, None)] == [(1, 10)]
- S4, nfc_place not journalled:        assert [] == [(10, 'nfc_place', (b'tag',))] (and the open-frame row)
- S4, exact_inputs not repeated:       assert ([(10, 0), (5, 0)] == [(10, 1), (5, 0)] ...
- S4, drained frames, no break:        assert [(20, 33), (3...), (42, None)] == [(20, 33), (3...), (42, None)]

## Per finding
- S1: _settle() runs in the finally before _split.changed and _reapply_debug; failure starts as "it was interrupted".
- S2: GdbServer.__init__ and serve refuse an emulator with rewind=; attach refuses while a server is open
  (Emulator._gdb_servers, a WeakSet filled by GdbServer). Said in 12l and 12n.
- S3: six conflicts resolved. Release notes: main's text; rewind paragraph at the marker; Rewind among the new names.
- S4: the table (15 rows) and the exact/drained row.
- S5: "...ended early (...); now at frame N"; docstrings and guide say to look at closed and frame_total.
- S6: gyro moved to "What may differ"; "the point was not loaded"; Ctrl-C out of the breaks; emu.recorded_from.
- S7: guide and release notes say the cost is not measured and the defaults are a first choice; the cost tool drops
  points saved inside the 300 x run(1) loop from its points column.
- N1 workdir; N2 both warnings last; N3, N8 one guide line each; N4 docstring and guide; N5 _live() in
  recorded_inputs and recorded_from; N6 "back() reaches from N"; N7 refused beside the mic= check; N10 docstring;
  N9 ENTRY_BYTES 200 -> 300, POKE_BYTES 100 -> 170.
- Item 7: V1d's compare removed.

## Differences from the brief
- The N9 constants changed; test_p21_journal uses the names instead of 200 and 100.
- test_p22_gdb's FakeEmu got _rewind and _gdb_servers (23 of its rows failed without them).
- Existing expected texts in test_p21_rewind updated (refused point, "reaches from").
- One assert for recorded_from in the journal test; a second S1 fault for the interrupt row.
- Release notes "Tested" got a short paragraph (3 lines), not one line.

## Open
- Not fixed, outside the review's change: when a cutter raises in _split.changed(emu, "load") during back(),
  _reapply_debug() is still skipped, so the user's breakpoints are not put back in the guest (read, not run).
- The review's phase 26 note (the early return for "camera" while a part is pending) is unchanged.

## Live rows the main session must run (Mac and PC)
- test_p21_live.py: V1a and V1b pass as before; V1d: back(5) == 131 after reset and run(5), no memory compare;
  V2 passes; no "could not be saved" warning.
- test_p20_live.py (V3, rewind with every=10): passes as before.
- test_p22_live.py: passes as before (GdbServer now registers itself).
- tools/rewind_cost.py, once per quiet machine, before the release: the table for 12n.
