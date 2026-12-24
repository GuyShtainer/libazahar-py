# p22 lane X2 report
Verdict: S1, S5, S6, S8, S9 (a-d), N1-N9, N10/S7 lines and the trim are done. Commits on p22-x2:
62c8ebe7 docs: disassembly, call stack and GDB say what holds (laz-2200)
e3696451 fix: the GDB server's edges after the as-built review, its error paths tested (laz-2200)

## Tests (word for word)
- `pytest -q -rs -m "not slow" tests/python/test_p22_gdb.py tests/python/test_p22_api.py`: "28 passed in 1.71s"
- before the change, test_p22_gdb.py: "20 passed in 1.61s"
- S8, test_p22_api.py with the ELF path pointed away: "1 passed, 2 skipped in 0.48s"; "skips_check: 3 tests, 2 skipped, 0 problems (list fast)"
- docs_check: "PASS steps / PASS links / PASS first-paragraph / PASS images"
- status_check --strict-handoff: "status_check: OK: 147 status files, 712 ledger rows each claimed once, entry file and page current"

## Planted faults (all in _gdb.py, all undone)
| fault | planted | undone |
|---|---|---|
| (a) X09 removed | RED "assert [] == [b'X09']" "1 failed, 24 deselected" | "1 passed, 24 deselected" |
| (b) interpreter not noticed | RED "assert b'OK' == b'E01'" | "1 passed" |
| (c) serve(wait) never no_client | RED "assert [] == ['no_client']" | "1 passed" |
| (d) LAST_CUT 1,000,000 | RED "[...160, 320, ...] == [...160, 160, ...]" | "1 passed" |
| N3 dead always set | RED "assert [1048832] == []" "1 failed, 1 passed" | "2 passed" |
| extra: dead never set on HostTimeout | RED (a DEL after the ADD) | "1 passed" |
| extra: Ctrl-C never sets dead | RED "assert [] == [1048832]" | "2 passed" |

## Notes
- Added one row beyond S9's four: the N3 test (two cases: reply unread / nothing unread).
- "kill" left test_every_end; test_a_full_list_is_refused_at_the_packet now ends with vKill and asserts "killed".
- talk() now joins the client thread also when serve raises.
- USING 12k also says disasm() without a target needs an address when there is no current thread.

## Open
- S9's seventh surviving change (a range step that never looks at the socket) still has no test: the brief asked for four.
- Unproven without a real core and GDB: N3 after a real Ctrl-C between two parts, S5 timing, S6 (G2's live row backtrace() after run(60)).
- N5: not tested; a session past 100,000 frames without a stop now does a second run().
- /tmp/libazahar-py-p22-x2-report.md needs its storage-map row (docs/storage is not the lane's).
