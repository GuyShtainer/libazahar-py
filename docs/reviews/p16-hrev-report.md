# Review of the ABI 11 host code (camera / NFC events, wireless packets), branch p16-w3 at 7261535

## Verdict

**No blocker.** The Python layer can be built on this. Fix finding 1 first, or in the same lane, because it changes the first call Python
makes; it must be in before a release. Findings 2 and 3 are small and belong before the link code is written.

What ran, all in a private copy (`runs/p16/hrev/work/t`): `make`, `make test-host` (308,404 checks, 0 failed), the same tests except
test-savedrain with address and undefined-behaviour sanitizers (0 failed), 26 planted faults, and a new test that drives the real `azh_run`
with packets, events and an open frame (sanitizers on, 0 failed). No memory fault was found in guestdev.c, guestev.c, net.c or netframe.c.
Not run: a real core, Windows, Linux, pytest.

Paths are relative to the reviewed copy `runs/p16/hrev/src` unless they start with `runs/`.

## Findings, most serious first

### 1. A caller built for v1.5.0 gets 2,560 bytes written past its struct when it asks for the layout. CONFIRMED. Medium-high
`host/azhost.h:68`, `host/api.c:264` (`fill_fields`), called from `azh_abi_layout` (`host/api.c:274`).

- `AZH_MAX_FIELDS` went from 192 to 256, so `azh_layout` grew from 7,732 to 10,292 bytes. The function takes no size and clears the whole
  new `fields[]`. The caller compares `abi` and `size_layout` only after that write, so the check comes too late.
- Input: v1.5.0's own `python/libazahar/_host.py` `load()` on this library (`LAZ_HOST`, or an old checkout beside a newer `build/`). All the
  names v1.5.0 looks up still exist, so its name check does not stop it.
- Seen: the right `HostError` ("size_layout 10292, ctypes 7732"), then the Python process aborted (exit 134) in 3 runs of 3. Under guard
  malloc it crashed inside the call. A C program with v1.5.0's header: AddressSanitizer reports a heap overflow, write of 10,240 bytes, at
  `api.c:264`.
- The step from 160 to 192 rows (v1.4.0) had the same flaw, so this is an old habit used again, not a new kind of mistake.
- `test_abi.py`'s "an older host is refused" cannot see it: it edits a full-size struct.

**Smallest fix:** a new export that takes the size, for example `azh_abi_layout_sized(void *out, uint32_t size)`, which writes nothing when
`size` is wrong; Python uses that one. The old `azh_abi_layout` then writes only the 52 bytes before `fields[]`, with `n_fields` 0, so
every old caller refuses cleanly. Test: a 7,732-byte buffer with a guard pattern behind it.

### 2. After a refused `azh_run`, `azh_net_take` returns the packets of the batch before. CONFIRMED. Medium
`host/api.c:670` against `docs/HOST-API.md:286` ("Every `azh_run` empties the buffer first and a failed batch leaves it empty") and the
`azh_net_take` comment in `host/azhost.h`.

- Input: wireless on, a batch of 2 frames with 2 packets each, then `azh_run` with `frames` 0. It returns `AZH_E_ARG`, and `azh_net_take`
  then gives the 100 bytes of the earlier batch, with that batch's frame numbers.
- The same happens for a bad event list, an event at frame 1 with a frame open, and bad input records.
- The W3 report says the placement is deliberate; the contract says the opposite. A link that takes after every call would send old packets.

**Smallest fix:** call `azh__net_batch_begin()` at the top of `run_checked`. Or keep the code and change both texts to "a call refused before
its first frame leaves the last batch's packets".

### 3. Loading a state leaves the core's outbox and the console address untouched. Host side CONFIRMED, effect on a real core PLAUSIBLE. Medium
`host/state.c:551` and `:653`; `docs/HOST-API.md:301` ("Loading a state keeps the switch").

- **Old packets.** Both loads empty only the host's batch buffer. A packet already queued in the core (from a frame a stop left open, a
  frame ended by `azh_step`, or the frames the load itself runs to drain the guest) comes out as frame 1 of the first batch after the load.
  Shown with the fake core: one packet queued, state loaded, a 1-frame batch in which the guest sent nothing, and `azh_net_take` gave that
  packet. The W2 brief says the core's `Reset()` clears the outbox, but no brief says that a load calls it.
- **Address.** `lazpy_net_enable` also writes the address into the shared page, and the shared page is part of a state (`shared_page.cpp`,
  `Handler::serialize`). After a load the guest reads the address from when the state was saved, while its packets carry the one given to
  `azh_net_enable`. Two copies loaded from one state would read the same address.

**Smallest fix:** after a successful load with wireless on, the host switches the core off and on again with the kept address, and reports it
if the core says -2. Without a host change, Python does `azh_net_enable(NULL)` and then `azh_net_enable(mac)` after every load.

### 4. An event refused at frame N leaves frame N partly applied. CONFIRMED. Low-medium
`host/run.c:430-434`, `host/guestdev.c` `azh__events_at`; `docs/HOST-API.md:251` ("stops the batch before that frame").

- Input: at frame 2 a button record, "remove tag" and "place tag" with a tag the core refuses. Result: `AZH_E_ARG` "frame 2: ...",
  `frames_run` 1, `stop_reason` 0. The old tag is gone, no tag is on the reader, and frame 2's buttons stay held for the next batch.
- With wireless on, the packets of frames 1 to N-1 are lost as well, although the guest ran those frames.

**Smallest fix:** say so in HOST-API.md: earlier events of that frame and its input records stay applied. No code change.

### 5. An overflow error hides why the guest stopped. CONFIRMED by reading. Low
`host/run.c:441-456`. When `azh__net_after_frame` fails, `stop_after` is skipped. If the guest also exited, crashed or broke in that frame,
the caller sees only the wireless error and `stop_reason` 0. The next batch does not report it either, since the message record starts afresh.
**Smallest fix:** a line in HOST-API.md, or run `stop_after` for the reason even when the packet step failed.

### 6. Calls that fail still change state. CONFIRMED. Low
- `host/api.c:511-515`: an `azh_reset` refused with `AZH_E_ORDER` has already switched wireless off and dropped the event list (run: a
  refused reset, then wireless is off).
- `host/state.c:550-551` and `:652-653`: a load refused for a bad path or a foreign state has already dropped the list and the packets.
- `host/net.c:167-171`: when the core refuses packet K of an `azh_net_put`, packets 0 to K-1 have already gone in. Repeating the call sends
  them twice.

**Smallest fix:** move the drops below the argument checks, and add one sentence on `azh_net_put` to HOST-API.md.

### 7. The core's byte count is trusted. PLAUSIBLE. Low
`host/net.c:254`. `got` is not compared with the buffer size before `(int32_t)got` goes to the parser. A core that returns 0 with a larger
count makes the host read past `scratch`. W2's core is still being written.
**Smallest fix:** `if (got > cap) return azh_fail(AZH_E_CORE, ...)`.

### 8. Text only. CONFIRMED. Low
- `host/azhost.h`, comments of `azh_camera` and `azh_net_enable`: "Errors, in this order" lists the open frame before the missing exports.
  The code and HOST-API.md check the exports first.
- `azh_run_batch` has no caller and is not exported.

## Tests that would still pass if the code were wrong

26 faults were planted one at a time. `make test-host` stayed green for 19 of them; pytest was not run against them. One of the 19 changes
nothing (`azh__net_drop` in `azh_reset`, because switching off already releases the buffers).

| Planted fault | `make test-host` | What catches it |
|---|---|---|
| packet hook in `run_frames` removed, or given the wrong frame, or run on an open frame | green | new test |
| `azh__events_at` in `run_frames` removed | green | new test |
| `azh__events_begin`, or the drop after `azh_run`, removed | green | new test |
| batch buffer not emptied at the start, or after a failed batch | green | new test |
| `frame_open` always 0 after a batch | green | new test |
| `azh_reset` keeps the event list, or leaves the core's wireless on | green | new test |
| `azh_load_state` keeps the event list | green | new test |
| width and height swapped, in `azh_camera` and in a camera event | green | new test (6x2 picture; the old ones are 4x4) |
| `azh_net_put` always sends the first packet, or always sends length 20 | green | one line in the fake core, below |
| `azh_net_enable` treats the core's -1 as success | green | nothing yet: the fake needs a "not running" lever |
| switching on again keeps the old batch | green | nothing yet: run, enable again, take must give 0 |

Fake core: in `tests/hostfake/fakecore_net.c`, `lazpy_net_put` should also refuse `len != 20 + size`, as the frozen signature says.

### The test that closes the packet hook

Written and green: `runs/p16/hrev/work/t/tests/hostfake/test_netrun.c`. Copy it to `tests/hostfake/` and add it to `make test-host`.

- **Link:** every `host/*.c` except `azhost_main.c`, plus `-lz -lpthread`. No stubs are needed.
- **Set up:** `dlopen` the existing `build/netcore-all.dylib` and pass it to `azh__net_bind`. Set `azh_g.phase = AZH_PH_BOOTED`,
  `azh_g.first_run_done = 1` and `azh_g.core.run` to a function that calls `fake_net_push`. The test file defines the debug and guest
  exports itself and binds them with `dlopen(NULL)`.
- **Checks:**
  1. 3 frames with 2 packets each: `azh_net_take` gives 6 records with frames 1,1,2,2,3,3 and the right data.
  2. A second batch replaces the first one's packets.
  3. `fake_net_set(0, 1, 1)` in frame 2: `AZH_E_IO` "... in frame 2", `frames_run` 2, then nothing to take.
  4. A stop inside frame 2: only frame 1's packet can be taken, and `azh_net_put` is refused. The next batch gives both parts as frame 1.
- Removing the hook turns check 1 red; giving it `i-1` turns check 1 red; dropping the open-frame condition turns check 4 red.
- Started with any argument, it also prints findings 2, 3, 4 and 6 as they behave today.

## Checked and found right

- Length sums are 64-bit where they can grow; the event copy is bounded at 10,000; no list or data pointer survives any exit of `azh_run`.
- The signatures and return codes match the frozen briefs on all three systems (fixed-width types, records read and written byte by byte).
  The camera call also matches the core source that exists.
- None, some or all exports: 0, refused at open, bound. An old core still works for everything else.
- `azh_result` stays 368 bytes; `frame_open` uses old padding at offset 364. The library exports exactly the 39 listed names.
- The largest packet an app can send (0x5C6 bytes of data plus headers) is well below 4,096, so real traffic should not trip the size check.
- Everything runs on the thread that calls `azh_run`; there is no lock to get wrong.

## For the Python layer

1. Nothing of the 10 new calls is in `_host.py`'s prototypes yet. Bind `rgb`, `tag`, `mac` and packet buffers as pointers with explicit
   lengths, never as C strings: they contain zero bytes.
2. Keep every event's bytes referenced until `azh_run` returns. The host copies the structs, not the data.
3. Order: load or reset first, then `azh_events`, then `azh_run`. A load or reset, even a refused one, drops the list.
4. An early stop (breakpoint, guest exit, text match, wall limit) silently drops the events after it. To go on, send the rest again with
   frames renumbered from the new batch's frame 1.
5. After a stop inside a frame, an event at frame 1 is refused. `azh_result.frame_open` tells you; the next batch's frame 1 is the rest of
   that frame.
6. On an event error the result struct is filled: `frames_run` is right, `stop_reason` is 0 and means nothing. `_op_run` raises and drops the
   struct today, so the caller cannot learn how far the guest got.
7. Check events in Python before the run (tag format, one tag at a time): a refusal in the middle costs what finding 4 lists.
8. Take packets only after an `azh_run` that returned `AZH_OK` (finding 2). Ask with `cap` 0 first: `AZH_E_ARG` and `*len` is the size needed;
   or keep one 8 MiB buffer.
9. A failed batch loses all its packets while the guest has moved on by `frames_run` frames. The link cannot resume from there; treat it as
   broken.
10. The frame number is where the packet was collected. Packets from an `azh_step`, or sent while `azh_net_put` was being handled, come as
    frame 1 of the next batch. The 512-packet limit also counts from the last collection.
11. After every load with wireless on: `azh_net_enable(NULL)`, then `azh_net_enable(mac)` (finding 3). If the state was saved with the app's
    wireless open, the second call is refused with `AZH_E_ORDER`.
12. `azh_reset` switches wireless off, a load does not. Keep Python's own flag in step with that.
13. Do not repeat an `azh_net_put` that failed with `AZH_E_CORE` (finding 6).
14. `errors.py` turns `AZH_E_ORDER` into a plain `HostError` for every op except saves. For a save with wireless on it puts the
    "guest is stopped" text in front, which is wrong there. Both need a rule of their own.
15. Some texts have no `azh_...:` prefix ("a frame is open: run on first", "frame N: ...", "wireless: ..."). Do not match on the prefix.
