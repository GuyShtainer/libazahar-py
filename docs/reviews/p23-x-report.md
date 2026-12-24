# p23-x: fixes of the phase 23 as-built review (S1-S8, N1-N9)

## Verdict
All done on branch p23-x (from p23). Gate green. All five planted faults RED, then green. No emulator, build, PC or push.

## Commits
- 9128ec22 S1 (limit before a byte is written), N1 (one dict of folded names per folder)
- c3bb46a6 S2, S3, S4, S5, N7, N8, plan step 3 sentence
- 71463e10 S6, the S7 rows in test_p23_wiring.py
- d92b1c9a S8, N2-N6 (USING 12m and error table), N9

## Tests (words of the runs)
- Gate, first run (phase 23 files, test_title, test_live*, test_api): "1 failed, 245 passed, 10 skipped, 24 deselected in 255.02s (0:04:15)".
  The one failure was my new .elf row (it read `.value`; the field is `.addr`), one line in test_p23_wiring.py.
- After that fix, the phase 23 files (without test_p23_live.py) and test_title.py: "33 passed, 1 skipped in 1.36s".
  test_live* and test_api.py were not run again: nothing they import changed.
- Skips: Windows-only live tests, and test_title's row that needs build/testapp.3dsx (this worktree has no build/).
- docs_check.py: all PASS lines. status_check.py --strict-handoff: "status_check: OK".

## Planted faults
- mods not handed on: RED test_p23_wiring.py:90 `assert Ncch(started(...)).code() == CODE[::-1]`; undone "1 passed, 6 deselected"
- second S2 check left out: RED test_p23_wiring.py:96 "Failed: DID NOT RAISE ArgumentError"; undone "1 passed, 6 deselected"
- S1 limit looked at after the write: RED test_p23_romfs.py:134 "assert not True" (out exists); undone "1 passed, 2 deselected"
- final removed on every error: RED test_c2_refusals_leave_nothing "FileNotFoundError ... libazahar-boot/app.cxi"; undone "1 passed, 2 deselected"
- plain check left out of live.start: RED test_p23_wiring.py:128 "assert 'session p23r...ebrew only.\n' == '/private/var...omebrew only.'"; undone "1 passed, 6 deselected"

## Choices and limits
- S2: the base id is looked at for load/mods only. The core's luma code.ips path uses the exact id (ncch_container.cpp:519-529).
- S2: a refusal by the second check comes after the copy was made, so that copy stays in libazahar-boot/ (and has replaced an older one).
- S3: the scratch folder is <workdir>/libazahar-romfs, removed before and after each copy. An input inside it is refused, as for the boot folder.
- S5: an app whose own name ends in .part has the same name as a part file; a failed start can still remove its older copy. Not changed.
- S6: live.start now also reports a damaged .cia (ArgumentError) before a holder starts; an unreadable app is a HostError "cannot read".
- emulator.py texts for S4: "patch: <path> is not a file", "mods: <path> is not a folder".

## Unproven
Windows (junction at the scratch name, the new rows), a real boot, real files near 4 GiB.

## Left for the main session
- N10 (release notes and STATUS), merging p23-x into p23.
- docs/storage rows for the worktree and this report file (docs/ belongs to the main session); I did not check whether they exist.
- No further doc text needed: USING is edited in the branch.
