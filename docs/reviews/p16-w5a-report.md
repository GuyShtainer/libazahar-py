# libazahar-py phase 16, lane w5a: the Python layer below `Wireless`

Branch `p16-w5a`, base `a955cfb`, worktree `<MAIN>/.claude/worktrees/p16-w5a`. Not merged, not pushed.
Core used for the real runs: `<MAIN>/runs/p16/reh/azahar_lazpy_libretro.dylib` (sha256 starts 70d118f8, 21 `lazpy_` names).

## Verdict

All steps of the brief are built, committed and tested; the gate is green. The live part took two runs, because a test app was not built here at first.

## Commits

| Commit | What |
|---|---|
| `135f9f4` | wireless: the pure packet router |
| `14fdeca` | slots: `acquire_many`, all or nothing for a group of copies |
| `781474b` | config: fixed console ids per copy of a link |
| `083805e` | worker: `net_enable`, `net_run`, `net_state`, and a slot the caller holds (steps 4 and 5 together, because `_client.py` serves both; the config id tests are here too) |
| `9a1ebb5` | emulator: a copy of a link: held slot, address, ids, refusals |

New files: `python/libazahar/_net_router.py`, `tests/python/test_p16_wireless.py`, `tests/python/test_p16_slots.py`.
Changed: `_cfg.py`, `_client.py`, `_host.py`, `_slots.py`, `_worker.py`, `emulator.py`, `errors.py`, `tests/python/fakeworker.py`.
Shared with lane p16-ql: `emulator.py` (77 changed lines) and `errors.py` (20).

## Gate, word for word

- `make`: exit 0; 40 lines in `host/libazhost.exports`.
- New test files alone: `37 passed` (`test_p16_wireless.py` 31, `test_p16_slots.py` 6).
- Fast suite, `python3 -m pytest -q -m "not slow"`: `1310 passed, 19 skipped, 222 deselected, 35 warnings in 315.68s (0:05:15)`, `rc 0`
- Live on `<CORE>`, first run: `24 passed, 7 warnings, 3 errors in 20.75s`. `test_p11_bootx.py` passed whole. The 3 errors
  are setup errors in `test_p15_open_frame_live.py`: `build/testapp-probe.3dsx` had not been built in this worktree.
- The same file after `make testapp-probe`: `3 passed in 31.14s`. The two were not run together again.
- `python3 -I tools/docs_check.py`: exit 0, 8 PASS, 0 FAIL.
- Step 7 look, second run: `LOOK PASS 0`, 57 PASS lines, 0 FAIL.

## Reds: 20 planted, 20 RED, 0 survived

Each was planted in the source, seen failing, and taken out again.

| Planted fault | Result |
|---|---|
| always empty the SD folder before the second boot | RED |
| never empty the SD folder | RED |
| a symlinked SD folder counts as empty | RED |
| `wireless:` test left out of `from_code` | RED |
| wireless ops at the wrong moment as HostError | RED |
| address written with `state=` | RED |
| second boot leaves the ids random | RED |
| step refused on a stopped copy | RED |
| reset not refused | RED |
| put sent also when there are no packets | RED |
| all-zero address let through | RED |
| `net_run` exit not an outcome | RED |
| held slot released after Popen | RED |
| held slot released on a failed start | RED |
| held slot not handed over | RED |
| own broadcast comes back | RED |
| group rounds without the random wait | RED |
| router sorts by arrival (by hand) | RED, 1 failed |
| slots taken one by one and kept (by hand) | RED, 4 failed |
| block 0x00090002 read as an offset (by hand) | RED, 1 failed |

The first 17 are in `<MAIN>/runs/p16/w5a/reds.log`; the last three were run by hand and have no log.

## Step 7: the calls on a real core

Script `<MAIN>/runs/p16/w5a/look.py`, output `look.log`.

- Ids of index 0 and 1 are right in the config, before and after the run; the address file is still ours after the run.
- `net_enable`, `net_state`, a 60-frame `net_run` and `net_enable(None)` all answer.
- `save_state` and `save_raw_state` are refused with the Wireless text and leave no file. A save after wireless is off works.
- The slot is held by caller and worker, then by the worker alone, and is free after the worker ends.
- A put while wireless is off is StateError "wireless is off".
- Extra, not in the brief: a host and a joiner linked through `route()`, with the copies answered in reverse order. Node ids
  1 and 2 at turn 166 (statuses 6 and 9), 152 packets, `bad=0` in both app logs. A rerun gave the same trail and counts.
- The first look run had 8 FAIL lines. That was my script: it compared the whole message, which has a second evidence line.
  It now compares the first line. The first output is kept as `look-first.log`.

**Round trip** of a 1-frame `net_run` with no packets, median of 300, on a loaded Mac (load about 32 to 38):

| | copy 0 | copy 1 |
|---|---|---|
| `net_run`, second look | 0.350 ms | 0.379 ms |
| `run`, second look | 0.241 ms | 0.377 ms |
| `net_run`, first look | 0.297 ms | 0.398 ms |
| `run`, first look | 0.309 ms | 0.513 ms |

Without the host's run time (second look): `net_run` 0.147 and 0.181 ms, `run` 0.089 and 0.173 ms. The two runs disagree on
which is slower, so any extra cost is below the noise here: at most about 0.1 ms. Measure again on a quiet Mac for a real number.

## Signatures W5b builds on

`libazahar._net_router`
- `MAX_COPIES = 8`, `BROADCAST`
- `address(index: int) -> bytes`; 0 to 7, else ArgumentError
- `Packet(frame, copy, order, type, channel, src, dst, data)`, frozen dataclass; property `raw -> bytes`. A taken record is
  `i32 frame` plus the packet; what `azh_net_put` wants has no frame number, so `raw` leaves it out.
- `parse(copy: int, data: bytes) -> List[Packet]`; HostError naming copy and record for a cut or wrong record
- `route(packets: Sequence[Packet], copies: int) -> Tuple[List[bytes], List[Packet]]`; the bytes for each copy, and all
  packets sorted by frame, copy, order. A packet to an unknown address goes to nobody and stays in the list.

`libazahar._slots`
- `acquire_many(n: int, timeout: Optional[float] = None) -> List[Slot]`; `n` below 1 or above the cap is ArgumentError at
  once. While it waits (0.2 to 1 s, random) it holds nothing.
- `SlotTimeout(seconds, slots, folder, wanted=1)`; new field `wanted`

`libazahar._cfg`
- `console_ids(index) -> Dict[int, bytes]`, `set_console_ids(path, index) -> None`; a missing block or wrong size is
  HostError and nothing is written

`libazahar.emulator`
- `_Group(index: int, slot: _slots.Slot)`, frozen dataclass; `Emulator(..., _group: Optional[_Group] = None)`
- `emu._set_group_member(on: bool)`; while on, everything that runs, loads or resets the copy is StateError `IN_GROUP_TEXT`:
  "this copy is in a Wireless group: use link.run, or link.close() first". `step` is let through on a stopped copy.
- `WorkerClient(..., slot: Union[bool, _slots.Slot, None] = None)`; a given Slot is never released by the client, on
  success or failure. **`Wireless` must release it.**

Worker ops, through `emu._client.request(op, args, Wait(...), frame_before)`
- `net_enable`, args `(mac bytes or None,)`; not 6 bytes or all zero is ArgumentError
- `net_state`, args `()`; four ints `(open, open by the guest, status, node id)`
- `net_run`, args `(records bytes, batch_bytes, packets bytes)`; returns `(result bytes, packets out bytes)`, or
  `("exited", info)` when the guest exits. The put is left out when `packets` is empty.

`libazahar.errors`: `WIRELESS_OPS`, `WIRELESS_SAVE_TEXT` ("this copy is in a Wireless group and a state cannot hold the
link: link.close() first"). A wireless op at the wrong moment is StateError; I/O and core faults of `net_run` stay HostError.

How `look.py` builds one batch:

```python
batch, _ = emu._build_batch(frames, (), None, None, 30, False, None, None)
records, _ = fold([], frames, emu._held, emu._home)
raw, out = emu._client.request("net_run", (records.tobytes(), bytes(batch), packets), wait, frame_before)
result = _abi.Result.from_buffer_copy(raw)
```

## What W5b must take care of

1. It calls `net_run` past `emu.run`, so it must keep `_stop` (through `_result`/`_stop_of`), `_held` and `_drop_domains` itself.
2. When a break cuts a step, frame and order numbers start again. Re-tag the packets (`dataclasses.replace`) before joining takes.
3. Error texts through the client have a second line, `(evidence: ...)`. Compare the first line or use `match`.
4. After a wireless error in `net_run` that batch's packets are lost and the stop reason is hidden (known host rule).

## Open items

- A first open that fails between the first and second boot leaves a config with random ids, and the next open keeps it.
- With only `keyboard_text` and no group, the second boot does not empty the SD folder, as before this lane.
- The HostError for a missing config file now ends "cannot set the console's name and ids" (was "cannot set keyboard_text").

## Lines for the main loop

Bullets for `docs/map/code.md`, beside the `python/` and `tests/python/` ones (I changed no docs):

- `python/libazahar/_net_router.py`: wireless packets between copies: made-up addresses, parse, delivery order; pure, no emulator.
- `tests/python/test_p16_wireless.py`: router, wireless worker ops, console ids, a copy in a link; no core needed.
- `tests/python/test_p16_slots.py`: `acquire_many`, all or nothing.

Row for `docs/storage/in-use.tsv` (tabs between the four fields):

```
runs/p16/w5a	laz-1620 lane w5a logs and look script	2026-12-22	phase 16 closed
```

`<MAIN>/runs/p16/w5a` now holds only logs and the look script; its run folders are deleted.
