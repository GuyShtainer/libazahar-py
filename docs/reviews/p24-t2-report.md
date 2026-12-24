# Lane T2 (laz-2400): clone_check cannot be green with nothing tested
Verdict: done. Branch p24-t2, one commit ab49cec9 (not pushed, not merged).

## What changed
- tools/clone_check.sh: --fixture copied on every system; another system's fixture is exit 2; --tests; --until quickstart
  (also with --no-build; --until host unchanged); nine --p16-apps files; capstone>=5 installed.
- tools/skips_check.py: --must-run, list mac, four new self-test cases.
- tests/data/allowed-skips: new mac.txt (one line: no arm-none-eabi-gdb in test_p22_live), w7.txt, fast.txt.
- tests/python/test_clone_check.py.

## Test lines
- test_clone_check.py: "37 passed in 10.34s"
- "skips_check self-test: 30 of 30 planted cases gave the wanted exit code"
- sh -n tools/clone_check.sh clean. shellcheck: the same 6 findings before and after (same codes and counts).
- docs_check rc 0; status_check --strict-handoff: "OK: 148 status files, 773 ledger rows each claimed once, ..."
  (both run just before the commit, with the change in the tree)

## Planted faults (each alone, then restored, green again: 37 passed)
- fixture copy back in the Windows block: RED, test_the_fixture_is_copied_on_this_system[build],[no-build] (2 failed, 35 passed)
- platform check removed: RED, test_a_fixture_of_another_system_is_refused (1 failed, 36 passed)
- --must-run parsed but ignored: RED, self-test "27 of 30" (file missing, only a skip, fixture passed once and skipped once: exit 0, wanted 1)
- testapp-tone.3dsx left out: RED, nine_files[build],[no-build], lacks_one_file[testapp-tone.3dsx] (3 failed, 34 passed)
(A first fault pass was void: my backup path hit an existing folder in the scratchpad, so faults stacked. Restored from the
clean copy and every fault rerun one at a time; the figures above are from that rerun.)

## Checked by hand (not tests)
A darwin fixture and one with no "platform" field both pass the check on the Mac (run reaches the clone step).

## Choices beyond the brief, to flip if unwanted
- fast.txt had a stale name (..._six_files_...; the test was already "eight"), so that Windows-runner skip was not
  allowed. Now ..._nine_files_....
- w7.txt "macOS-only branch" = the test_p19_tools.py "the Mac branch" skip; the phase 20-23 files have no other.
- Linux with --tests uses list mac (the brief names only Windows and Mac).
- --tests output in a dry run is a "note:" line, because the pytest step prints $PYTEST unexpanded.
- Commit trailer names Claude Sonnet 5.6 (the model that did the work), not the Opus 5.6 line in the task.

## Unproven
- A real clone run on either machine (plan step 9), including --tests with no re-run and the junit file on the Mac.
- The Windows route: the new need_pc_venv tests ran only on the Mac.
- mac.txt covers test_p21_live.py, which is on branch p21 and not in this tree (read there: no skip of its own found).

## For main
Add a docs/storage/in-use.tsv row for this /tmp report if main's rules want one.
