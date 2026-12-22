# Lane ra: plan part A revised, wave 1 briefs written (2026-12-22)

Plan: docs/plans/phase-16-a.md (P below). Nothing was built, run or committed. Checks run: docs_check PASS, status_check OK, anchors read in source.

## Findings (docs/reviews/p16-review.md)
| # | Result | Where |
|---|---|---|
| 1 | done (A side): protocol 8 carries `camera` and `nfc` only, no drop_wireless anywhere | P section 0 table, 2.3 |
| 2 | done: `--extra-names` in the C1 and C2 gates; export lists are the main loop's, 12 -> 21 once | P section 0 rules, 7 "Gate per lane" |
| 8 | done: a state does hold the work folder's path; the tag's own file name and folder never | P 2.2 D3, T18 |
| 11 | done: 67 ms is the time to completion; the rate an app sees depends on its own loop | P 2.1 |
| 12 | done: `/usr/local/bin/python3 -m pytest` everywhere | P 7 "Gate per lane", all four briefs |
| 13 | done: 4.5 and T8 follow the merged app (`write=1`, `again=1`) | P 4.5, T8 |
| 14 | done: T5 uses the non-uniform picture, contexts of different size | P T5 |
| 15 | done: `valid()` guards on get and wait | P 4.1 |
| 16 | done: fixed text in the log lines; bytes copied out before the unload | P 4.2 |
| 17 | done: tag bytes never compared Mac to PC; the write date must be the guest's fixed clock (2000-01-01, core/options-lazpy.txt:4-5) | P T9 |
| 18 | done: C1 tests with the ABI 10 host and ctypes | P 4.1 last line, brief C1 step 4 |
| cuts | done: no `.cia` fallback, 0024 unused, K into G, Q with LV into QL, no live `nfc wait` | P 0, 2.3, 7 |
| 3-7, 9, 10, 19-25 | part B's (lane rb) | - |
Refused: none.

## Changed beyond the review
- Frozen Python names (P 2.2) and frozen core -> host codes and texts (P 4.3), so N, G, H, P, QL and C2 cannot drift apart.
- Sizes: `frame_open` sits in padding, `size_result` stays 368 (compiled earlier), `n_fields` 201.
- Lane H changes `python/libazahar/_abi.py` in the same commit as the header; otherwise every Python test on main is red until P.
- `host/guestdev.c` split: pure checks in `host/guestev.c`, so they run in `test-host`.
- T4 has a second half: B set while the app waits for a capture must arrive. With `launch::async` back this goes red without needing a lucky race.
- C1 ends with one run of the build script on the final patch, because `gate_f2 keyblob` compares patch hashes.
- Windows-only test `test_one_gb_free_is_exit_13_and_spawns_nothing` (test_live_spawn_win.py:237) also changes with 0.9 GB; it does not show on the Mac.
- Risk row: first Windows build of the new host files. Hours table 7.0 h left (range 6-10).

## Briefs
docs/briefs/p16-c1.md, p16-n.md, p16-g.md, p16-h.md. `<BASE>` is left for the main loop to fill. No C2 brief yet (wave 2, not asked).

## Open
- F3 (tag timer after a restore) and F5 (tag placed before the first frame) are for C2; neither can stop the phase.
- `docs/map/runners.md:123` still says 0.6 GB RAM per copy; lane G hands over the line.
- H and part B's L1 both edit `Makefile` and `host/state.c`, in different places. `host/guestev.c` must also go into L1's Linux list when they merge.
- `make win64` for lane H can only run on the PC, after the merge.
- Storage rows to add: this report, /tmp/libazahar-py-p16-ra-report.md.
