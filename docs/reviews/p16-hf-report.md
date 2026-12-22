# Lane HF report (laz-1600): host review fixes. Branch p16-hf, base 41922e3

Verdict: all seven steps done, every plant red, gate green on its second run. Tip 762e3a4, not merged or pushed.
## Steps and commits
| Step | Finding | Commit | What changed |
|---|---|---|---|
| 1 | layout size | f41ad17 | `azh_abi_layout` writes the head only (n_fields 0, fields[] untouched); new export `azh_abi_layout_sized(void *out, uint32_t size)` (40 exports) |
| 2 | refused batch | 14bf363 | the batch buffer is emptied first in azh_run, before any check |
| 3 | load + link | 7973bb0 | slot and raw loads that worked switch wireless off, in the core too |
| 4 | refused calls | fab15f1 | a refused azh_reset or load changes nothing |
| 5 | byte count | 1cb3956 | a core count above the buffer is AZH_E_CORE, nothing parsed |
| 6 | text | 3ca6e24, 762e3a4 | HOST-API.md and azhost.h; `azh_run_batch` removed (it had no caller) |
| 7 | tests | d6578ee | build/test-netrun in test-host and clean (macOS part only); fake core levers; netbind checks |
## New texts (lanes P and W5a bind to these)
- `azh_abi_layout_sized: [out is NULL, ]<size> bytes given, this host's azh_layout is 10292 bytes` (AZH_E_ARG).
- Python, sizes differ: `HostError` "ABI mismatch: <the text above>; rebuild with make".
- Python, library without the name: `host <path> lacks azh_abi_layout_sized: an older libazhost (this Python needs ABI 11); rebuild with make`.
- `wireless: the core reported <B> bytes in frame <N>, the buffer holds <C>` (AZH_E_CORE; C = 1 MiB + 20 + 4096).
- Log line only: `state load: local wireless switched off`.
- Unchanged, now tested: core -1 on enable is AZH_E_ORDER `azh_net_enable: the core is not running (code -1)`.
## Behaviour later lanes bind to
- Every azh_run, refused ones too, empties the packet buffer: take the packets before the next azh_run.
- After a load that worked (slot or raw) wireless is off. To go on, call `azh_net_enable(mac)` again; it is AZH_E_ORDER if the loaded
  state's app already has wireless open.
- A refused reset or load (order, bad path, cut or foreign state) keeps the event list, the packets and the switch. A load that
  fails in its drain drops the list and the packets, and leaves wireless on.
- An event refused at frame N: that frame's inputs and earlier events stay applied; the packets of the whole batch are lost.
- `azh_net_put` refused at packet K: packets 0 to K-1 are in already, so do not repeat the call.
- A wireless error hides the stop reason of its own frame (`stop_reason` 0).
- `azh_net_enable(mac)` again while on empties the packet buffer.
- ABI 11, size_result 368, n_fields 201: unchanged. No struct changed.
## Plants (each removed again, binaries deleted)
- (a) packet hook out of run_frames: test-netrun 14 failed, first `FAIL three frames, two packets each`.
- (b) batch_begin back after the input check: `FAIL a refused azh_run leaves no packets of the batch before`.
- (c) no switch-off in the raw load: test-netbind `FAIL a load switches wireless off, in the core too`; test-netrun `FAIL a raw load
  drops the packets and the list, wireless off`.
- (d) old layout call clears fields[]: `FAILED tests/python/test_abi.py::test_the_old_call_writes_only_the_head`, 1 failed, 17 passed.
- Extra: no switch-off in the slot load: `FAIL a slot load drops the packets and the list, wireless off`. Count check off:
  `FAIL a count one above the buffer is AZH_E_CORE`.
## Gate (on 762e3a4; log: runs/p16/hf/gate.log in the main checkout)
- make part exit 0: test-host 309651 checks, 0 failed; savedrain, guestbind, netbind, netrun 0 failed.
- `check_darwin_make: same as v1.5.0`; docs_check exit 0.
- pytest "not slow": 1212 passed, 23 skipped, 198 deselected, 27 warnings in 916 s, exit 0. Skip reasons not looked at.
- First run failed and was stopped: `check-obinary: FAIL, open() without O_BINARY` on my azh_camera comment (the words `open ("`).
  Comment reworded in 762e3a4, then everything run again (log: gate-1-stopped.log).
## Deviations
- The gate ran twice, see above.
- The plants ran on d6578ee; 762e3a4 after it changes one comment only.
- test_netrun.c is a rewrite of the reviewer's file in the repo's style, not a copy. Its "a file load drops the list" check is
  inverted (a refused load now keeps it), and it also does a real slot save and load.
- The fake core's enable(NULL) now clears its outbox and overflow mark, as the core contract says.
## Not proven
- Linux and Windows builds were not run here; the C changes use nothing platform-specific.
- No run against a real core or the emulator (the brief rules it out). That the real core clears its outbox on
  `lazpy_net_enable(NULL)` is taken from the contract.
## For the main loop
- docs/storage row for runs/p16/hf and for this report; docs/map regeneration for the new test file (both off limits to this lane).
