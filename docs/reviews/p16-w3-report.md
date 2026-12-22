# p16 lane W3 report (laz-1620, host side of local wireless)
Branch p16-w3 from 438656b. Commits (oldest first): 72f9853 (host code, tests, build lists), 393fc8b (HOST-API.md), then an azhost.h comment reword (check-obinary read "frame open (" in a comment as an open() call), then an assert in azh_net_take (clang analysis).
Lists changed: Mac TEST_SRC, WIN_TEST_SRC (host/netframe.c); new test-netbind target in test-host, clean and .PHONY unchanged otherwise. No Linux branch exists in this base, so none touched. LIB_SRC/WIN_LIB_SRC are wildcards (net.c, netframe.c picked up).
New: host/net.c, host/netframe.c, tests/host/test_net.c, tests/hostfake/{fakecore_net.c,test_netbind.c}. Edited: azhost.h, azh_pure.h, azh_internal.h, libazhost.exports (35->39), core.c, api.c, run.c, state.c, test_abi11.c, test_main.[ch], test_savedrain.c (2 stubs), HOST-API.md.
ABI 11 unchanged; no struct change.

## Gate (gate.log; first run's pytest in gate-run1-pytest.log, both in runs/p16/w3)
Baseline N = 308378. After: `test-host: 308404 checks, 0 failed`; `test-savedrain: 0 failed`; `test-guestbind: 0 failed`; `test-netbind: 0 failed`; `check-obinary: ok 11 open() sites`; `make exit 0`.
pytest: `1196 passed, 25 skipped, 198 deselected, 27 warnings in 919.22s (0:15:19)`, `pytest exit 0`. This ran on the tree BEFORE two non-functional edits (a header comment, one assert); the make chain was rerun after them, pytest was not.
docs_check: no FAIL (rerun after edits too: 0 FAIL lines).
tools/check_darwin_make.sh does not exist in this base: not run.
The first gate attempt stopped at `make check` (comment issue above); the second at the clang analysis (null-memcpy path in azh_net_take); both fixed, third passed.

## Plants (each removed after; binaries deleted between)
1. packet length one byte short (`*total = HDR + size - 1`): RED (14 failures in test-host and test-netbind).
2. bind accepts 3 of 4 (`have < 3`): RED (test-netbind: "3 of 4 exports bind to -1").
3. save check removed from azh__state_mem_save: RED (test-netbind, 2 checks).

## Exact error texts (for W5a)
- not booted: `<call>: needs a successful azh_boot` (AZH_E_ORDER; call = azh_net_enable/put/take/state)
- no exports: `local wireless needs core lazpy.5` (AZH_E_NEEDS_LAZPY_CORE)
- frame open (enable with mac, put): `a frame is open: run on first` (AZH_E_ORDER)
- put while off: `wireless is off` (AZH_E_ORDER)
- enable, core -2: `the app already has local wireless open: join before the app opens it` (ORDER); core other: `azh_net_enable: the core is not running (code N)` (ORDER); no memory: `azh_net_enable: no memory for the wireless buffers` (NOMEM)
- put bad buffer: `azh_net_put: packet N: <why>` (ARG); why = `cut short: the 20-byte header is not all there` | `size is over 4096` | `type is over 5` | `the zero field is not 0` | `cut short: the data is not all there`; bad length: `azh_net_put: a buffer of N bytes`... (from check: "a buffer of %d bytes")
- put core refusal: `azh_net_put: the core refused packet N (code C)` (AZH_E_CORE)
- take args: `azh_net_take: len is required, cap is not negative and buf is required for cap above 0` (ARG); too small: `azh_net_take: N bytes are waiting and cap is C; nothing was taken` (ARG, *len = N)
- state: `azh_net_state: out is required` (ARG); core fail: `azh_net_state: the core is not running (code N)` (ORDER)
- run: `wireless: sent more than 512 packets or 1 MiB in frame N` (IO); `wireless: more than 8 MiB in one batch by frame N` (IO); `wireless: the core's outbox could not be read in frame N (code C)` and `wireless: the core gave a bad packet in frame N` (CORE)
- saves: `wireless: switched on for this copy, and a state cannot hold the link: switch it off first` (ORDER)
- half-exported core at open: `our core has only some of lazpy_net_enable, lazpy_net_take, lazpy_net_put, lazpy_net_state: half-exported core <path>` (CORE)

## Choices where the brief was open (check them)
- azh_net_put with wireless off and a frame open: frame-open text wins (gate first); "wireless is off" comes before argument checks.
- azh_net_enable(mac) when already on: passed to the core; whatever it answers (-2 gives the "app already has" text). No host-level "already on" text.
- batch_begin placed after input validation in run_checked (not beside events_begin) so a rejected call does not lose the previous batch's packets; a failed azh_run_batch_inputs empties the buffer again.
- azh_reset: if on, calls azh_net_enable(NULL) (core told off) then azh__net_drop; azh_close only drops.
- take with wireless off or nothing waiting: *len 0, AZH_OK. take with cap < needed leaves everything.
- Core -3 from the per-frame take (cannot happen: scratch is 1 MiB + 1 packet) is AZH_E_CORE.
- azh_net_state works whether or not enabled; core nonzero -> AZH_E_ORDER.

## Unproven
No real core ran these calls (fake cores only). make win64 and Linux not run; net.c uses plat/win_compat.h like guestdev.c. azh_run's real frame loop wiring (run.c after_frame hook, api.c begin/clear) is covered only by compile + existing pytest, not by a test with packets. Memory/heap failure path of enable not tested.

## Lines for the main loop
docs/map rows: host/net.c (the four local-wireless calls, batch buffer), host/netframe.c (pure packet check/append), tests/host/test_net.c, tests/hostfake/fakecore_net.c, tests/hostfake/test_netbind.c.
docs/storage/in-use.tsv: `runs/p16/w3<TAB>lane W3 (laz-1620)<TAB>2026-12-22<TAB>when W3 merges` (gate logs only, ~100 KB).
