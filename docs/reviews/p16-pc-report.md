# laz-1600 lane pc: phase 16 live rows on the Windows PC (2026-12-22)

**Verdict: PASS.** Every row that was run is green, the N9 red fails as it should, no product fault found.
One test fault found on Windows and fixed: commit a3f3793 (branch p16-pc).

Base d0409aa. Cores: lazpy.5 dev (sha256 f5156693bae3e7c1), lazpy.4 (e0b8d4f5f01cfa89). PC Python 3.10.
Apps (sha256 prefix): testapp f076f4a2c53f46c4, camnfc cd3f48b64f409e8c, uds 9f6f94cbdfc2933a, sdopen a677ab6ef76ea6b0.

## Rows

| Row | Summary line, word for word | Skips and notes |
|---|---|---|
| gate | `ROW gate rc 0: gate_p16_c: 13 passed, 0 failed` | after `make old state rc 0`; OLD: PASS |
| camera | `ROW camera rc 0: 11 passed in 42.35s` | |
| tags | `ROW tags rc 0: 8 passed, 1 skipped in 11.57s` | `SKIPPED [1] tests\python\test_p16_nfc_live.py:164: unpacking a state needs Python 3.14's compression.zstd` (PC is 3.10). e2e check 37 (state_no_path) covers the property and passed |
| live | `ROW live rc 0: 3 passed in 20.06s` | route a |
| states (-k "s1 or s3") | `ROW states rc 0: 2 passed, 2 deselected in 7.42s` | S2 and S4 not run: Mac only by design |
| oldstates | `ROW oldstates rc 0: 5 passed in 8.55s` | Mac states (v1.0.0, v1.4.0, v1.5.0) refused by design; Windows v1.4.0 and v1.5.0 states load and run. v1.0.0 shipped macOS only |
| wireless | `ROW wireless rc 0: 5 passed, 11 deselected in 35.38s` | N3, N7, N8, N10, N12, N14 to N17 not in this -k selection: not run |
| N9 red | `ROW n9red rc 1: 1 failed, 15 deselected in 6.32s` | UDP socket planted in _worker.py `_op_net_run` on the PC copy; `assert ['UDP 127.0.0....0.0.1:64943'] == ['', '']`; plant removed, file as before (sha256 checked) |
| drive | `ROW drive rc 0` | in a folder with a space: `run --camera` + `--camera-at`, `run --nfc-at` + `--nfc-out`, live camera recipe replay equal, live NFC place/remove recipe replay equal |
| e2e | `E2E: 39/40 PASS, 1 SKIP, 0 FAIL` and `E2E golden: equal to tests\data\p16-golden.json (6 entries)` | SKIP 18 bp_it: "covered by S1 asm (docs/reviews/p13-s1-report.md)". About 1.7 min. Check 39: host heard 133, join 133, missing 0, bad 0 |
| Mac (step 5) | `make rc 0`; `16 passed, 19 warnings in 106.97s` | LoadWarnings only (load about 40 from other sessions). docs_check rc 0 |

PC logs: <MAIN>/runs/p16/pc/out/

## Load
Lock taken 21:43:33 after the main loop's fast suite. Start: free RAM 8543 MB, commit 10105 MB.
End of last run 21:51:05: 8820 MB, 10321 MB. After cleanup: 8825 MB, 10366 MB.
No emulator processes left, no guard.log, pc.lock free.

## Findings
1. Test fault, fixed (a3f3793, tests/python/test_p16_wireless_live.py): N9 on Windows failed for a process with no socket
   (`AssertionError: Get-NetTCPConnection: 1 `, empty stderr). Input: the N9 socket query on a Python process holding
   no socket. PowerShell 5.1 `-Command` exits 1 after a caught error. Cure: `; exit 0`. Checked after: no socket gives '',
   a child's TCP and UDP sockets are seen, and a bad argument, unknown command and unreachable CIM session still fail.
2. `powershell` is not on the PATH of the clean environment from cenv.sh. The probe, wireless and n9red rows ran with
   CENV_FIRST set to the PowerShell folder. A gate script running N9 needs the same.
3. `live do` has no `--camera-at` flag (the brief's wording): live uses the `camera NAME FILE` verb; the recipe's
   `# camera-at:` line gives the replay's flag. Pasting command_text into a shell was not tried.
4. The Windows Makefile lacks test-savedrain, test-guestbind, test-netbind and test-netrun (not edited).
   - savedrain needs no fake core. guestbind, netbind and netrun need it as a shared library.
   - A Windows target needs: DLLs instead of .dylib (names hard-coded in the tests); win_compat.h in place of dlfcn.h;
     a replacement for mkdtemp and /tmp paths; netrun linked with WIN_LIB_SRC, symbols exported, and dlopen(NULL)
     support added to win_compat.
   - Until then the live rows are the only cover on Windows.

## Cleanup
Removed my PC run folders and job scripts; kept repo/, job/out (logs), cores and the main loop's folders.
repo/tests/python/test_p16_wireless_live.py is restored to main's version (sha256 458776049544). The main loop's next
unpack needs a3f3793 merged to carry the N9 cure.

## For the main loop
- Commit: a3f3793 on branch p16-pc.
- docs/storage/in-use.tsv row (docs/ is not this lane's): /tmp/libazahar-py-p16-pc-report.md (laz-1600 lane pc report).
  runs/p16 already has a row that covers runs/p16/pc.
