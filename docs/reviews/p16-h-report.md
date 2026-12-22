# libazahar-py lane H (p16-h): host ABI 11. Verdict: PASS (fake cores only)

Branch p16-h, tip 81e6f55 (one commit on b95c58c): "laz-1600 H: host ABI 11 ...". 28 files, +1166/-27.

## Gate (run once from the worktree; logs in <worktree>/runs/p16/h/gate1.log, gate2.log, gate3.log)
- `make check && make && make test-version && make test-host`: exit 0. `test-version ok`; `test-host: 308378 checks, 0 failed`; `test-savedrain: 0 failed`; `test-guestbind: 0 failed`.
- pytest (test_abi, test_memory, test_raw_state, test_reset_probe): `60 passed`.
- `python3 -I tools/docs_check.py`: exit 0, all PASS. (First try FAILed "forbidden: docs/HOST-API.md: 'decrypt'", so the ABI 11 section quotes the -2 text cut at "...has no keys"; the full text stays in azhost.h and guestev.c.)

## Plants
1. Skip the order check in the list check (`frame < prev` branch off): RED (`FAIL frames falling refused`, `... 2 failed`), then reverted.
2. Bind returns 1 with 3 of 5 (`have != 5` -> `have < 3`): RED (`FAIL 3 of 5 exports bind to -1`). The first attempt looked SURVIVED, but it was a stale build: macOS make 3.81 compares whole seconds, so build/test-guestbind was not rebuilt. Re-run with a forced rebuild: RED. Reverted; after `rm build/test-guestbind build/test-host` the suite is green again.
   Lesson: after a plant or `git checkout`, delete the binary before re-running make here.

## Measured sizes
frame_open at offset 364; size_result 368; size_batch 3620 (all asserted in test_abi11.c); sizeof(azh_event) 32 (data at 24); exports 35 (counted in test_abi11.c); n_fields 201 and map_size 4890624 (test_memory.py, passes); AZH_MAX_FIELDS 256.

## What was built
- azhost.h: ABI 11 + history line, MAX_FIELDS 256, `frame_open`, `azh_event`, AZH_EV_* kinds, AZH_CAMERA_COUNT/MAX_SIDE, AZH_NFC_TAG_BYTES 540, AZH_EVENTS_MAX 10000, AZH_EVENTS_MAX_BYTES 64 MiB, six prototypes with doc comments. api.c: 9 field rows. libazhost.exports 35.
- host/guestev.c (pure; also in azh_pure.h): `azh__camera_args`, `azh__events_check`, `azh__events_bytes_ok`, `azh__guest_code` (frozen codes and texts).
- host/guestdev.c: `azh__guest_bind` (0/1/-1, called in core.c after dbg bind, half-export is AZH_E_CORE naming the five), six calls, list (static copy of 10000 events), `azh__events_begin/at/drop`. The list only applies after `begin` passed (an `active` flag), so a list left by azh_events can never run unchecked via azh_run_batch.
- api.c: `azh_run` = wrapper that always drops the list; old body is `run_checked`, with `azh__events_begin` right after `check_batch`. Drops also in azh_close, azh_reset, state.c azh__state_load and azh__state_mem_load (at entry). run.c: `azh__events_at(i)` after apply_inputs, an error breaks before the frame (frames_run = i-1); `out->frame_open = azh__dbg_midframe()` beside fill_result. dbg.c azh_step sets frame_open = midframe. pins.h: -lazpy.5. Makefile: guestev.c in TEST_SRC and WIN_TEST_SRC, test-guestbind target with three fake-core dylibs (macOS half only), clean line.
- _abi.py in the same commit: ABI 11, MAX_FIELDS 256, Result.frame_open, Event, _STRUCTS["event"].
- Tests: tests/host/test_abi11.c, tests/hostfake/test_guestbind.c + fakecore_guest.c, pinned numbers (test_abi10 `>= 10`, test_version lazpy.5 ok / lazpy.6 refused, test_raw_state, test_memory, test_abi (10 joins the refused), test_reset_probe, p11_e2e regex `lazpy.N` with N >= 4). test_savedrain.c got a stub for `azh__events_drop` (state.c now calls it).
- docs/HOST-API.md: ABI 11 in lines 6/18, six call rows, section "ABI 11".

## Findings for the main loop and lane P
- **64 MiB exactly cannot be reached by events**: camera len is w*h*3 and tag len 540, both multiples of 3, and 64 MiB mod 3 = 1. Boundary tested through `azh__events_bytes_ok(64 MiB)` / `+1`, and at list level with 5 full pictures (ok) / a 6th (refused).
- Decisions the plan left open (lane P: bind to these): camera with data NULL ignores w, h and len; remove event needs data NULL; `azh_nfc_read` needs len == 540 exactly (else AZH_E_ARG), `azh_nfc_place` the same; core code -1 text "the core is not running a game", -3 "the core refused the argument or its size", unknown code "the core returned a code the host does not know"; messages for the frozen texts carry no "azh_xxx:" prefix (exactly the plan's text); list-check errors read "azh_run: event I: <why>"; a mid-batch core error reads "frame N: <text>". `azh_nfc_state` out[0] is the core's 0..6, out[1] tag_on.
- Needs-core is decided by the five exports, so the stock core and a dev lazpy.4 core both give AZH_E_NEEDS_LAZPY_CORE "camera / nfc needs core lazpy.5".
- Lane P: `errors.py:from_code` must make AZH_E_ORDER a StateError for these calls and for texts starting "frame N:" (plan 2.5). Python `Event.data` is c_void_p: keep each bytes object alive until azh_run returns.
- Linux (lane L1): `host/guestev.c` also belongs in the Linux Makefile test list (and guestdev.c is picked by the library wildcard). `tests/hostfake/test_guestbind.c` is macOS-only (dylibs), like test-savedrain.
- Windows: not built. guestdev.c includes `plat/win_compat.h` like dbg.c; uses `__attribute__((format))` in guestev.c (gcc ok).

## Unproven
No real core has run these calls (no core with the five exports exists yet); `make win64` not run; no Python call path (lane P).

## For the main loop to wire
docs/storage/in-use.tsv rows (path, owner, made, frees_when):
.claude/worktrees/p16-h	lane H libazahar-py p16-h	2026-12-22	after the p16-h merge and a ClearCache pass
/tmp/libazahar-py-p16-h-report.md	lane H	2026-12-22	after the main loop has read it
(Scratch logs went to runs/p16/h/ inside the worktree, which goes with it; the brief said <MAIN>/runs but the worktree's runs/ is untracked and ignored.)
No new map lines needed except: docs/map should list host/guestev.c, host/guestdev.c, tests/host/test_abi11.c, tests/hostfake/test_guestbind.c, tests/hostfake/fakecore_guest.c (run tools/mkmap.py then tools/map_check.py). The item file docs/status/lazpy/1-in-progress/1600-... was not touched (Evidence line is the main loop's).
