# phase 21, lane R (the engine): DONE, one line still to settle

Branch p21-r, commit f674081e (rewind: the engine that saves points and goes back (laz-2100)). Not pushed.
Files: python/libazahar/_rewind.py (457 lines), tests/python/test_p21_rewind.py (264 lines). Nothing else.

## The open line
Step 0's answer had not come. `STOP_IS_BREAK = False` near the top of _rewind.py (used once, in Rewinder.part_done).
True makes a part with frame_open a break. The True path is run by no test; plan section 5 then also moves V1a's stop.

## Test lines
- `PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -B -m pytest -q -rs -p no:cacheprovider -m "not slow" tests/python/test_p21_rewind.py`
  -> `4 passed in 0.48s`
- with test_p21_journal.py as well -> `6 passed in 0.35s`
- `python3 -I tools/docs_check.py` -> all PASS
- `python3 -I tools/status_check.py --strict-handoff` -> `status_check: OK: 148 status files, 739 ledger rows each claimed once, entry file and page current`
- No emulator booted, no whole suite.

## Planted faults (each alone on its row, all RED `1 failed, 3 deselected`, then undone: `4 passed`)
Run before a last wording-only change (two error strings split over lines, one docstring).
- U2b save while stopped, before_part: `assert ([1, 20, 40, 61, 77, 80] == [1, 20, 40, 61, 78, 80]`
- U2b save while stopped, at_cut: `assert ([1, 20, 40, 60] == [1, 20, 40]`
- U2b a guest crash is no break: `assert (82, None) == (82, 86)`
- U3 the save's HostError goes out: `libazahar.errors.HostError: AZH_E_IO: disk full`
- U3 no gap: `assert ([1, 20, 20] == [1, 20, 22]`
- U4 load through emu.load_state: `AssertionError: assert [('load_state..., b'w')), ...] == [('load_state...un', 15), ...]`
- U4 pictures not sent: `AssertionError: assert [('load_state...k', (1, 256))] == [('load_state...un', 15), ...]`
- U4 empty picture table: `AssertionError: assert [('load_state...un', 15), ...] == [('load_state...un', 15), ...]`
- U4 no _reapply_debug after a failed replay: `AssertionError: assert ('run', (b'',...x00\x00\x00')) == ('break', (1, 256))`
- U4 no new scan: `assert ([(1, 25), (25, None)] == [(1, None)]`
- U4 files deleted after a dead load: `assert (False) / where False = is_file()`
- U4 space check skipped: `Failed: DID NOT RAISE StateError`

## For lane W
- emulator.py needs the class default `_rewind = None`; rewind_range / back / recorded_inputs read `emu._rewind`.
- `from . import _rewind` at the top of emulator.py is safe: _rewind imports neither emulator nor _hooks at the top
  (MAX_EVERY and _scan are imported inside functions). Keep it so.
- `_rewind.attach(emu, rewind)` as the last step of the boot's try; it takes `emu._camera_boot`, `emu.workdir`, `emu.sd`.
  The Rewind type check is also in attach; the brief wants `rewind=` checked before any folder is made, so W checks it
  in __init__ too.
- back / recorded_inputs without a rewinder: StateError "boot with rewind=Rewind() to go back" (made here).
- back() does _live, _refuse_in_group and refuse_in_callback itself: the methods of W are one line each.

## Where the plan was silent, and what I did
- A replay that fails but leaves the host alive: points ahead of the frame the guest now stands on are deleted, the
  journal of the one left is cut there and broken there. Keeping them would put the ring out of order.
- A save with k != 0 (frames ran inside it): a break of the older journal before the new point is added.
- Point files are numbered after any left-over that could not be deleted.
- Ctrl-C or a timeout inside back(): the point files are kept (keep_files is taken back only when the client is open and
  no reply is pending).
- U2b has two extra lines: a load by the script deletes all points and files.

## Open and unproven
- A gap in the plan: a run that raises at a refused camera or tag event never reaches part_done, so camera events that
  acted before the refused frame are not in the picture table. A later point would note the old picture, and back() to
  it would send that one. The break still happens. A fix needs the events from _split.py (not my file).
- Nothing against a real host (V1 to V3 are lane L's).
- Fake-only and not exercised at all: a poke the host refuses, a GuestError inside the replay, a guest exit inside the
  replay, HostTimeout / HostCrashed from the load, the delete retry.

## Text for docs
None beyond plan section 1: the error texts are as written there.
