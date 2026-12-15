# libazahar-py phase 11 as-built review (lane R, laz-1100)

Reviewer: opus, read-only. Range: `git diff 2bdfb6a 7028228308` (main 7028228). Mac only; no emulator run started.
Checks run: git diff/log, greps, python3 -I one-liners (a fake-probe search, a _find cost probe), tools/storage_check.py
(OK, 10.89 of 30 GB), tools/docs_check.py (1 FAIL, below). No repo file edited, nothing committed.

## Verdict: SHIP WITH CHANGES

No blocker. The C/Python ABI 8 layout (15-int record, accel/gyro offsets, neutral z -1000), the raw-state decoder, the
reset path (the in_reset guard holds: retro_reset -> do_load_game always calls DisplayMessage on failure), the
protocol 4 live verbs and the recipe 15-field flush all read correct against D1-D10. Three majors: the default
search leaves out the stack (against D3, the docstring, the live help and USING.md), search builds every hit before
it applies `limit` (search(0) costs about 1 GB), and reset's host-side exit claims have no committed test (the only
check is an uncommitted gate script whose asserts are `or True`). All fixes fit lane F except where noted.

## Findings

### F1 MAJOR: python/libazahar/memory.py:35, the default search leaves out the stack
`_DEFAULT_WINDOWS = ("image", "heap", "shared", "linear", "tls")`. D3, the `search` docstring, `live search` help and
docs/USING.md:161 and :613 all say the default covers the stack. Proven: a fake probe with domains heap and stack and
0x1A2B3C4D planted at 0x0FFFC010 gives `search(...)` -> `[]`, `search(..., domain="stack")` -> `[0xfffc010]`. A user
looking for a local variable gets no hit and no warning.
Fix (lane F, small): add "stack" to `_DEFAULT_WINDOWS`; add a fake-probe unit test that a value planted only in
`stack` is found with no `domain=`.

### F2 MAJOR: python/libazahar/memory.py:351 (_scan) and :372 (_find), no early stop at `limit`
`_find` returns the full hit list of a chunk (numpy flatnonzero to a Python list, or a bytes.find loop to the end),
and `_scan` trims to `room` only afterwards. Measured: 32 MiB of zeros -> 8,388,608 hits, 2.14 s, about 483 MB peak
RSS; one 64 MiB chunk is about 1 GB, whatever `limit` is. `search(0)` on a real heap can exhaust memory on the PC or a
pool worker.
Fix (lane F, small): pass `room` into `_find`; numpy: slice the index array to `room + 1` before converting; bytes:
stop the loop at `room + 1`. Test: a fake domain of 32 MiB zeros, `limit=10` gives 10 results, `truncated` True, under
1 s and under +100 MB RSS (or simply count the Python list length via a patched helper).

### F3 MAJOR: reset's host-side exit claims have no committed test
The plan's reset claims (shot after reset refused with AZH_E_ORDER; reset equals a fresh boot; a failed reload gives
BootError then DEAD; a full probe adds under 20 host.log lines; 10 resets stay under the RSS limit) are checked only by
runs/p11/p11-host7/gate.py, which is not committed and has `rc_shot = ... or True` (line 36) and
`print("GATE shot after one frame works:", ... or True)` (line 48), so both always pass and the AZH_E_ORDER code is
never asserted. tests/python/test_reset_probe.py uses fakes only; tests/host/test_abi7.c checks exports and
probe_check only; the committed live2a test gets the holder's own have_frame refusal, never the host's code.
Fix (lane F, about one lane): commit tests/python/test_reset_live.py (slow, Mac lock): boot the test app, run 1
frame, reset(), assert `HostError.code == AZH_E_ORDER` on shot; run N frames and compare the guest log with a fresh
boot's; with AZH_TEST_RESET_MESSAGE set assert BootError then every call refused; host.log delta under 20 lines after
`domains()`; 10 resets RSS under +50 MB (skip the RSS part when load is high, as test_pool_live does). Delete gate.py.

### F4 MINOR: python/libazahar/emulator.py:751, load_raw_state does not drop the domain cache
`reset()` (line 768) and `load_state()` call `_drop_domains()`; `load_raw_state()` does not. A raw state saved under
another layout (another app with LAZ_STATE_ANY_APP, or a state from before a heap grow) leaves `memory.domains()` and
the default search on stale runs. USING.md lists only run, load_state and reset, so the doc matches the bug.
Fix: call `self._drop_domains()` after a good load; extend a fake test to assert the cache is cleared; add
load_raw_state to the USING.md sentence.

### F5 MINOR: host/api.c:461, test hook AZH_TEST_RESET_MESSAGE read in the shipping host
Any process that inherits this variable gets every reset failed (DEAD). The name is not in the LAZ_* family, it is not
in HOST-API, and no committed test uses it (only gate.py).
Fix: rename to LAZ_TEST_RESET_MESSAGE (matching the other LAZ_TEST_* hooks) or compile it under a test define;
document it as test-only in docs/HOST-API; use it from the F3 test.

### F6 MINOR: tests/python/test_p11_app_live.py:31 and tests/python/test_p11_motion_live.py:37, :111, run folders outside the storage map
Defaults are `runs/p11-app` and `runs/p11-motion`, not under the rowed `runs/p11`. test_p11_app_live never removes its
folder; test_p11_motion_live removes its subfolder but leaves the base folder and motion-band.txt. The next commit then
fails the pre-commit storage check ("unmapped runs/p11-app"). Today neither folder exists and storage_check is OK.
Fix: default both to `runs/p11/p11-app` and `runs/p11/p11-motion` (covered by the row), or pytest tmp_path with
motion-band.txt written under runs/p11; remove the folder in teardown on pass.

### F7 MINOR: L2a gate.py does not assert AZH_E_ORDER (known note)
Real, see F3: the assert is `or True` and the code is never compared. Fix folds into F3 (commit a real test, delete
the script).

### F8 MINOR: the 10-reset RSS gate has no test (known note)
Real. D2 ran it from its own script runs/p11/d2/up/rss.py (+13.4 MB, limit 50). The 100-raw-cycle RSS has a test
(test_raw_state_live, +10.6 MB) and its getloadavg use is already guarded (`hasattr`, line 74). Fix folds into F3.

### F9 MINOR: Windows leaked two fake holders (known note, /tmp/libazahar-py-p11-d2-report.md)
Real; the report does not name the test. Both shared fixtures (tests/python/test_live_session.py:42-48 `env`,
tests/python/test_live_cli.py:42-47 `cli`) kill only sessions whose state is alive or booting, and
`_sessions_settled()` (test_live_session.py:52) returns `[]` silently after 20 FileNotFoundError tries, so on Windows
a holder that is mid-stop, or a listing that keeps failing, is never killed; one orphan then held a file and blocked
pytest basetemp cleanup (WinError 32). The p11 suites using these fixtures (test_p11_live2a, test_p11_live2b,
test_p11_live_steps) are the likely source.
Fix: in both teardowns kill every listed pid that is still running whatever its state, plus `liveproc.descendants`;
when the listing fails, fall back to scanning `root/*/ready.json` pids; on the PC run the three p11 files with a
before/after process count to name the test.

### F10 MINOR: tests/live_ssh_check.py:126, gone() checks the instant stop returns (known note)
Real. The holder's `_stop` (python/libazahar/_live_holder.py:863) only sets `end_req` and replies; the holder and
worker exit after the reply, so `tasklist` right after `stop` can still list them and the check fails spuriously. Not a
product bug (a flaky harness).
Fix: poll `gone()` every 1 s for up to 15 s before raising.

### F11 MINOR: docs/USING.md:768, docs_check FAIL forbidden 'sysdata' (known note)
Real: `tools/docs_check.py` prints `FAIL forbidden: docs/USING.md: 'sysdata'` (rc 0, but the docs gate is red). The
word comes from the config file path in the keyboard-text paragraph.
Fix: reword to "the system settings file `config` in the NAND's 00010017 save folder" (no forbidden word), or add the
project's gate allow marker for this one path if docs_check has one; rerun docs_check.

### F12 MINOR: python/libazahar/_cli.py:88-90 vs host/input.c:309, short line after a 15-field line (known note)
Real. The C reader (`azh__script_line`, used by azhost_main.c:441) sets C-stick 0, accel (0,0,-1000) and gyro 0 for
every line, so a 7/9-field line after a 15-field line returns motion to neutral (and a 7-field line zeroes the
C-stick). Python's parse_script emits Motion only for 15 fields and documents "a shorter record leaves motion as it
was", so the same script file moves differently under `azhost` and `python -m libazahar run`. The C-stick half
predates phase 11. Recipes are not affected (Recipe.flush writes 15 fields from the first motion on).
Fix: make Python match C (the C rule is the older contract, p9-api C5): after any 9- or 15-field line has been seen,
a shorter line also emits `CStick(0, 0)` / `Motion()` neutral; update the docstring and USING.md; unit test with a
15-then-7 script.

### F13 MINOR: rawstate save drain is not proven single
Item 1104's Evidence records that the planted fault "save drains twice" SURVIVED (the test app's drain runs 0
frames). No test would catch a double drain that changes the counters. Fix (small): a fake-core unit or a host test
that counts serialize_size calls per save (expect 1), or assert `frame_total` unchanged across save on an app whose
drain runs frames. Optional for lane F.

### F14 MINOR: python/libazahar/memory.py:25 and :358, bytes pattern over 17 bytes on a domain over 64 MiB
`_CHUNK = AZH_MEM_MAX_LEN - 16`, and a read is `_CHUNK + overlap` with overlap = len(pattern) - 1, so a pattern of 18+
bytes on a domain larger than one chunk asks for a read over the host cap (HostError mid-search). Fix: `_CHUNK =
AZH_MEM_MAX_LEN - (max pattern - 1)` with a pattern length cap (for example 4096, ArgumentError beyond), or compute
the chunk per call as `AZH_MEM_MAX_LEN - overlap`; unit test with a 64-byte pattern on a fake 65 MiB domain.

### F15 MINOR (trivial): python/libazahar/_abi.py:1 docstring says "ABI 7" while AZH_ABI_VERSION is 8; the layout table exports AZH_IN_ACCEL_X/Z and GYRO_X/Z but not the Y offsets, so `check_layout` would not catch a Y slip. Fix: docstring, add the two Y rows on both sides.

## Known notes for lane F, one line each
1. runs/p11-app, runs/p11-motion defaults: real, minor (F6).
2. L2a gate.py does not assert AZH_E_ORDER: real, minor alone, part of major F3 (F7).
3. AZH_TEST_RESET_MESSAGE env var: real, minor (F5).
4. 10-reset RSS gate has no test: real, minor, part of F3 (F8).
5. Windows leaked two fake holders: real, minor, harness only (F9).
6. live_ssh_check gone() at the instant stop returns: real, minor, flaky harness (F10).
7. docs_check FAIL 'sysdata' in USING.md: real, minor, docs gate red (F11).
8. Short line after a 15-field line, Python keeps motion, C resets: real, minor (F12).

## Docs (USING.md phase 11 sections)
- 12a search: claims the stack is in the default (lines 161, 613); false today (F1). Fixing the code makes the doc true.
- 12a domains: "dropped on run, load_state and reset" matches the code but hides F4.
- 14a keyboard text: the forbidden word (F11); otherwise matches emulator.py (_prepare_files/_second_boot, the
  config.lazpy-orig restore, refused with state=).
- 14a cheats, 10b reset/raw, 4a/6b motion: read against the code; no overclaim found (the gyro band is stated as not a
  gate, matching the 1105 decision).

## Suggested lane F order (one sonnet, about 100 calls; F3 may need its own lane)
F1, F2, F4, F5, F6, F11, F12, F14, F15 (Python and docs, unit tests only), then F9/F10 (harness), then F3 (one slow
live test under the Mac lock, which also closes F7/F8; give it its own lane if F1-F15 use most of the budget).

Note for the main loop: this report is /tmp/libazahar-py-p11-R-report.md; rule 10 wants a storage row for it.
