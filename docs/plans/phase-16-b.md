# Phase 16 plan, part B: local wireless, Linux from source, and saved states that find their own SD folder

Written 2026-12-22 by the part B planner. Nothing was built or run on an emulator for this plan. It sits inside the frame of
`docs/plans/phase-16-a.md` section 0. Marks: **[M]** measured, **[S]** read in source, **[I]** inference.
AZ = `dl/azahar-src/build-src/azahar-unified-source-2126.2/src`, patches 0000-0020 applied. `uds:N` = AZ `core/hle/service/nwm/nwm_uds.cpp:N`.
Lines move: every lane finds its anchors again first. The conditions of `docs/reviews/p16-ip-report.md` bind every lane.
The wireless spike is still running (no report at 11:20), so section 3 has a branch for each outcome.

## 0. Slots used, and two points for part A

| Slot | Used for |
|---|---|
| Patch 0023-lazpy-net | wireless (section 4.1) |
| Patch 0024-lazpy-linux | **empty**. All patches apply on Linux with 0 rejects and the core built there [M, `p16-lin-report.md`]. The number stays free for what CI may show |
| Patch 0025-lazpy-state-paths | the SD fix (section 2) |
| Core exports | 4: `lazpy_net_enable`, `lazpy_net_take`, `lazpy_net_put`, `lazpy_net_state`. With part A: 12 + 5 + 4 = **21** |
| Host ABI 11 | 5 calls `azh_net_*` (section 4.2). No new struct, no field in `azh_result` or `azh_batch` |
| Live protocol 8 | no `wireless` key: a live session has no such argument. One new optional key `drop_wireless` on `save_state` |
| Test apps | `testapp-uds/`, `testapp-sdopen/`; optional input names `uds_app`, `sdopen_app` |

I accept the frame. Four facts part A's lanes need:
1. **`AZH_MAX_FIELDS` is full.** `host/azhost.h:68` says 192 and `field_rows` in `host/api.c:53` has exactly 192 rows [S]. `frame_open` is row 193 and trips
   the `_Static_assert` (`api.c:248`). Lane H raises it to 256 and `python/libazahar/_abi.py` (:96, :187, :269) with it.
2. **`tools/build-core-win64.sh:182` demands exactly 12 `lazpy_` exports** [S]. Not in part A's export list. C2 makes it 17, lane W2 21.
3. **The Makefile check in `test.yml:28-52` is already red on main** [M: its commands run by hand today]. It compares with v1.0.0 and allows only `audio.c`;
   `dbg.c`, `mic.c`, `mic_cb.c`, `rawstate.c` and the `test-savedrain` lines came later. Nobody saw it because the workflow runs by hand only. Lane L1 fixes it
   (section 5.1). Until then nobody should read it as caused by `guestdev.c` or `net.c`.
4. **T18 ("the state holds not the home folder") fails for a reason that has nothing to do with tags.** Every state already holds the workdir's absolute path in its
   archive strings [M for SD], inside a compressed file, so a plain `strings` would pass without proving anything. T18 should unpack the state and look for the tag's file name only.

## 1. Exit gate of part B

1. SD: a state made in folder A and restored in folder B reads and writes only B (S1, S2). States of lazpy.3 and .4 too (S3).
2. Two copies of our test app find each other, connect and exchange 100 counters; two equal runs give the same log, screens and app memory (N1, N2).
3. Three copies: a message from one client reaches the other (N3).
4. When the host leaves, the client is told (N4). One copy that stops early is named, and nothing hangs (N6).
5. A copy with wireless open is not saved by accident (N7). Wireless off is the behaviour of lazpy.4 (N8).
6. No worker holds an internet socket: Mac and PC (N9); Linux in CI (X4).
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

So the answer to "0025 changes a serialize": it changes what is done with twelve strings **after** they are read. What is written, and its type, stays the same, so states load in both directions.
To flip later for privacy: add the placeholder on save, about 5 lines, and accept the second row.

### 2.2 The patch (~45 lines)
- AZ `common/file_util.h` beside `struct Path` (:78-104), `file_util.cpp` after `SerializePath` (:1058):
  - `std::string RebaseUserPath(const std::string& in, const std::string& user_dir)`: find the **last** `/Azahar/sdmc/` or `/Azahar/nand/`; none -> return `in`; else return
    `user_dir` + the part from `sdmc/` or `nand/` on. Pure, no file access.
  - `struct UserPath`, a copy of `Path`'s shape: save writes the string raw; load reads it, then `str = RebaseUserPath(str, GetUserPath(UserPath::UserDir))`. `UserPath` is already an enum
    there, so call it `RebasedPath`.
- Replace `ar & X` by `ar & FileUtil::RebasedPath::make(X)` at these places [S]: `archive_sdmc.h:50, :82`; `archive_sdmcwriteonly.h:68`; `archive_nand.h:53, :106`; `savedata_archive.h:46`;
  `archive_systemsavedata.h:59`; `archive_source_sd_savedata.h:54`; `archive_extsavedata.h:90`; `layered_fs.h:145-146` (before its `Load()`); `hle/service/plgldr/plgldr.cpp:74`.
- A load/mods folder (`/Azahar/load/`) is left alone on purpose: it is not part of a snapshot, so mapping it would lose the mod.
- Inside `namespace FileSys` the name `Path` is another type: write `FileUtil::` in full.

### 2.3 The questions about order, nesting and separators
- **`SerializePath` order** [S]: ROM file, user dir, SDMC, NAND. SDMC and NAND lie inside the user dir, so the user dir always matches first and the last two never match. Safe.
  `StringReplace` changes the first match only; an absolute path starts with the user dir, so that is the right one. We do not depend on any of it now.
- **One workdir inside another**: the last marker is the right one, because everything after it is our own numeric folder names (`Nintendo 3DS/...`, `extdata/...`), never text from the guest [S].
  There is deliberately no "already starts with our folder" shortcut: with A = `/x/a` and B inside A's SD folder that test would say "already ours" and be wrong.
- **Windows**: `DIR_SEP` is `/` on every platform, and the user dir is the save folder plus `/Azahar/` (AZ `common/common_paths.h:12`, `citra_libretro/core_settings.cpp:1209-1218`) [S]. So the
  marker has forward slashes in a Windows state too, whatever stands before it.
- **NAND**: after the fix a restored copy uses its own NAND. That is what USING already claims (`docs/USING.md:530`).

### 2.4 The lane's Python warning: dropped
Branch `p16-sd` keeps `testapp-sdopen/` only. Out go `_write_sd_home`, `_check_sd_home`, the `.sdhome` file, `test_sd_home.py` and its USING paragraph: the file would put the
user's home path in plain text beside every shared state, and with lazpy.5 there is nothing left to warn about. USING gets three lines instead: "Cores up to lazpy.4: restore in the same
workdir path, or new files go to the folder the state was made in. From lazpy.5 a state follows the new workdir, older states included. A state file holds the full path of its workdir."
So `emulator.py` is **not** touched by this lane, and nothing in part A waits for it.

## 3. Wireless: what ships

| # | Piece of the design | Verdict |
|---|---|---|
| 1-5 | test app, core patch, host, router, group | ship |
| 6 | full UDS state, group save | **leave out**. It changes serialized types (the frame forbids it), needs about ten more fields including events and queued packets, and `load` must rebuild timers. A refusal is honest and 15 lines |
| 7 | client learns that the host left or ejected it | **ship**, ~30 lines in 0023. Every link session ends this way, so without it every client test ends in a wait. It is in the same file and the same single rebuild |
| 8 | gate, socket proof, docs | ship |

**Spike outcomes**
| Outcome | Plan |
|---|---|
| Pass at N=1 and N=4 | as written here |
| N=1 passes, N=4 does not | the same, but no `step` argument; USING gives the speed at 1 |
| Delivery at the edge fails, the VBlank queue passes | `lazpy_net_put` puts into a queue in `lazpy_net.cpp`; the VBlank hook that already runs our input code (patch 0012) hands it on. Host and Python stay the same. One more frame of delay. +0.4 h in W2 |
| Both fail | 0023 shrinks to `lazpy_net_state` and the save refusal (~25 lines, 0.3 h). W1, W3-W5 are dropped, item 1620 goes back to planning. Never the socket route: it cannot repeat |

**What could be left out of lazpy.5** if the rebuild would have to wait: first piece 7, then all of 0023 but the save refusal. 0025 is small and stays.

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
- `Wireless.open(app, workdirs, *, each=None, step=1, **emulator_kwargs)` takes all slots at once, boots all copies, joins them, closes them at the end.
- `Wireless(copies, *, step=1)` joins 2 to 8 open copies. `close()` lets them go; it does not close them.
- `run(frames, *, inputs=None, shots=None, timeout=None)`; keys are the copies; frames count from 1 in this call, as in `Emulator.run`.
- **One step:** every copy runs `step` frames at the same time, each in its worker; wait for all; sort the packets by (frame, copy, order sent); a broadcast goes to all but
  the sender, the rest to the matching address; hand them in. The next step starts with them there.
- Reading memory, `screens()`, `audio` of a single member and so on between two `link.run` calls work as before, as long as they run no frames.
- `step` 1 to 30, default 1. A bigger step is faster and slower to answer: a packet arrives at the end of the step it was sent in. Connecting takes four one-way trips against a limit of about
  299 frames [S]; hence 30.
- **Addresses:** copy i gets `02:4C:5A:00:00:(i+1)`, a locally administered address, made by us, never a console's. It is set in the core at join, not in `mac.txt`. Reason: the console address
  is inside a state [S cfg.cpp:48], so two copies started from the same lobby state would have the same one, and the host copy silently refuses a duplicate [S uds:474].
- No CLI, no live session and no `Pool` form in this phase.

### 3.2 Misuse
| Mistake | Result |
|---|---|
| Core older than lazpy.5 or the stock core | `NeedsLazpyCore`, at join, before anything changes |
| Fewer than 2 or more than 8 copies, one copy twice, a closed copy, a copy already in a group, `step` outside 1..30 | `ArgumentError` naming the copy |
| Copies on different core versions | `ArgumentError` |
| The app already has wireless open at the join | `StateError` "copy 1 already has local wireless open: join before the app opens it" |
| A copy stopped inside a frame | `StateError` "a frame is open: run on first" |
| `a.run()`, `load_state`, `load_raw_state`, `reset`, `step_*` on a member | `StateError` "this copy is in a Wireless group: use link.run, or link.close() first" |
| `inputs` or `shots` for something that is not a member, a frame out of range | `ArgumentError` before the first step |
| Saving a copy whose app has wireless open, **in a group or not** | `StateError` "the app has local wireless open and a state cannot hold it. Save before the app opens it, or pass drop_wireless=True" |
| More than 512 packets or 1 MiB sent in one frame | `HostError` "wireless: copy 0 sent more than 512 packets in frame N"; the group ends. Never a silent drop |
| A guest exits, faults, or hits a break | the others finish the step, packets sent so far are delivered, `run` returns with `stopped_by` and `stopped` (copy index), `frames` = whole steps done. The group is then finished: another `run` is `StateError`; make a new group to go on |
| A guest passes bad arguments that Azahar asserts on (one node in a network, two binds on a channel, a wrong shared memory size) | that worker dies. The others finish the step, then the caller gets the usual `HostCrashed` with the tail of `host.log`, its text starting "copy 1 (dir_b), step from frame 121: ". The others stay open |
| Two scripts each wait for the other's slot | cannot happen with `Wireless.open` (all or none, then back off). With copies opened one by one it can; USING says so |
| Loading an old state made while wireless was open | cannot be detected: the app believes it is open, the service is closed. Same as today; USING says so |

`drop_wireless=True` exists because an app may open wireless at its start and never use it; today such a save works well enough, and a refusal with no way round would be a step back.
It is on `save_state`, `save_raw_state` and `live save-state --drop-wireless`.

### 3.3 The open points of the design, settled
- **Exports on Windows:** the `.def` is made from `libretro.osx.def` by `sed` (`tools/build-core-win64.sh:181`) [S]. Add the names there once and raise the count on :182. Linux exports by default visibility
  (AZ `CMakeLists.txt:362-364`) [S]; X4 checks with `nm -D`.
- **Download Play gate:** that service calls `NWM_UDS::Initialize` straight, the guest arrives through the two IPC handlers `InitializeWithVersion` and `InitializeDeprecated` (uds:733-775) [S]. A flag
  `guest_session` goes true at the end of those two only, and false in `Initialize` (uds:694), `ShutdownHLE` (uds:599) and the constructor. While it is false, nothing is queued and nothing is taken in.
- **Outbox limit:** see the misuse row. The core keeps a "too much" mark until the host reads it; the host ends the batch in that frame.
- **The USING sentence:** "No network socket is opened for it: packets move between the copies through your Python process." The worker's own pipe is a local socket pair on the Mac and Linux, so the
  proof counts internet sockets (IPv4, IPv6) only. The opus review of both parts must confirm the sentence, as the IP report asks.
- USING also says: a pass proves the app's logic, not real radio. Gaps: the network password is not checked; a full network makes the client time out; spectators cannot be ejected; the
  network attribute call does nothing; scanning while connected is missing; `SendTo` always reports success; the receive queue has no limit [S]. No use of the other feature names on the IP report's list.
- Beacon keys stay zero, data frames stay unencrypted, as Azahar has them. No comment about the real key in our files.

## 4. Changes by layer

### 4.1 Core patch 0023-lazpy-net (lane W2, ~230 lines, most in a new file)
- New `citra_libretro/lazpy_net.{h,cpp}` (GPLv2+ header as in `lazpy_debug.cpp`):
  - state: `enabled`, `mac[6]`, `guest_session`, outbox (vector plus byte count, own mutex), `overflow`. `Reset()` clears all but `enabled` and `mac`.
  - `int lazpy_net_enable(const uint8_t* mac)`: NULL = off. Sets the address, also in the shared page as uds:1732 does. 0, -1 not running, -2 wireless is open.
  - `int lazpy_net_take(uint8_t* buf, uint32_t cap, uint32_t* len)`: 0; -3 buffer too small (nothing lost); -4 overflow since the last take.
  - `int lazpy_net_put(const uint8_t* buf, uint32_t len)`: 0 taken; 1 nobody listening; -3 bad packet. Calls `OnWifiPacketReceived`.
  - `int lazpy_net_state(uint32_t out[4])`: open by anyone, open by the guest, connection status, node id.
  - Packet bytes: `u32 size, u8 type, u8 channel, u8 src[6], u8 dst[6], u16 zero`, then the data; little-endian. Same layout in the host and Python.
  - `take` and `put` are called only between two `retro_run` calls on the thread that runs the core, never from inside `SendPacket`: the connect call sends before it has made its wake event (uds:1398-1413) [S].
- `nwm_uds.cpp`:
  - `SendPacket` (:81): when enabled, fill the sender address, queue if `guest_session`, return. Else the old body.
  - `GetMacAddress` (:1644): when enabled, our address. The guest flag as in 3.3.
  - `HandleDeauthenticationFrame` (:499): when enabled and we are a client or spectator and the sender is `network_info.host_mac_address` (set at uds:280): status `NotConnected`, reason `ConnectionLost`,
    keep the node id, signal the status event and every bind event, clear `channel_data`; model `DisconnectNetworkHLE` (:1448-1484). A second frame finds "not connected" and is ignored.
  - `DestroyNetworkHLE` (:1111): when enabled, send one broadcast deauthentication before the status is cleared (`EjectClientHLE` :1065 shows the packet). `EjectClient` already sends.
  - This follows libctru's documented meaning of these states, not a capture from a console [I].
- `nwm_uds.h`: a public `LazpyReceive(packet)` and `LazpyIsOpen()` (reads `initialized`, :580).
- **No `serialize` is touched.** `CMakeLists.txt`, `libretro.osx.def`, "Modified by libazahar-py" notices.
- **Export lists (21 names):** `tests/gate_f2.py:255`, `tools/release_check.py:73`, `.github/workflows/core-win64.yml:280`, `tools/build-core-win64.sh:182` (count and text), `core/README.md`
  (rows 0023 and 0025), `docs/map/runners.md`. After part A's C2.

### 4.2 Host, ABI 11 (lane W3, after lane H)
```c
int azh_net_enable(const uint8_t *mac);                    /* 6 bytes, NULL = off; after boot */
int azh_net_put(const uint8_t *buf, int32_t len);          /* any number of packets, before azh_run */
int azh_net_take(uint8_t *buf, int32_t cap, int32_t *len); /* what the last batch sent: i32 frame, then the packet */
int azh_net_state(int32_t out[4]);
int azh_net_drop_ok(int32_t on);                           /* 1: the next save may lose an open wireless session */
```
- New `host/net.c` (~170 lines): binds the 4 exports like `azh__dbg_bind` (none 0, all 1, some -1 -> `AZH_E_CORE` in `host/core.c:112`), the call gate of `guestdev.c`, framing checks, a buffer of 8 MiB per batch.
- `host/run.c` `run_frames` (:429), after `azh__fault_poll()`: `if (rc == AZH_OK && done) rc = azh__net_after_frame(i)`; a no-op when not enabled. An overflow ends the batch there.
- `host/state.c` slot save and raw save: refuse with `AZH_E_ORDER` when `out[0]` is 1 and `drop_ok` is 0, checked before the drain and again after it (the drain may run frames);
  after the drain the unfinished file is removed. On an older core nothing changes.
- `libazhost.exports` (+5), `Makefile` `TEST_SRC` and `WIN_TEST_SRC` (`host/net.c`), `docs/HOST-API.md`, new `tests/host/test_net.c`. The framing functions are pure and sit apart from the bindings so they link into `test-host`.

### 4.3 Python (lanes W4, W5)
| File | Change | Lane |
|---|---|---|
| new `_net_router.py` | parse and build packets, sort, route, addresses. Pure, no emulator | W4 |
| new `wireless.py` | `Wireless`, `WirelessResult`; one thread per copy; splits inputs and shots by step; early stop; exceptions with the copy named | W5 |
| `_slots.py` | `acquire_many(n, timeout)`: one `_try_round` pass (:150, :135 on Windows) per slot; if fewer than n, release all, wait a random 0.2-1 s, retry. `n` above `cap()` -> `ArgumentError` at once | W5 |
| `_client.py:144`, `emulator.py:269` | an internal argument for a slot already held; the client releases it as its own | W5 |
| `_worker.py:72 _op_run` | one new op `net_run`: put, `azh_run`, take, in one round trip (a round trip costs ~0.11 ms [M]) | W5 |
| `_host.py`, `_abi.py` | 5 signatures | W5 |
| `emulator.py` | `drop_wireless=` on the two saves (:832, :852); a member flag that makes `run`, loads, `reset` and steps refuse | W5 |
| `_live_holder.py:1032`, `live.py:745, :1118` | pass `drop_wireless` through; the refusal is an ordinary error reply | W5, after LV |
| `__init__.py` | exports | main loop |

### 4.4 Test apps
- `testapp-uds/` (lane W1, starting from the spike's app): `sdmc:/uds/role.txt` = `host` or `join`, plus `quit_after=N`, `eject_at=N`, `flood=1`, `bad=1`. Host: `udsCreateNetwork` for 3 nodes with our own made-up network id.
  Join: scan until found, connect. Both send a counter every 6 frames by broadcast and read all. A global `g_uds` (magic, frame, status, reason, sent, per node: last counter, count, CRC-32 of all bytes)
  read by ELF symbol; a log file opened at start. No text or id from any commercial game.
- `testapp-sdopen/` (lane SD, from branch `p16-sd`): two more buttons. L: a new file in ext save data (create the ext data with our own test id at start, keep that archive open).
  R: a new file in the NAND read-write archive. **First step: does a .3dsx get 0 from both at a plain boot?** Not known [I]. If one is refused, drop that button, and that path rests on the source check S4.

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

### 5.2 Python and tests (lane L2, ~120 lines)
| Place | Change |
|---|---|
| `_worker.py:292-334` | **parent death without kqueue:** `os.pidfd_open(parent)` and `select.poll` in the existing watch thread; check `getppid()` once more after opening, so a parent that died in between is not missed; no pidfd (old kernel) -> poll `getppid()` every 0.5 s. Not `PR_SET_PDEATHSIG`: it fires when the *thread* that started the worker ends, and `Pool` starts workers from threads |
| `_paths.py:13, :43-49` | Linux: the bare name `libvulkan.so.1` |
| `_slots.py:44`, `live.py:63` | Linux: `$XDG_CACHE_HOME` or `~/.cache`, then `libazahar-py` |
| `tests/gate_c.py:274`, `tests/gate_f2.py:31`, `tests/python/test_threads_live.py:37`, `conftest.py:36, :91`, `test_paths.py`, `test_p12_mic_host.py:37` | `nm -D --defined-only` without the underscore; `readelf -d` for `otool`; `.so` names |
| `test_parent_death.py:26` | add `linux` to the systems that end mid-batch |
| `test_lazpy_profile.py` | nice 20 -> 19 on Linux; the `objdump` pattern takes one or more spaces |
| `README.md:23`, `STATUS.md:116, :218`, `docs/USING.md:490` | after X4, by the main loop |

### 5.3 Core build and CI (lane L3, ~330 lines)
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
The Linux report says there is no Linux machine. The Mac does have `colima` and the docker tool [M: installed]. Two running profiles belong to other projects: never used, changed or stopped.
Lane L4 makes its own profile `lazpy-linux` (arm64, 2 CPU, 3 GB, 20 GB disk), runs `ubuntu:24.04`, deletes the profile at the end, and enters it in `docs/storage/in-use.tsv`. Start it only when no core build runs and the
Mac's free memory is over 30 % (34 % at 11:25 [M]).

| Without a push | Only in CI |
|---|---|
| Linux C code compiles with gcc and no warnings; `test-host`, `test-version` | the same on x86-64 |
| fast Python tier, with parent death and slots | the core on x86-64: link, exports, needed libraries |
| `build-core-linux.sh` up to "patches applied, OpenSSL built, cmake configured" | the whole build and its time |
| workflow file: YAML loads, every `run:` block through `shellcheck` and `bash -n`; the `host` job's commands run by hand in the container | apt package names on the runner, lavapipe, slow tier |
| Mac commands unchanged (`tools/check_darwin_make.sh`) and Windows gates | - |

Building the core in the container (arm64, needs ~6 GB and about an hour) is **optional**: do it only if the Mac is free. It would save about one CI round.

**CI rounds: 3 expected, 5 at most** [I]: (1) finds package names and link problems, (2) lavapipe and skip lists, (3) green. Each is one push plus about 75 minutes. The question to Guy is asked **once**, after the Mac and PC gates
of the whole phase pass: "may I push to a branch `linux-ci` up to 5 times until it is green?" GitHub offers a hand-started workflow only when its file is on main [I], so the branch version also has
`on: push: branches: [linux-ci]`, removed at the merge. If round 5 is red, stop and report.

### 5.5 What a Linux release file would add (not in this phase; Guy's own yes)
1. The release legal audit over the file, and its answer on shipping it. 2. A build container fixed by digest, so the file can be made again. 3. `NOTICES-linux-x64` made from the link map.
4. A `fetch.sh` row with its sha256, and Linux checks in `release_check.py` and `mkrelease.sh` (100-150 lines). 5. A stated oldest glibc, tested on a second distribution. Gain: the user skips a 25-45 minute build.

## 6. Test plan

Mac under the Mac lock, then the PC under the PC lock (at most two copies there: pairs yes, the three-copy row Mac only). "Red" = the planted fault that must fail the row; planted, seen red, removed.

| # | Behaviour | Input | Tool and pass | Red |
|---|---|---|---|---|
| S1 | A restored state uses its new SD folder | `testapp-sdopen`: save in A after one write; `Emulator(dir_b, state=S)`; press B (kept archive), X (fresh archive), L (ext data) | live: the app's results 0; the new files are in B; a listing with sha256 of A's whole folder is the same before and after | plain `ar &` back in `savedata_archive.h` only: L fails, B and X stay green |
| S2 | The other two ways in, with A gone | delete A; in B `load_state(S)`; then `load_raw_state` of bytes from a third copy; press B, X, and R for NAND | live: results 0, files in B | plain `ar &` in `archive_sdmc.h:50` |
| S3 | A lazpy.4 state follows too | S1's state made by the lazpy.4 core kept at `runs/p16/core-lazpy4` | live, needs `old4_core`; same pass | - (the code of S1) |
| S4 | No archive path was forgotten | the patched tree | a check in `tests/gate_f2.py`: no plain `ar &` left at the twelve places of 2.2; and `RebaseUserPath` compiled alone with four paths: nested folders, `D:\x\sys/Azahar/sdmc/`, no marker, its own path | first marker instead of the last |
| N1 | Two copies find each other, connect, exchange data | `testapp-uds` host + join, 900 frames, `step=1` | live: each `g_uds` has 100 or more of the other's counters, none missing, CRC = the one the test works out | the router drops every tenth packet |
| N2 | Equal runs are equal, also from one shared state | N1 twice, both copies started from the **same** state saved before wireless opens; once more twice at `step=4` | live: packet log, last screens, `g_uds` equal within each pair of runs | a random address in one run |
| N3 | A client hears another client | three copies, 900 frames | live: node 3's counters arrive at node 2 (the host sends them on, uds:380-388) | the router gives a sender its own broadcast back |
| N4 | The client learns the host left, or threw it out | `quit_after=300`; `eject_at=300` | live: within 10 frames the client reads status 3, reason 4 | ignore the frame again |
| N5 | Order and addressing | hand-made packets: broadcast, one address, unknown address, two copies in one frame | fast: exact delivery list | sort by arrival |
| N6 | One copy stops early | copy 1 exits at frame 200; then copy 1 with `bad=1` (worker dies) | live: result names copy 1 and "exited"; `HostCrashed` starts "copy 1"; copy 0 still answers `read_u32`; under 60 s | ignore the early stop |
| N7 | No accidental save | `save_state`, `save_raw_state`, `live save-state` with wireless open and no group; then with `drop_wireless` | live: `StateError`, no file left; then a file | the check only inside a group |
| N8 | Off is stock | the test app alone, wireless never enabled, on lazpy.4 and lazpy.5 | live: same log and last screen; golden runs of phases 11-13 | enabled by default |
| N9 | No internet socket | N1 in mid-run, both workers | live: Mac `lsof -a -i -p PID` empty; PC `Get-NetTCPConnection`, `Get-NetUDPEndpoint -OwningProcess` empty | open a UDP socket in `net_run` |
| N10 | Framing and limit | C: none, one, largest, cut short, wrong size, buffer too small; app with `flood=1` | `make test-host`; live: `HostError` naming the frame | size read one byte short |
| N11 | Slots all or none | cap 3, two groups of 2 opened at once by two processes with a fake worker | fast: both finish; never both holding one | take one by one |
| N12 | Misuse | each row of 3.2 a fake can show | fast: the named error, nothing changed | - |
| N13 | Download Play stays off | a C++ check in the W2 lane's dev tree: call `Initialize` directly, then `SendPacket` | nothing in the outbox; after the guest's own call, one packet | set the flag in `Initialize` |
| X1 | Linux host compiles, C tests pass | container | `make check && make && make test-version && make test-host` | sha256: one constant wrong (the file is checked against the standard's own examples) |
| X2 | A Linux worker ends when its parent dies, in mid-batch | `test_parent_death.py` with its fake batch | container: gone within 2 s | remove the watch |
| X3 | Fast tier, and the Mac build unchanged | container; Mac | all pass, skips on the list; `tools/check_darwin_make.sh` | change `-O2` in the Mac block |
| X4 | Linux live | `test-linux.yml` | `doctor` names lavapipe; slow tier green; exports 21; the N9 row by `/proc/PID/net` (these need the devkitARM app: in CI the row uses the released test app and one worker) | - |

New files: `test_p16_state_paths_live.py`, `test_p16_wireless_live.py`, `test_p16_wireless.py` (fast), `test_p16_slots.py` (fast). **In the same change:** `uds_app sdopen_app old4_core` in `LAZ_OPTIONAL_INPUTS` of
`test-windows-live.yml:80` and `macos-live.yml:52`, one line per live file in `winlive.txt`, `linuxlive.txt` (and `fast.txt`, `w7.txt` where the fast tier shows them), and the names in `CORE_FIXTURES` (`conftest.py:29`).
The shared state of N2 and the state of S1 go into the save-state library with their recipe.

**Size.** One input per code path. S1 covers three separate classes with one state; S2 the two other entry points; everything else about paths is a source check, because write-only SD, system save, plugin and mod folders run the same
one-line wrapper. Wireless: N1 is the common path; N3 is there only because sending on between clients is other code; `step=4` appears once, inside N2. Left out as overkill: 4 to 8 copies, every `step`, every
node limit, Windows rows that repeat Mac ones beyond N1, N2, N6, N9, S1. Edge-heavy? Only N10 and N12, both cheap and without an emulator. Too narrow? Yes in one way: one app, ours, which is polite;
real apps use more of the service (data on several channels, spectators, the attribute call), and no row touches them. USING says so.

## 7. Lanes

Sonnet lanes in worktrees `.claude/worktrees/p16-<lane>`, rules as in part A: `vendor` and `dl` linked from the main checkout, never `git stash`, never push, under ~100 calls, report to `/tmp/libazahar-py-p16-<lane>-report.md`.
Hours are agent time from like lanes in `docs/hours.tsv` (test app 0.25-0.65, core patch 0.46-1.27, host 2.52 for a big one, Python 0.25-0.55, PC proof 0.42-0.52).

| Lane | Job | Beside part A's wave | Waits for | Emulator | Hours |
|---|---|---|---|---|---|
| SD | trim `p16-sd`, app buttons, patch 0025, S1-S4, USING lines | 1 | the spike lets go of the dev tree | Mac | 0.6 |
| W1 | `testapp-uds/` from the spike's app, fixture, Makefile target | 1 | spike result | Mac, short | 0.4 |
| W4 | `_net_router.py`, N5 | 1 | - | no | 0.25 |
| L1 | Linux host C, Makefile branch, `check_darwin_make.sh` | 1 | - | no | 0.6 |
| L2 | Linux Python and tests | 1 | - | no | 0.4 |
| L3 | core script, workflow, fetch, skip lists | 1 | - | no | 0.6 |
| W2 | patch 0023, export lists, N13, N1 by hand with a ctypes script | 2 | SD (same tree), C2's export lists | Mac | 1.0 |
| W3 | host `net.c`, save refusal, N10's C half | 2 | lane H merged | fake core | 0.7 |
| L4 | container: X1-X3, fixes to L1-L3 | 2 | L1, L2, L3 merged | no | 0.5 |
| W5 | `wireless.py`, slots, `net_run`, refusals, all N live rows on the Mac | 4 | P and LV merged, W2, W3, W4 | Mac | 0.9 |
| W6 | USING section "Local wireless", STATUS; PC rows N1, N2, N6, N9, S1, S3 | 5 | step B, W5 | PC | 0.6 |
| L5 | CI rounds: read, fix | after all | **Guy's yes to push** | CI | 0.3 per round |
| **Sum** | | | | | **6.6** without CI rounds (range 5-10) |

Main loop: merges and wiring ~1.2 h, step B as in part A. Review: together with part A's (R). Fixes ~0.4 h.
With part A's wave 1 (6 lanes) this is 6 more: 12 cheap agents, the limit. If the spike is late, SD and W1 start later and nothing else waits.

**Lock and waiting.** The Mac lock is shared by A, C1, C2, P, Q, LV and here SD, W1, W2, W5. Core builds are the long holders: up to 17 minutes for an incremental one, 27 for a full one [M]. Take the lock per run. Expect about 1.5 h of
waiting for part B, most of it in SD and W2 against C1 and C2 [I]. W4, L1-L4, W3 never need it. To cut it: SD and W2 batch their edits, one build for the patch and one for all reds that sit in the core.

**Dev core.** Part B uses `runs/p9/devcore-mac` after the spike: the main loop first takes the spike's `0021-lazpy-net-spike.patch` and code out and checks that the tree equals patches 0000-0020. SD first, then W2; afterwards read-only for W5.
W5 needs both parts' exports in one core, so before W5 the main loop applies 0021, 0022, 0023, 0025 in one tree: the rehearsal of step B's freeze.

**Shared files**
| File | Order |
|---|---|
| `emulator.py`, `_worker.py`, `_host.py`, `_abi.py` | P, then L2 (`_worker.py` watch only, merges any time), then W5. The SD lane no longer touches them |
| `azhost.h`, `run.c`, `core.c`, `state.c`, `libazhost.exports` | H, then W3. L1 touches `state.c` lines 5-27 and 92 only |
| `Makefile` | L1 (new branch), then H and W3 add their file to **three** source lists (Mac, Windows, Linux) |
| `_live_holder.py`, `live.py` | LV, then W5 |
| `conftest.py`, `__init__.py`, skip lists, live workflows, `CORE_FIXTURES`, top `Makefile` app targets | lanes hand over the lines; the main loop wires them |
| export lists | C2 (17), then W2 (21) |
| `docs/USING.md` | SD lines, then part A's, then W6 |

**Merge order with part A:** K, N, G, A, W4, L1, L2, L3 -> C1 -> H -> SD -> C2 -> W3 -> P -> W2 -> L4 -> Q -> LV -> W5 -> **step B** -> E, W6 -> R -> F -> ask Guy about CI.
Part A put the SD lane first because of `emulator.py`; that reason is gone, so it may merge whenever it is ready before step B.

**What step B waits for from here:** 0025 and 0023 merged and W5's live rows green on the dev core. If 0023 is the late one, cut as said in section 3. Linux never holds up step B: it has no patch.
Step B also keeps a copy of today's lazpy.4 core (`runs/p16/core-lazpy4`, both platforms) **before** building, for S3 and T15.

**Gates.** SD, W2: patch applies on a clean tree with fuzz 0; dev build; the live rows; `tests/gate_f2.py --only keyblob,symbols`; a lazpy.4 state loads. W3, L1: `make check && make && make test-version && make test-host`, and
`make win64` where the cross compiler is there. W4, L2, W5: `nice -n 10 python3 -m pytest -q -m "not slow"` on the files touched, then the live files with `LAZ_REQUIRE_EMULATOR=1 LAZ_CORE=<dev core>`. L3: `shellcheck`, `sh -n`, `skips_check.py`.
L4: the four commands of X1, the fast tier, `check_darwin_make.sh`. W6: the PC rows and `docs_check.py`.

## 8. Risks

| Risk | Sign | Answer |
|---|---|---|
| Delivery between two runs does not wake the guest | spike fails | the branches in section 3 |
| Refusing a save hurts someone whose app opens wireless at the start | an error where there was none | `drop_wireless=True`, named in the error text |
| Our reading of "the host left" is not what a console does | an app behaves otherwise on hardware | USING lists it as unproven; it is on only when wireless is enabled |
| Two copies in step are slow on the PC or Mac | the spike's frames per second | say the number in USING, from a busy screen; `step` is the lever |
| Ext data or NAND closed to a .3dsx | the first boot of lane SD | the source check S4 carries that path |
| The container starves the Mac (18 GB, two VMs already there) | free memory under 30 % | wait, or skip L4's optional core build |
| CI needs more than 5 rounds | red after round 5 | stop; README stays "not supported" |
| Patches 0021-0025 clash in `CMakeLists.txt` and the `.def` | the rehearsal before W5 | re-made by one person, as part A plans |

## 9. For Guy
1. **Only Guy:** may we push to a branch `linux-ci`, up to 5 times, once Mac and PC are green? Without it Linux stays "builds locally".
2. A Linux release file: not planned. Say so only if you want it (section 5.5).
Choices made here that are cheap to flip: load-only SD fix (home path stays in states); `step=1`; saves refused with a way round; no group states; no CLI or live form for wireless.

## 10. What stays unproven
Real radio and any real console. Any app but ours. Spectators, passwords, more than three copies. Wireless in a live session. Mod folders after a restore. Linux on real graphics cards, other distributions, arm64 beyond the
host tests in the container, speed. The Windows build of 0023 and 0025 until step B, and in GitHub's own build until a push.
