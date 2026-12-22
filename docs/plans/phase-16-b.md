# Phase 16 plan, part B: local wireless, Linux from source, and saved states that find their own SD folder

Written 2026-12-22 by the part B planner, revised the same day after `docs/reviews/p16-review.md` under the rulings of `docs/briefs/p16-rev.md`, with the
wireless spike's result (`docs/reviews/p16-ws-report.md`, PASS). It sits inside the frame of `docs/plans/phase-16-a.md` section 0. This is the version to build.
Marks: **[M]** measured, **[S]** read in source, **[I]** inference.
AZ = `dl/azahar-src/build-src/azahar-unified-source-2126.2/src`, patches 0000-0020 applied. `uds:N` = AZ `core/hle/service/nwm/nwm_uds.cpp:N`.
Lines move: every lane finds its anchors again first. The conditions of `docs/reviews/p16-ip-report.md` bind every lane.

## 0. Slots used, frozen names, and four points for part A

| Slot | Used for |
|---|---|
| Patch 0023-lazpy-net | wireless (section 4.1) |
| Patch 0025-lazpy-state-paths | the SD fix (section 2) |
| Core exports | 4 (below). With part A: 12 + 5 + 4 = **21** |
| Host ABI 11 | 4 calls `azh_net_*` (section 4.2). No new struct, no field in `azh_result` or `azh_batch` |
| Live protocol 8 | nothing from part B |
| Test apps | `testapp-uds/`, `testapp-sdopen/` |

**Frozen names.** A lane that needs another one stops and reports.
| Kind | Names |
|---|---|
| Core exports | `int lazpy_net_enable(const uint8_t* mac)`, `int lazpy_net_take(uint8_t* buf, uint32_t cap, uint32_t* len)`, `int lazpy_net_put(const uint8_t* buf, uint32_t len)`, `int lazpy_net_state(uint32_t out[4])` |
| Core C++ | `FileUtil::RebaseUserPath`, `FileUtil::RebasedPath::make`; `NWM_UDS::LazpyReceive`, `NWM_UDS::LazpyIsOpen` |
| Host calls | `azh_net_enable`, `azh_net_put`, `azh_net_take`, `azh_net_state` (signatures in 4.2) |
| Packet bytes | `u32 size, u8 type, u8 channel, u8 src[6], u8 dst[6], u16 zero`, then `size` bytes of data; little-endian. The host puts `i32 frame` before each on the way out |
| Addresses | copy i: `02:4C:5A:00:00:(i+1)` |
| Python | `Wireless(copies, *, step=1)`, `Wireless.open(app, workdirs, *, each=None, step=1, **emulator_kwargs)`, `.copies`, `.run(frames, *, inputs=None, shots=None, timeout=None)`, `.close()`; `WirelessResult.frames, .stopped_by, .stopped, .packets, .shots`; files `wireless.py`, `_net_router.py`; `_slots.acquire_many(n, timeout)`; `_cfg.set_console_ids(path, index)`; worker ops `net_run`, `net_enable`, `net_state`. `packets` is a tuple of `(frame, copy, packet bytes)` in delivery order, `frame` counted in this call |
| Fixtures | `uds_app`, `sdopen_app` (each `(3dsx, elf)`), `old4_core` (env `LAZ_CORE_OLD4`, default `runs/p16/core-lazpy4/azahar_lazpy_libretro.dylib`) |
| App globals | `g_uds`, `g_sd530` |

Four facts part A's lanes need:
1. **`AZH_MAX_FIELDS` is full.** `host/azhost.h:68` says 192 and `field_rows` in `host/api.c:53` has exactly 192 rows [S]. `frame_open` is row 193 and trips
   the `_Static_assert` (`api.c:248`). Lane H raises it to 256 and `python/libazahar/_abi.py` (:96, :187, :269) with it.
2. **The export lists go from 12 to 21 in one edit by the main loop**, in the rehearsal tree before W5: `tests/gate_f2.py` `LAZPY_EXTRA`, `tools/release_check.py:73`,
   `.github/workflows/core-win64.yml:280`, `tools/build-core-win64.sh:182`. Until then a lane passes its own names with `gate_f2.py --extra-names` (as in C, no leading underscore).
3. **The Makefile check in `test.yml:28-52` is already red on main** [M: its commands run by hand]. It compares with v1.0.0 and allows only `audio.c`. Lane L1 fixes it
   (section 5.1). Until then nobody should read it as caused by `guestdev.c` or `net.c`.
4. **T18 looks for the tag's file name and the tag's folder only.** Every state holds the workdir's absolute path in its archive strings [M for SD], inside a compressed stream: unpack it first.

## 1. Exit gate of part B

1. SD: a state made in folder A and restored in folder B reads and writes only B (S1, S2, S4). States of lazpy.3 and .4 too (S3).
2. Two copies of our test app find each other, connect and exchange 100 counters; two equal runs give the same packets, screens and app memory, also from fresh folders (N1, N2).
3. Three copies: a message from one client reaches the other (N3).
4. When the host leaves or ejects a client, the client is told and can join again (N4). One copy that stops early is named, and nothing hangs (N6). A break keeps the group (N14).
5. A save is refused inside a wireless group, and works as before outside one (N7). Wireless off is the behaviour of lazpy.4 (N8).
6. No worker holds an internet socket: Mac and PC (N9). No such claim is made for Linux.
7. Linux: the host builds, and its C and fast Python tests pass, in a local container, **before** any push is asked for (X1-X3).
8. Linux in CI: core from the pin, test app, slow tests (X4). **Needs Guy's yes for the push.** Without it the phase can close with "Linux: builds locally, not proven in CI",
   README unchanged, item 1650 in `3-waiting-on-guy/`.
9. Full suite green on both machines after the rebuild; items moved with Evidence; one opus as-built review with part A.
Not in this gate: a release, a Linux release file, `release-legal-audit`.

## 2. The SD fix (item 530): one core patch, 0025

**Cause** [M, Mac and PC, lazpy.4]: the state holds the saver's absolute SD path. A restore in another workdir reads and writes the saver's folder; if that folder is gone,
every new open fails. Files that were open at the save are fine: their path already goes through `FileUtil::Path` (AZ `common/file_util.h:670`) [S].

### 2.1 Decision: change the load, not the save
The likely fix was `FileUtil::Path::make`, which writes `%CITRA_USER_DIR%` into the state. I recommend a load-only fix instead:

| | `Path::make` (placeholder on save) | **Load-only (recommended)** |
|---|---|---|
| lazpy.3/.4 state on lazpy.5 | not fixed; needs a second mechanism | fixed by the same code |
| lazpy.5 state on lazpy.4 | loads, then every new SD open fails without a word (lazpy.4 does not expand it) [S] | works exactly as a lazpy.4 state does today |
| Frame rule "a lazpy.5 state loads on lazpy.4" | broken | kept |
| Bytes in the state | changed | **unchanged** |
| Home folder readable in a state | no longer in these strings | still there, as in every release so far |

So the answer to "0025 changes a serialize": it changes what is done with ten strings **after** they are read. What is written, and its type, stays the same, so states load in both directions.
To flip later for privacy: add the placeholder on save, about 5 lines, and accept the second row.

### 2.2 The patch (~45 lines)
- AZ `common/file_util.h` beside `struct Path` (:78-104):
  - `std::string RebaseUserPath(const std::string& in, const std::string& user_dir)`, inline in a new header `common/lazpy_rebase.h` (only `<string>`)
    so a test can compile it alone: find the **last** `/Azahar/sdmc/` or `/Azahar/nand/`; none -> return `in`; else return `user_dir` + the part from `sdmc/` or `nand/` on. Pure, no file access.
  - `struct RebasedPath`, a copy of `Path`'s shape: save writes the string raw; load reads it, then `str = RebaseUserPath(str, GetUserPath(UserPath::UserDir))`.
- Replace `ar & X` by `ar & FileUtil::RebasedPath::make(X)` at these places [S]: `archive_sdmc.h:50, :82`; `archive_sdmcwriteonly.h:68`; `archive_nand.h:53, :106`; `savedata_archive.h:46`;
  `archive_systemsavedata.h:59`; `archive_source_sd_savedata.h:54`; `archive_extsavedata.h:90`; `hle/service/plgldr/plgldr.cpp:74`. **Ten places.**
- `layered_fs.h:145-146` stays plain: its path is `/Azahar/load/mods/...` [S `ncch_container.cpp:641-646`], which is not part of a snapshot, so mapping it would lose the mod.
- Inside `namespace FileSys` the name `Path` is another type: write `FileUtil::` in full.

### 2.3 The questions about order, nesting and separators
- **`SerializePath` order** [S]: ROM file, user dir, SDMC, NAND. SDMC and NAND lie inside the user dir, so the user dir always matches first and the last two never match. Safe.
  `StringReplace` changes the first match only; an absolute path starts with the user dir, so that is the right one. We do not depend on any of it now.
- **One workdir inside another**: the last marker is the right one, because everything after it is our own numeric folder names (`Nintendo 3DS/...`, `extdata/...`), never text from the guest [S].
  There is deliberately no "already starts with our folder" shortcut: with A = `/x/a` and B inside A's SD folder that test would say "already ours" and be wrong.
- **Windows**: `DIR_SEP` is `/` on every platform, and the user dir is the save folder plus `/Azahar/` (AZ `common/common_paths.h:12`, `citra_libretro/core_settings.cpp:1209-1218`) [S]. So the
  marker has forward slashes in a Windows state too, whatever stands before it.
- **NAND**: after the fix a restored copy uses its own NAND. That is what USING already claims (`docs/USING.md:530`).
- **Load order**: the user folder is set before a state loads (AZ `core/core.cpp:945`) [S, checked again by the review].

### 2.4 The lane's Python warning: dropped
Branch `p16-sd` keeps `testapp-sdopen/` only. Out go `_write_sd_home`, `_check_sd_home`, the `.sdhome` file, `test_sd_home.py` and its USING paragraph: the file would put the
user's home path in plain text beside every shared state, and with lazpy.5 there is nothing left to warn about. `emulator.py` goes back to main's version, so nothing in part A waits for it.
USING gets these lines instead (lane SD writes them):
- "Cores up to lazpy.4: restore in the same workdir path, or new files go to the folder the state was made in. From lazpy.5 a state follows the new workdir, states of lazpy.3 and .4 included."
- "The new workdir has its own NAND. What the app wrote to NAND before the save is not there after a restore in another workdir."
- "Mods (`load/mods`) are still read from the folder the state was made in."
- "A state file holds the full path of the workdir it was made in. Keep that in mind before you share one."

## 3. Wireless: what ships

| # | Piece of the design | Verdict |
|---|---|---|
| 1-5 | test app, core patch, host, router, group | ship |
| 6 | full UDS state, group save | **leave out**. It changes serialized types (the frame forbids it), needs about ten more fields including events and queued packets, and `load` must rebuild timers |
| 7 | client learns that the host left or ejected it; the host forgets an ejected client | **ship**, ~50 lines in 0023. Every link session ends this way, so without it every client test ends in a wait |
| 8 | gate, socket proof, docs | ship |

**What the spike showed** [M, Mac, lazpy.4 + a throwaway patch, `testapp-uds` spike version]:
- Packets handed over between two `retro_run` calls carry scan, connect and data, at step 1 (connected at frame 42, first data 43-44) and step 4 (52, 56-60). No fallback queue is needed.
- Two equal runs give equal packets, screens, app memory and SD log, **once each copy starts with the same console id**. The id is drawn at random at a fresh folder's first boot and goes into the
  beacon (99 of 1220 packets differed before that was fixed). Section 3.1 has the answer.
- The data event fires once per signal, so an app that pulls one packet per event loses 3 of 4 at step 4. An app must pull until the queue is empty. Our app and USING both say so.
- A pair ran at 115-150 frames/s per copy where one copy alone ran at 167-263, on a Mac under load 45-54.
- **Not covered, so rows here must:** three copies (N3), eject (N4), a dying worker (N6), the overflow (N10), Download Play gate (N13), Windows (W6), equal console ids in two copies (N2, second half).

**What could be left out of lazpy.5** if the rebuild would have to wait: first piece 7, then all of 0023. 0025 is small and stays.

### 3.1 What a caller writes
```python
with Wireless.open(app, [dir_a, dir_b], each=[{"sd_seed": host_sd}, {"sd_seed": join_sd}]) as link:
    a, b = link.copies
    r = link.run(600, inputs={a: [(10, Buttons.A)], b: [(200, Buttons.A)]}, shots={a: [600], b: [600]})
    r.frames, r.stopped_by, r.stopped, r.packets, r.shots[a][600]

with Emulator(app, dir_a, state=lobby) as a, Emulator(app, dir_b, state=lobby) as b:
    b.run(40)                                  # each copy may first be driven alone
    with Wireless([a, b], step=1) as link:     # joined: from here only link.run
        link.run(600)
```
- `Wireless.open(...)` takes all slots at once, boots all copies, joins them, closes them at the end. `each` is one dict of `Emulator` arguments per copy, on top of the common ones.
- `Wireless(copies)` joins 2 to 8 open copies. `close()` lets them go; it does not close them. It is always allowed, also while the apps have wireless open: queued packets are dropped, later sends
  are dropped silently, and each copy may go on alone (its app sees a partner that went silent). Such a copy cannot join a group again until its app has closed wireless.
- `run(...)`: keys are the copies; frames count from 1 in this call, as in `Emulator.run`.
- **One step:** every copy runs `step` frames at the same time, each in its worker, in **one worker round trip** (put all packets, run, bring back the result and the packets tagged by frame); wait for all;
  sort the packets by (frame, copy, order sent); a broadcast goes to all but the sender, the rest to the matching address. The next step starts with them there.
- Reading memory, `screens()`, `audio` of a single member and so on between two `link.run` calls work as before, as long as they run no frames.
- `step` 1 to 30, default 1. A bigger step is faster and slower to answer: a packet arrives at the end of the step it was sent in. Connecting takes four one-way trips against a limit of about
  299 frames [S]; hence 30. `run(n)` with n not a multiple of `step` ends in a short step, so with `step` above 1 `run(10)` twice is not `run(20)`: equal runs need equal calls. USING says so.
- **Addresses:** copy i gets `02:4C:5A:00:00:(i+1)`, a locally administered address, made by us, never a console's. It is set in the core at join. Reason: the console address
  is inside a state [S cfg.cpp:48], so two copies started from the same lobby state would have the same one, and the host copy silently refuses a duplicate [S uds:474].
- No CLI, no live session and no `Pool` form in this phase.

**A stop inside a group.** A break, watch or `Emulator.step` stop keeps the group. The other copies finish the step; `link.run` returns with `stopped_by`, `stopped` (copy index) and `frames` = whole steps done.
Memory, registers, breakpoints and `Emulator.step` work on the stopped copy. The next `link.run` first finishes that copy's open frame and the rest of its step, only then routes the step's packets, and goes on;
the finished step counts in the new call's `frames`: it is frames 1 to L of the new call (L = its length; `run(n)` with n below L is an `ArgumentError`). The group keeps the inputs and shots that the first call had asked for in that step and applies them; new inputs or shots for frames 1 to L are an `ArgumentError`. If two copies stop in one step, `stopped` is the lowest. Only an exit, a fatal guest error or a dead worker ends the group.

**The console id: what repeats and what does not.** `Wireless.open` on a folder without a config file boots that copy once, closes it, writes fixed made-up ids for copy i into the config file and boots again: the way
`keyboard_text` already does it (`emulator.py:317-366`). It costs one extra boot per copy, once per folder. Each copy keeps its slot from the first boot to the second: the opener holds it, not the client. A folder that has a config keeps its id. With `state=` nothing is written: the id is inside the state, so copies
started from one state share it. USING says plainly:
| Start | Two equal runs give equal packets |
|---|---|
| `Wireless.open` on fresh folders | yes (N2) |
| the same folders again with `fresh_sd=True`, or the same state | yes (N2) |
| copies opened by hand with `Emulator(...)` on fresh folders, then `Wireless([a, b])` | **no**: each new folder draws its own console id, and it is in the beacon |
| an app that asks the system for random bytes | not promised |

### 3.2 Misuse
| Mistake | Result |
|---|---|
| Core older than lazpy.5 or the stock core | `NeedsLazpyCore`, at join, before anything changes |
| Fewer than 2 or more than 8 copies, one copy twice, a closed copy, a copy already in a group, `step` outside 1..30, copies on different core versions | `ArgumentError` naming the copy |
| The app already has wireless open at the join | `StateError` "copy 1 already has local wireless open: join before the app opens it" |
| A copy stopped inside a frame at the join | `StateError` "a frame is open: run on first" |
| `a.run()`, `load_state`, `load_raw_state`, `reset` on a member, or `step` on a member that is not stopped | `StateError` "this copy is in a Wireless group: use link.run, or link.close() first" |
| `inputs` or `shots` for something that is not a member, a frame out of range | `ArgumentError` before the first step |
| Saving a member (`save_state`, `save_raw_state`), whether or not its app has opened wireless | `StateError` "this copy is in a Wireless group and a state cannot hold the link: link.close() first". The host refuses it, because `azh_net_enable` is on |
| Saving a copy outside a group whose app has wireless open | saved, as on lazpy.4. USING: "the state does not hold the wireless session: after a load the app believes it is open and the service is closed" |
| More than 512 packets or 1 MiB sent in one frame, or more than 8 MiB in one step | `HostError` "wireless: copy 0 sent more than 512 packets in frame N" (or the size); the group ends. Never a silent drop |
| A guest hits a break or watch | see 3.1: the group stays |
| A guest exits | the others finish the step, packets sent so far are delivered, `run` returns with `stopped_by` and `stopped`, `frames` = whole steps done. The group is finished: another `run` is `StateError` |
| A guest passes bad arguments that Azahar asserts on (one node in a network, two binds on a channel, a wrong shared memory size) | that worker dies (a fatal guest error, `GuestError`, is treated the same way). The others finish the step, then the caller gets the usual `HostCrashed` with the tail of `host.log`, its text starting "copy 1 (dir_b), step from frame 121: ". The others stay open; the group is finished |
| A member is closed | the next `link.run` is `StateError` naming it; the group is finished |
| Two scripts each wait for the other's slot | cannot happen with `Wireless.open` (all or none, then back off). With copies opened one by one it can; USING says so |

### 3.3 The open points of the design, settled
- **Exports on Windows:** the `.def` is made from `libretro.osx.def` by `sed` (`tools/build-core-win64.sh:181`) [S]. W2 adds the names to the `.def` in its patch; the main loop raises the count (section 0). Linux exports by default
  visibility (AZ `CMakeLists.txt:362-364`) [S].
- **Download Play gate:** that service calls `NWM_UDS::Initialize` straight, the guest arrives through the two IPC handlers `InitializeWithVersion` and `InitializeDeprecated` (uds:733-775) [S]. A flag
  `guest_session` goes true at the end of those two only, and false in `Initialize` (uds:694), `ShutdownHLE` (uds:599) and the constructor. While it is false, nothing is queued and nothing is taken in.
- **Outbox limit:** see the misuse row. The core keeps a "too much" mark until the host reads it; the host ends the batch in that frame.
- **The USING sentence:** "No network socket is opened for it: packets move between the copies through your Python process." The worker's own pipe is a local socket pair on the Mac and Linux, so the
  proof counts internet sockets (IPv4, IPv6) only. Beside it: "An app that uses internet sockets itself still opens real ones" (AZ `soc_u.cpp:845, 895`) [S]. The opus review of both parts must confirm the sentence, as the IP report asks.
- USING also says: pull until the queue is empty (one signal can stand for several packets); a pass proves the app's logic, not real radio; a host that calls only `udsExit` without destroying its network
  tells nobody. Gaps: the network password is not checked; a full network makes the client time out; spectators cannot be ejected; the
  network attribute call does nothing; scanning while connected is missing; a broadcast `SendTo` always reports success (one to a node that left fails since the re-check, 12-22); the receive queue has no limit [S]. No use of the other feature names on the IP report's list.
- Beacon keys stay zero, data frames stay unencrypted, as Azahar has them. No comment about the real key in our files.

## 4. Changes by layer

### 4.1 Core patch 0023-lazpy-net (lane W2, ~230 lines, most in a new file)
- New `citra_libretro/lazpy_net.{h,cpp}` (GPLv2+ header as in `lazpy_debug.cpp`):
  - state: `enabled`, `mac[6]`, `guest_session`, outbox (vector plus byte count, own mutex), `overflow`. `Reset()` clears all but `enabled` and `mac`.
  - `lazpy_net_enable`: NULL = off, always 0: clears the outbox, and later sends fall into the stock body, which drops them. With an address: 0; -1 not running; -2 wireless is open already. Sets the address,
    also in the shared page as uds:1732 does.
  - `lazpy_net_take`: 0; -3 buffer too small (nothing lost); -4 overflow since the last take.
  - `lazpy_net_put`: 0 taken; 1 nobody listening; -3 bad packet. Calls `OnWifiPacketReceived` (uds:553).
  - `lazpy_net_state`: open by anyone, open by the guest, connection status, node id.
  - `take` and `put` are called only between two `retro_run` calls on the thread that runs the core, never from inside `SendPacket`: the connect call sends before it has made its wake event (uds:1398-1413) [S].
- `nwm_uds.cpp`:
  - `SendPacket` (:81): when enabled, fill the sender address, queue if `guest_session`, return. Else the old body.
  - `GetMacAddress` (:1644): when enabled, our address. The guest flag as in 3.3.
  - The body of `HandleDeauthenticationFrame` (:499) that removes a node (map, bitmask, changed nodes, counts, node info, event) becomes a helper called with the lock held.
  - **Eject, host side:** `EjectClientHLE` (:1065), when enabled, also removes the node with that helper; a broadcast eject removes every client. Without it the host keeps the address and
    `HandleAuthenticationFrame` (:474) silently refuses the ejected copy for good (W2 measured: not for good, its first try times out after 300 frames and a later one works).
  - **Client side:** `HandleDeauthenticationFrame`, when enabled and we are a client or spectator and the sender is `network_info.host_mac_address` (set at uds:280): `connection_status = {}`, then status
    `NotConnected`, reason `ConnectionLost`, the old node id; signal the status event and every bind event; clear `channel_data`; model `DisconnectNetworkHLE` (:1448-1484). So a rejoin starts clean and the app
    must bind again. A second frame finds "not connected" and is ignored.
  - `DestroyNetworkHLE` (:1111): when enabled, send one broadcast deauthentication before the status is cleared (`EjectClientHLE` shows the packet).
  - This follows libctru's documented meaning of these states, not a capture from a console [I].
- `nwm_uds.h`: a public `LazpyReceive(packet)` and `LazpyIsOpen()` (reads `initialized`, :580).
- **No `serialize` is touched.** `CMakeLists.txt`, `libretro.osx.def` (4 names), "Modified by libazahar-py" notices, `core/README.md` rows 0023 and 0025: the lanes hand over the text, the main loop wires. No export list outside the patch.

### 4.2 Host, ABI 11 (lane W3, after lane H)
```c
int azh_net_enable(const uint8_t *mac);                    /* 6 bytes, NULL = off; after boot */
int azh_net_put(const uint8_t *buf, int32_t len);          /* any number of packets, before azh_run */
int azh_net_take(uint8_t *buf, int32_t cap, int32_t *len); /* what the last batch sent: i32 frame, then the packet */
int azh_net_state(int32_t out[4]);
```
- New `host/net.c` (~160 lines): binds the 4 exports like `azh__dbg_bind` (none 0, all 1, some -1 -> `AZH_E_CORE` in `host/core.c:112`), the call gate of `guestdev.c`, framing checks, a buffer of 8 MiB per batch. With a frame open: `enable(mac)` and `put` are refused ("a frame is open: run on first"); `enable(NULL)`, `take` and `state` are allowed.
- `host/run.c` `run_frames` (:429), after `azh__fault_poll()`: `if (rc == AZH_OK && done) rc = azh__net_after_frame(i)`; a no-op when not enabled. An overflow in the core, or a full 8 MiB buffer, ends the batch there
  with `AZH_E_IO` (`HostError`), its text starting "wireless:" and naming the batch frame.
- `host/state.c` slot save and raw save: `AZH_E_ORDER` with its own text while `azh_net_enable` is on for this host, whatever the app has done. One flag, checked before anything is written; no look at the core. `errors.py:234`
  makes that a `StateError` for both ops, but puts the breakpoint text in front; W5a gives a text that starts "wireless:" its own words.
- `libazhost.exports` (+4), `host/net.c` in the source lists that name files (Mac `TEST_SRC`, `WIN_TEST_SRC`, the Linux list), `docs/HOST-API.md`, new `tests/host/test_net.c`. The framing functions are pure and sit apart
  from the bindings so they link into `test-host`.

### 4.3 Python (lanes W5a and W5b; W5b is `wireless.py` and the live rows, W5a all the rest)
| File | Change |
|---|---|
| new `_net_router.py` | parse and build packets, sort, route, addresses. Pure, no emulator |
| new `wireless.py` | `Wireless`, `WirelessResult`; one thread per copy; splits inputs and shots by step; the open frame of a stopped copy; early stop; exceptions with the copy named |
| `_slots.py` | `acquire_many(n, timeout)`: one `_try_round` pass (:150, :135 on Windows) per slot; if fewer than n, release all, wait a random 0.2-1 s, retry. `n` above `cap()` -> `ArgumentError` at once |
| `_client.py:144`, `emulator.py:269` | an internal argument for a slot already held. The client hands it to the worker but does **not** release it: the opener does, after that copy's last boot |
| `_worker.py:72 _op_run` | new op `net_run`: put, `azh_run`, take, in one round trip (a round trip costs ~0.11 ms [M]); no put when there are no packets, so an open frame can be finished. Small ops `net_enable`, `net_state` |
| `_host.py`, `errors.py` | 4 signatures; `from_code`: the save refusal's own text, and `AZH_E_ORDER` of the three net ops is a `StateError` |
| `_cfg.py` | `set_console_ids(path, index)`: writes blocks 0x00090000, 0x00090001 (u64 console id each) and 0x00090002 (u32 random number) [S `cfg.h:59-61`] with fixed made-up values per copy. A block of 4 bytes or less holds its data **in the offset field**, so `find_block` does not serve for 0x00090002; `tests/python/test_p11_bootx.py:233` shows the reading rule |
| `emulator.py` | an internal argument for the copy index: on a fresh folder the second boot of `_second_boot` (:356) with `set_console_ids`, and our address in `<workdir>/sys/Azahar/sysdata/mac.txt` (the file that counts [M]); a member flag that makes `run`, loads, `reset` and `step` refuse. Before the second boot the SD folder is emptied and filled again, but only if it was empty before the first (or `fresh_sd`): files a caller put there are never deleted |
| `__init__.py` | exports (main loop) |

`live.py` and `_live_holder.py` are not touched.

### 4.4 Test apps
- `testapp-uds/` (lane W1, from the spike's app). Wireless opens on **button A, not at boot**, and `sdmc:/uds/role.txt` is read then: so a state saved in the lobby can be given to a host and a joiner. The file: first word `host` or
  `join`, then any of `quit_after=N` (host destroys its network N frames after the first client), `eject_at=N` (host ejects node 2), `flood=1` (more than 512 packets in one frame), `bad=1` (binds the same channel twice,
  which Azahar asserts on, uds:859). Host: `udsCreateNetwork` for 3 nodes with our own made-up network id. Join: scan until found, connect; when the link is lost, unbind, scan and connect again. Both send a counter every
  6 frames by broadcast, and each frame pull **until the queue is empty**. A global `g_uds` (magic, frame, role, stage, status, reason, nodes, joins, sent, per node: first and last counter, count, missing, CRC-32 of all
  bytes; layout frozen in `docs/briefs/p16-w1.md`) read by ELF symbol; a log file opened at start. No text or id from any commercial game.
- `testapp-sdopen/` (lane SD, from branch `p16-sd`): two more buttons. L: a new file in ext save data (create the ext data with our own test id at start, keep that archive open).
  R: a new file in the NAND read-write archive. **First step: does a .3dsx get 0 from both at a plain boot?** Not known [I]. If one is refused, drop that button, and that path rests on S4.

## 5. Linux: build from source, tested in CI

Wording for README (from the IP report), only once X4 is green: "Linux x86-64: built and tested in CI on Ubuntu 24.04, with software Vulkan. Other distributions and real GPUs are not tested." The
trademark line gains Linux and Ubuntu. "Build it yourself" is the only route; `fetch.sh` must say so.

### 5.1 Host C (lane L1, ~230 lines)
| Place | Change |
|---|---|
| `Makefile:6`, `:81` | a third branch before the Windows `else`: `else ifeq ($(HOST_OS),Linux)`. gcc; `-std=gnu11 -D_GNU_SOURCE -fPIC` plus the same warnings; `build/libazhost.so` from `host/*.c` and `host/plat/sha256.c`, `-shared` with a version script made by `sed` from `libazhost.exports`; `build/azhost` with `-Wl,-rpath,'$$ORIGIN'`; `-lz -lpthread -lm -ldl`; `test-host`, `test-version`, `test-savedrain`, `check` (`gcc -fanalyzer` is not required; `check` = `check-obinary` and a `-fsyntax-only` pass) |
| `host/sdcopy.c:4, :48` | `#ifdef __APPLE__` around `<copyfile.h>` and the call; Linux: `ioctl(FICLONE)`, else a read/write loop, then mode and times. Also fix the header comment :1 |
| `host/state.c:5-7, :20-27, :92` | Linux takes `host/plat/sha256.h` with the same three names. New `host/plat/sha256.{c,h}`, ~100 lines, our own code from FIPS 180-4, no library. In `plat/` so the Mac's `host/*.c` wildcard does not pick it up |
| `host/api.c:849` | `ru_maxrss` is KiB on Linux: times 1024 |
| `host/vk.c:20-22` | default `libvulkan.so.1` |
| `host/azhost_main.c:17-20` | default core `.so` |
| `tests/host/test_statemeta.c:86` | a larger buffer if gcc's format check complains [M: it did with gcc 15] |
| `.github/workflows/test.yml:28-52` | compare with the newest release tag instead of v1.0.0, and take whole-file additions out in general: for each `host/*.c` that is new since the tag, its compile line, its `mkdir`, its object on the link line. Test-program lines are left out of the comparison. Move it to `tools/check_darwin_make.sh` so it runs on the Mac without a push. **It must still fail** when a Mac flag changes |
### 5.2 Python and tests (lane L1 too, ~120 lines)
| Place | Change |
|---|---|
| `_worker.py:292-334` | **parent death without kqueue:** `os.pidfd_open(parent)` and `select.poll` in the existing watch thread; check `getppid()` once more after opening, so a parent that died in between is not missed; no pidfd (old kernel) -> poll `getppid()` every 0.5 s. Not `PR_SET_PDEATHSIG`: it fires when the *thread* that started the worker ends, and `Pool` starts workers from threads |
| `_paths.py:13, :43-49` | Linux: the bare name `libvulkan.so.1` |
| `_slots.py:44`, `live.py:63` | Linux: `$XDG_CACHE_HOME` or `~/.cache`, then `libazahar-py` |
| `tests/gate_c.py:274`, `tests/gate_f2.py:31`, `tests/python/test_threads_live.py:37`, `conftest.py:36, :91`, `test_paths.py`, `test_p12_mic_host.py:37` | `nm -D --defined-only` without the underscore; `readelf -d` for `otool`; `.so` names. The export list in `gate_f2.py` is not touched |
| `test_parent_death.py:26` | add `linux` to the systems that end mid-batch |
| `test_lazpy_profile.py` | nice 20 -> 19 on Linux; the `objdump` pattern takes one or more spaces |
| `README.md:23`, `STATUS.md:116, :218`, `docs/USING.md:490` | after X4, by the main loop |

### 5.3 Core build and CI (lane L3, ~330 lines; last, dropped first)
- `tools/build-core-linux.sh`, modelled on `build-core-win64.sh`: source from `core/PIN-nokeys` only; the same patches and stamp; gcc-12, LTO off (Azahar's own recipe [S]); its own static OpenSSL 3.6.5 with
  `PKG_CONFIG_PATH` set (without it the link fails [M]); `build.inputs`. After the link it refuses: the key data present, any NEEDED outside libstdc++, libm, libmvec, libgcc_s, libc; an RPATH; a home or
  runner path in the file (`-ffile-prefix-map`); not exactly 21 `lazpy_` names in `nm -D`.
- `tools/fetch.sh:101-105, :44, :66`: a Linux row: headers and test app as elsewhere; no MoltenVK; `--lazpy-core` and `--host` end with "no Linux file is released: run tools/build-core-linux.sh / make".
- `tools/build-files.txt`: add `tools/build-core-linux.sh` and `.github/workflows/test-linux.yml` (IP condition).
- `.github/workflows/test-linux.yml`, **started by hand only**, `permissions: contents: read`, `ubuntu-24.04`, two jobs:
  - `host` (~5 min): apt gcc, make, zlib; `fetch.sh --headers`; `make check && make && make test-version && make test-host`; pytest `-m "not slow"`; `skips_check.py --list linux`.
  - `core-live` (~70 min, limit 120): the core, then `mesa-vulkan-drivers libvulkan1`, `VK_DRIVER_FILES` = the lavapipe file found by a glob, `XDG_RUNTIME_DIR=/tmp`; `doctor` must name lavapipe or llvmpipe;
    pytest `-m slow` with `LAZ_REQUIRE_EMULATOR=1`. Build and test are **one job**, because passing the core on means uploading it, and a public artifact is a distribution. No artifact, no cache of the core. Logs only.
- New lists `tests/data/allowed-skips/linux.txt` and `linuxlive.txt`; `tools/skips_check.py` learns the two names.

**Run there:** the fast tier and the slow tier. **Skip, and why:** `test_live_windows.py`, `test_live_spawn_win.py` (Windows); `test_live_sd.py:33` (Mac clone copy); needs a devkitARM app or an older core (same names
as on the other runners); the stock-core comparisons. **Left out by name:** the depth/stencil read-back test, which fails on lavapipe on Windows too [M].
Frames are not compared with Mac or Windows hashes: another Vulkan driver.

### 5.4 Proven before any push
The Mac has `colima` and the docker tool [M: installed]. Lane L4 makes its own profile `lazpy-linux` (arm64, 2 CPU, 3 GB, 20 GB disk), runs `ubuntu:24.04`, deletes the profile at the end; the main loop enters it in
`docs/storage/in-use.tsv`. Rules:
- `colima start lazpy-linux ... --activate=false`. Without it colima switches the machine-wide docker context, and the next plain `docker` command of anyone goes to the wrong machine.
- Every command is `docker --context colima-lazpy-linux ...`, never plain `docker`. `docker context show` before the start and after the delete goes into the report; the two must be equal.
- No other profile is used, changed or stopped. Start only when no core build runs and the Mac's free memory is over 30 %.
- No core build in the container.

| Without a push | Only in CI |
|---|---|
| Linux C code compiles with gcc and no warnings; `test-host`, `test-version` | the same on x86-64 |
| fast Python tier, with parent death and slots | the core on x86-64: patches, configure, link, exports, needed libraries, time |
| if L3 is built: workflow YAML loads, every `run:` block through `shellcheck` and `bash -n` | apt package names on the runner, lavapipe, slow tier |
| Mac commands unchanged (`tools/check_darwin_make.sh`) and Windows gates | - |

**CI rounds: 3 expected, 5 at most** [I]: (1) finds package names and link problems, (2) lavapipe and skip lists, (3) green. Each is one push plus about 75 minutes, and each also starts the existing Windows job:
`test-windows.yml` runs on a push to any branch [S]. The question to Guy is asked **once**, after the Mac and PC gates of the whole phase pass (section 9). GitHub offers a hand-started workflow only when its file is on
main [I], so the branch version also has `on: push: branches: [linux-ci]`, removed at the merge. If round 5 is red, stop and report.

### 5.5 What a Linux release file would add (not in this phase; Guy's own yes)
1. The release legal audit over the file, and its answer on shipping it. 2. A build container fixed by digest, so the file can be made again. 3. `NOTICES-linux-x64` made from the link map.
4. A `fetch.sh` row with its sha256, and Linux checks in `release_check.py` and `mkrelease.sh` (100-150 lines). 5. A stated oldest glibc, tested on a second distribution. Gain: the user skips a 25-45 minute build.

## 6. Test plan

Mac under the Mac lock, then the PC under the PC lock (at most two copies there: pairs yes, the three-copy row Mac only). "Red" = the planted fault that must fail the row; planted, seen red, removed.

| # | Behaviour | Input | Tool and pass | Red |
|---|---|---|---|---|
| S1 | A restored state uses its new SD folder | `testapp-sdopen`: save in A after one write; `Emulator(dir_b, state=S)`; press B (kept archive), X (fresh archive), L (ext data), then R (NAND) | live: the app's results 0; the new files are in B; a listing with sha256 of A's whole folder is the same before and after | plain `ar &` back in `savedata_archive.h` only: L fails, B and X stay green |
| S2 | The other two ways in, with A gone | delete A; in B `load_state(S)`; then `load_raw_state` of bytes from a third copy; press B, X | live: results 0, files in B | plain `ar &` in `archive_sdmc.h:50` |
| S3 | A lazpy.4 state follows too (old-state gate) | S1's state made by the lazpy.4 core kept at `runs/p16/core-lazpy4` | live, needs `old4_core`; same pass. A refused old state is a stop for Guy | - (the code of S1) |
| S4 | No archive path was forgotten | S1 with all buttons, then **save again from B**; unpack the core stream (as `tests/p13_e2e_checks.py:411` does) | live: A's folder appears nowhere in it, except in a string with `/Azahar/load/`. Also `RebaseUserPath` compiled alone with four paths: nested folders, `D:\x\sys/Azahar/sdmc/`, no marker, its own path | one of the ten places left plain; first marker instead of the last |
| N1 | Two copies find each other, connect, exchange data | `testapp-uds` host + join, 900 frames, `step=1` | live: each `g_uds` has 100 or more of the other's counters, none missing, CRC = the one the test works out | the router drops every tenth packet |
| N2 | Equal runs are equal | (a) `Wireless.open` on **fresh** folders, twice, `step=1`; (b) both copies from the **same** state saved before A is pressed, each folder with its own `role.txt`, twice, `step=4` (needs patch 0025: each copy must read its own folder) | live: packet log with the beacon bytes, last screens, `g_uds` equal within each pair of runs | (a) skip `set_console_ids`; (b) a random address in one run |
| N3 | A client hears another client | three copies, 900 frames | live: node 3's counters arrive at node 2 (the host sends them on, uds:380-388) | the router gives a sender its own broadcast back |
| N4 | The client learns the host left, or threw it out, and can come back | `quit_after=300`; `eject_at=300` | live: within 10 frames the client reads status 3, reason 4; after the eject the host reads 1 node, then 2 again when the client has rejoined, and new counters arrive | leave the host's node in place on eject: no rejoin |
| N5 | Order and addressing | hand-made packets: broadcast, one address, unknown address, two copies in one frame | fast: exact delivery list | sort by arrival |
| N6 | One copy stops early | copy 1 exits at frame 200; then copy 1 with `bad=1` (worker dies) | live: result names copy 1 and "exited"; `HostCrashed` starts "copy 1"; copy 0 still answers `read_u32`; under 60 s | ignore the early stop |
| N7 | Saves | connected pair: `save_state`, `save_raw_state` of a member; `link.close()`; save again; and the app alone with wireless open, never in a group | live: `StateError` and no file left; then a file; then a file, as on lazpy.4 | refuse on "wireless is open" instead of "enabled" |
| N8 | Off is stock | the test app alone, wireless never enabled, on lazpy.4 and lazpy.5 | live: same log and last screen; golden runs of phases 11-13 | enabled by default |
| N9 | No internet socket | N1 in mid-run, both workers | live: Mac `lsof -a -i -p PID` empty; PC `Get-NetTCPConnection`, `Get-NetUDPEndpoint -OwningProcess` empty | open a UDP socket in `net_run` |
| N10 | Framing and limits | C: none, one, largest, cut short, wrong size, buffer too small, 8 MiB buffer full; app with `flood=1` | `make test-host`; live: `HostError` naming the frame | size read one byte short |
| N11 | Slots all or none | cap 3; one fake process holds 2 slots, a group of 2 asks, the fake lets go | fast: the group never holds just one slot while it waits, then gets both | take one by one |
| N12 | Misuse | the rows of 3.2 with a rule of their own: join with wireless open, join with a frame open, `run` on a member, a closed member, old core; `link.close()` with wireless open, then the copy runs on alone | fast with a fake; the `close` case live, at the end of N7 | `enable(NULL)` answers -2 when open |
| N13 | Download Play stays off | by hand, once, in the W2 lane's dev tree: call `Initialize` directly, then `SendPacket` | nothing in the outbox; after the guest's own call, one packet. Goes in the lane report, not kept as a test | set the flag in `Initialize` |
| N14 | A break keeps the group | connected pair at `step=4`, a break in the joiner's send function, read its memory, `link.run` on | live: `stopped` = 1; after the second run both sides are still connected and no counter is missing | drop the packets of the step that was cut by the break |
| X1 | Linux host compiles, C tests pass | container | `make check && make && make test-version && make test-host` | sha256: one constant wrong (the file is checked against the standard's own examples) |
| X2 | A Linux worker ends when its parent dies, in mid-batch | `test_parent_death.py` with its fake batch | container: gone within 2 s | remove the watch |
| X3 | Fast tier, and the Mac build unchanged | container; Mac | all pass, skips on the list; `tools/check_darwin_make.sh` | change `-O2` in the Mac block |
| X4 | Linux live (only with L3 and Guy's yes) | `test-linux.yml` | `doctor` names lavapipe; slow tier green with the released test app; exports 21. No socket claim: wireless needs the devkitARM app, so it never opens there | - |

New files: `test_p16_state_paths_live.py`, `test_p16_rebase_path.py` (fast), `test_p16_wireless_live.py`, `test_p16_wireless.py` (fast), `test_p16_slots.py` (fast). **In the same change:** `uds_app sdopen_app old4_core` in `LAZ_OPTIONAL_INPUTS` of
`test-windows-live.yml:80` and `macos-live.yml:52`, one line per live file in `winlive.txt` (and `fast.txt`, `w7.txt` where the fast tier shows them; `linuxlive.txt` only with L3), and the names in `CORE_FIXTURES` (`conftest.py:29`).
The lobby state of N2 and the state of S1 go into the save-state library with their recipe.

**Size.** One input per code path. S1 covers three separate classes with one state; S2 the two other entry points; S4 looks at the result, so it can find a place nobody listed. Wireless: N1 is the common path; N3 is there
only because sending on between clients is other code; `step=4` appears once in N2 and once in N14. Left out as overkill: 4 to 8 copies, every `step`, every node limit, a kept N13, `ArgumentError` rows that repeat each other,
Windows rows that repeat Mac ones beyond N1, N2, N6, N9, S1, S3. Edge-heavy? Only N10 and N12, both cheap. Too narrow? Yes in one way: one app, ours, which is polite;
real apps use more of the service (data on several channels, spectators, the attribute call), and no row touches them. USING says so.

## 7. Lanes

Sonnet lanes in worktrees `.claude/worktrees/p16-<lane>`, rules as in part A: `vendor` and `dl` linked from the main checkout, never `git stash`, never push, under ~100 calls, report to `/tmp/libazahar-py-p16-<lane>-report.md`.
Every lane runs pytest as `/usr/local/bin/python3 -m pytest`; the default `python3` has none.
Hours are agent time from like lanes in `docs/hours.tsv` (test app 0.25-0.65, core patch 0.46-1.27, host 2.52 for a big one, Python 0.25-0.55, PC proof 0.42-0.52).

| Lane | Job | Wave | Waits for | Emulator | Hours |
|---|---|---|---|---|---|
| SD | trim `p16-sd`, app buttons, patch 0025, S1-S4, USING lines. Brief `docs/briefs/p16-sd2.md` | 1 | dev core free of the spike's patch | Mac | 0.6 |
| W1 | `testapp-uds/` from the spike's app. Brief `docs/briefs/p16-w1.md` | 1 | - | Mac, short | 0.4 |
| L1 | Linux host C, Makefile branch, `check_darwin_make.sh`, Python and tests. Brief `docs/briefs/p16-l1.md` | 1 | - | no | 1.0 |
| W2 | patch 0023, N13 once, N1, N3 and N4 by hand with a script. Brief `docs/briefs/p16-w2.md` | 2 | SD (same tree), W1 | Mac | 1.0 |
| W3 | host `net.c`, save refusal, N10's C half. Brief `docs/briefs/p16-w3.md` | 2 | lane H merged | fake core | 0.6 |
| L4 | container: X1-X3, fixes to L1. Brief `docs/briefs/p16-l4.md` | 2 | L1 merged | no | 0.4 |
| W5a | everything below `Wireless`: router, slots, `net_run`, console ids, refusals, errors; N5, N11. Brief `docs/briefs/p16-w5a.md` | 3 | P, W2, W3 merged, the rehearsal tree | Mac, short | 0.5 |
| W5b | `wireless.py` and the live N rows on the Mac. Brief `docs/briefs/p16-w5b.md` | 3 | W5a merged | Mac | 0.7 |
| W6 | USING section "Local wireless", STATUS; PC rows N1, N2, N6, N9, S1, S3 | 4 | step B, W5 | PC | 0.6 |
| **Sum** | | | | | **5.8** (range 5-9) |
| L3 | core script, workflow, fetch, skip lists; dropped first | last | L4 | no | 0.6 |
| L5 | CI rounds: read, fix; dropped first | last | L3, **Guy's yes to push** | CI | 0.3 per round |

Main loop: merges and wiring ~1.0 h, step B as in part A. Review: together with part A's (R). Fixes ~0.4 h.

**Lock and waiting.** The Mac lock is shared by C1, C2, P, QL and here SD, W1, W2, W5. Core builds are the long holders: 1 to 17 minutes for an incremental one, 27 for a full one [M]. Take the lock per run.
Expect about 1.5 h of waiting for part B, most of it in SD and W2 against C1 and C2 [I]. L1, L4 and W3 never need it. SD and W2 batch their edits: one build for the patch and one per set of reds that sit in the core.

**Dev cores.** SD, then W2, own `runs/p9/devcore-mac`, now that the main loop has taken the spike's patch out of the source (the library built there is the spike's until SD's first build). C1, then C2, own `runs/p16/devcore-a`. Nobody touches the other's.
Patches apply in name order, so 0023 goes on before 0025; they share no file. W2 keeps 0021 and 0022 out of its tree. W5 needs both parts' exports in one core, so before W5 the main loop applies 0021, 0022, 0023, 0025 in one tree and raises the checked-in lists to 21: the rehearsal of step B's freeze.

**Shared files**
| File | Order |
|---|---|
| `emulator.py`, `_host.py`, `_abi.py`, `errors.py` | P, then W5a (W5b only the group's own hook). SD and L1 do not touch them |
| `_worker.py` | L1 (the parent watch and `MID_BATCH_OK` only, any time), P, then W5 |
| `_slots.py`, `live.py` | L1 (the cache folder lines only); then W5 for `_slots.py`, QL for `live.py` |
| `azhost.h`, `run.c`, `core.c`, `libazhost.exports` | H, then W3 |
| `state.c` | L1 touches the SHA-256 names (:5-27) only; then H, W3 |
| `Makefile` | L1 (new branch), then H and W3 add their file to the lists that name files: Mac `TEST_SRC`, `WIN_TEST_SRC`, Linux |
| `conftest.py`, `__init__.py`, skip lists, live workflows, `CORE_FIXTURES`, `Makefile` app targets | lanes hand over the lines; the main loop wires them. L1 edits `conftest.py:36, :91` itself |
| export lists | main loop, once, 12 -> 21 |
| `docs/USING.md` | SD lines, then part A's, then W6 |

**Merge order with part A:** N, G, W1, L1 -> C1 -> H -> SD -> C2 -> W3 -> P -> W2 -> L4 -> QL -> rehearsal tree -> W5a -> W5b -> **step B** -> E, W6 -> R -> F -> (L3, ask Guy about CI, L5).
W5 waits for P, W2, W3 and the rehearsal tree, not for QL: if QL is late, W5 goes first.

**What step B waits for from here:** 0025 and 0023 merged and W5's live rows green on the rehearsal core. If 0023 is the late one, cut as said in section 3. Linux never holds up step B: it has no patch.
Before building, step B also keeps the Windows lazpy.4 core beside the Mac one in `runs/p16/core-lazpy4`, for S3 and T15 on the PC.

**Gates.** SD: patch 0025 applies on a clean tree 0000-0020 with fuzz 0; dev build; S1-S4; `tests/gate_f2.py --only keyblob,symbols` (12 names). W2: the same for 0023 on top of 0025, with
`--extra-names lazpy_net_enable,lazpy_net_take,lazpy_net_put,lazpy_net_state`; N1 and N4 by script; a lazpy.4 state loads. W3, L1: `make check && make && make test-version && make test-host`, and
`make win64` where the cross compiler is there. L1, W5: `nice -n 10 /usr/local/bin/python3 -m pytest -q -m "not slow"`; W5 then the live files with `LAZ_REQUIRE_EMULATOR=1 LAZ_CORE=<rehearsal core>`.
L4: the four commands of X1, the fast tier, `check_darwin_make.sh`. W6: the PC rows and `docs_check.py`. L3: `shellcheck`, `sh -n`, `skips_check.py`.

## 8. Risks

| Risk | Sign | Answer |
|---|---|---|
| Two copies from one state share a console id, and an app (or Azahar) minds | N2 (b) does not connect | USING: start link tests from fresh folders, or give each copy its own state; the address is ours either way |
| `Wireless.open` boots a fresh folder twice and something of the first boot stays behind | N2 (a) differs outside the beacon | fill the SD folder again before the second boot (empty it only if it was empty at the start); compare the folders |
| Three copies or a rejoin behave otherwise than the source reads | N3, N4 by hand in W2, before any Python is written | W2 reports; the row is cut from the gate only with a ruling |
| Our reading of "the host left" is not what a console does | an app behaves otherwise on hardware | USING lists it as unproven; it is on only when wireless is enabled |
| Two copies in step are slow on the PC or Mac | frames per second in N1 (the spike: 0.5 to 0.7 of one copy alone) | say the number in USING, from a busy screen; `step` is the lever |
| Ext data or NAND closed to a .3dsx | the first boot of lane SD | drop that button; S4 still reads the path from the state |
| The container starves the Mac | free memory under 30 % | wait; L4 blocks nothing |
| CI needs more than 5 rounds | red after round 5 | stop; README stays "not supported" |
| Patches 0021-0025 clash in `CMakeLists.txt` and the `.def` | the rehearsal before W5 | re-made by one person, as part A plans |

## 9. For Guy
1. **Only Guy, asked once, after Mac and PC are green and only if L3 is built:** may we push to a branch `linux-ci`, up to 5 times? Each push also starts the existing Windows test job. Without it Linux stays
   "builds locally".
2. A Linux release file: not planned. Say so only if you want it (section 5.5).
Choices made here that are cheap to flip: load-only SD fix (home path stays in states); `step=1`; saves refused inside a group only; no group states; no CLI or live form for wireless.

## 10. What stays unproven
Real radio and any real console. Any app but ours. Spectators, passwords, more than three copies. Wireless in a live session. Mod folders after a restore. Linux on real graphics cards, other distributions, arm64 beyond the
host tests in the container, speed; and that no internet socket opens on Linux. The Windows build of 0023 and 0025 until step B, and in GitHub's own build until a push.
