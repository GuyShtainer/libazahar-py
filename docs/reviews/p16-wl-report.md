# laz-1620: local wireless between copies. Facts, routes, design (lane wl, 2026-12-22)

Read-only lane. Nothing was built and no emulator ran, so no UDS call has been exercised in our core by this lane.
Marks: **[M]** measured, **[S]** read in source, **[I]** inference. AZ = the patched tree
`dl/azahar-src/build-src/azahar-unified-source-2126.2/`. "uds:N" = AZ `src/core/hle/service/nwm/nwm_uds.cpp:N`.

**Short answer.** Azahar's UDS service is real and complete enough for a normal libctru app. In our core its packets go
nowhere, because nobody starts the network layer. Recommended: route (b). A small core patch hands the packets to our
host, and a Python group object steps the copies together and passes packets across at the frame edge. No socket exists,
so there is no port and no firewall prompt, and nothing in the transport depends on host time.

# PART 1: FACTS

## 1. What Azahar has

| Fact | Mark |
|---|---|
| `src/network` (Room, RoomMember, ENet) is built even for libretro: `src/CMakeLists.txt:194`, linked by core at `src/core/CMakeLists.txt:507`. Only the separate room program is off (`CMakeLists.txt:109-111`). | [S] |
| `libnetwork.a`, `libenet.a` and the room object files exist in our Mac build tree. | [M] file list |
| The finished Mac core holds the UDS log strings but not "Error initalizing ENet", so the start code was probably stripped as unused. | [M] strings, [I] cause |
| `Network::Init()` is called only by the Qt, Android and room programs (`citra_qt.cpp:436`, `multiplayer.cpp:41`, `citra_room.cpp:344`), never in `src/citra_libretro`. | [S] |
| So `GetRoomMember()` is null and `SendPacket` drops every packet without an error (uds:81-90). The log says "Network isn't initalized" once (uds:1734-1739). | [S] |
| Today a guest can start UDS and host a network, but never sees or reaches anyone. | [I] from the two rows above |
| The libretro front end makes no netpacket or room call. The interface exists only in the header: `externals/libretro-common/libretro-common/include/libretro.h:2500`, structs 5486-5610. | [S] |
| The transport touches UDS in few places: `SendPacket` 81-90, `GetMacAddress` 1644-1661, bind 1734-1739, unbind 1742-1747, one receive entry `OnWifiPacketReceived` 553-578. | [S] |
| No keys needed: the beacon key is all zeros (`uds_beacon.cpp:31-36`) and data encryption is unused (`uds_data.cpp:85,160,220`). Copies can talk to each other, not to a console. | [S] |
| No random numbers in the nwm code; the beacon timestamp is constant (`uds_beacon.cpp:18,49`). | [S] |
| Download Play uses the same UDS object (`dlp_base.cpp:85,104,174`), so any transport carries it too unless it is gated out. | [S] |

### Real, stub and missing (handler table uds:1683-1714)
- **Real:** Initialize 0x1/0x1B, Shutdown 0x3, BeginHosting 0x4/0x1D, DestroyNetwork 0x8, Connect 0x9/0x1E, Disconnect 0xA,
  status 0xB, node info 0xD, decrypt beacon 0xE/0x1F, scan 0xF, app data 0x10/0x11, Bind/Unbind 0x12/0x13, PullPacket 0x14,
  SendTo 0x17, GetChannel 0x1A.
- **Half real:** EjectClient 0x5 sends a deauthentication, but the client's handler ignores it (uds:503-506). The ejected
  client never learns.
- **Stub, always success:** EjectSpectators 0x6 (1611-1619), UpdateNetworkAttribute 0x7 (1091-1109).
- **No handler:** 0x2, SetMaxSendDelay 0x15, Flush 0x20, SetProbeResponseParam 0x21, ScanOnConnection 0x22. These log an
  error and still answer success (`service.cpp:155-189`).

### Gaps an app can notice, all [S]
- A host that destroys its network tells nobody (TODO at uds:1124). Clients stay "connected". A client that leaves does
  tell the host (1448-1484).
- The passphrase is accepted and never checked (941).
- A full network does not refuse; the client times out (480-485).
- A MAC already in the host's list is refused (474-478). A copy that dies while connected blocks its own MAC.
- SendTo always reports success; the sequence number is always 0 (1231); the receive queue has no limit (409).
- Bad arguments hit `ASSERT` instead of an error: max nodes of 1 (949), two binds on one data channel (859). `ASSERT` is
  live in every build and ends the process (`src/common/assert.h:16-26`), so the guest's mistake kills its worker.

## 2. The libctru `uds` calls

Source read: `projects/_reference/libctru/libctru/source/services/uds.c` in the toolkit (line in brackets).

| Call | IPC | In AZ, by reading | Note |
|---|---|---|---|
| udsInit (47) / udsExit (95) | 0x1B / 0x3 | works | also ndm:u exclusive state, a success stub (`ndm_u.cpp:14-22`) |
| udsGenerateNodeInfo (118) | cfg:u blocks | works | user name comes from the config save |
| udsCreateNetwork (246) | 0x12, 0x21, 0x1D | works | 0x21 has no handler but answers success |
| udsConnectNetwork (270) | 0x12, 0x1E | works | wrong passphrase also connects |
| udsScanBeacons, not connected (458) | 0xF, 0x1F | works | first scan can be empty |
| udsScanBeacons, while connected (458) | 0x22 | **broken** | empty reply, libctru returns -2 |
| udsSendTo (877), udsPullPacket (839) | 0x17, 0x14 | works | payload up to 0x5C6 bytes (uds:1224) |
| udsBind / udsUnbind | 0x12 / 0x13 | works | one bind per data channel |
| udsWaitDataAvailable, udsWaitConnectionStatusEvent | event wait | works | |
| udsGetConnectionStatus, udsGetNodeInformation, udsGetChannel | 0xB, 0xD, 0x1A | works | |
| udsSetApplicationData, udsGetApplicationData | 0x10, 0x11 | works | |
| udsDisconnectNetwork | 0xA | works | host is told |
| udsDestroyNetwork | 0x8 | **host side only** | clients never learn |
| udsEjectClient (325) | 0x5 | **half** | client never learns |
| udsSetNewConnectionsBlocked, udsAllowSpectators, udsEjectSpectator (350) | 0x7, 0x6 | **no effect** | reports success |

"Works" means the handler does the job in source. None of it is measured.

**The devkitPro `network/uds` example** scans up to 10 times, joins if it finds a network, else hosts. Two copies booted
together in exact lockstep would both scan, then both host, and never meet [I]. One must start later. It shows results only
on its console screen, its exit path swaps the host and client calls, and `transfer_data` starts uninitialised [S]. I found
no licence file at the examples root. An own test app is the better gate.

## 3. Time inside UDS

| Item | Length | Clock | Where |
|---|---|---|---|
| Beacon period | 102.4 ms, about 6.1 frames | guest | uds:994-996, 1638-1641 |
| Scan call | returns what was already collected, then sleeps 300 ms (about 18 frames) | guest | uds:651, 684-687 |
| Connect timeout | 5 s, about 299 frames | guest | uds:1407-1412 |
| Link timeout or keep-alive | **none** | - | no such event in the file |
| Beacon store | newest per MAC, 15 at most, emptied by a fetch | - | uds:54, 60-78, 155-172 |

**If A runs 60 frames while B stands still:** nothing in AZ drops the link [S]. If A hosts, B later finds one beacon,
because only the newest per MAC is kept. If A is connecting, it uses 60 of its 299 frames. The app's own timeouts still
count, and they run on A's guest clock [I].

**Thread rule** [S]: on the core-loop thread, events are signalled directly (uds:1663-1667). From any other thread they go
through a queue and a late schedule (1668-1669, `core_timing.cpp:80-88`), so their timing depends on the host. The core-loop
thread is registered once, at the first `retro_run` (`citra_libretro.cpp:316`).

**Receive path** [S]: apart from that other-thread queue, the receive handlers schedule no timing event. They change UDS
fields and signal kernel events, which wake threads and ask for a reschedule (`wait_object.cpp:86-109`, `thread.cpp:347-349`).
`ConnectToNetwork` sends its first packet before it creates the event that wakes the caller (uds:1398-1413), so a reply must
never be delivered from inside `SendPacket`. Delivery at an edge respects that.

## 4. Savestates today

- `NWM_UDS::serialize` stores only node_map, connection_event and received_beacons (uds:35-43) [S].
- **Not stored** [S]: initialized, connection_status and its event, network_info, node_info, current_node, conn_type,
  channel_data (binds, their events, queued packets), network_channel, the shared memory pointer, and `Node.spec`.
- So a state of any copy that has UDS open comes back with UDS "not initialised": it drops packets, its beacon stops
  (uds:1624) and the guest waits on dead events [I]. **This is true today, without this feature.**
- Azahar's slot load refuses while a room member is connected (`savestate.cpp:202-205`). The buffer load libretro uses has
  no such check (about 281-320) [S].
- A save first drains pending async work, so it can land k frames late (`citra_libretro.cpp:733-756`). nwm uses none itself [S].

## 5. Identity, routing and the room code

- The MAC comes from `mac.txt` in the system data folder, else a random one is made and saved (`cfg.cpp:1102-1127`,
  1376-1418). A generated `mac.txt` before boot fixes it with no patch [S].
- The MAC also reaches the shared page (uds:1732), so a random MAC changes guest memory even in an app without UDS [S].
- The room delivers broadcast to all but the sender and unicast to the matching MAC (`room.cpp:852-897`) [S]. A replacement
  must do the same.
- The room server binds every interface when given no address (`room.cpp:1022-1030`). The client socket has no bind address
  at all (`room_member.cpp:553`) [S].
- Server and client each run a thread that waits up to 16 ms (`room.cpp:253,299`, `room_member.cpp:158-269`) [S].

## 6. Our host and Python

- One worker process per copy, one op at a time over a pipe (`python/libazahar/_worker.py`).
- One `retro_run` is one submitted frame, one VBlank (`citra_libretro.cpp:239-363`, `gpu.cpp:491-506`) [S].
- Any batch can end early: guest exit, error, break, fault, breakpoint, text match, wall limit (`host/azhost.h:26-30`) [S].
- A batch call costs about 0.114 ms: 600 calls of `run(1)` took 1.069 ms per frame against 0.955 for `run(600)`
  (`docs/research/speed-table-e.md:17`) [M, earlier phase].
- `lazpy_vblank_hook` runs only while exact inputs are on (`citra_libretro.cpp`, `lazpy_exact_inputs`), and the host
  switches that per batch (`host/mem.c:94-139`) [S]. Wireless must not depend on it.
- Slots: 4 copies machine-wide by default, taken one by one, each waiting up to 3600 s (`_slots.py`) [S]. Two groups that
  each hold half their slots would block each other until that timeout [I].
- A live session's holder process owns exactly one Emulator (`_live_holder.py`) [S].

# PART 2: DESIGN

## 7. The three routes

| | (a) AZ room on loopback | (b) own transport in our host | (c) libretro netpacket |
|---|---|---|---|
| Core patch [I] | about 60-100 lines: init, join, leave, loopback bind for the client | about 120-200 lines: outbox, receive call, exports, Download Play gate | about the same as (b), plus the callback set |
| Host and Python [I] | small: start a room, wait for joins | medium: packet ops, router, group stepping | the same as (b), plus the role rules |
| Licence | GPLv2+ code already in the core | our patch, GPLv2+ like the file | the same; header already in the tree |
| Ports | one UDP port per group, plus one per client | **none** | none if our host carries it |
| Firewall prompt | loopback binds should not prompt; not proven, see below | **impossible, no socket** | none |
| Many groups | a free port each; port 0 cannot be read back without a patch | **no limit but slots** | no limit but slots |
| Privacy | loopback only after a patch, must be proven | **no path off the machine** | the same as (b) |
| Repeatable | **no**: network threads change guest state at host time, up to about 16 ms wait per hop | yes, if each copy is | yes, if we step it |
| Failure modes | ENet drops a paused copy by host time; name, MAC or console id clashes; port taken | router or stepping bugs, all ours and testable | star shape: client 0 is host; send valid only inside `retro_run` or a callback |
| States | join state lives outside the state | **nothing in flight at an edge** (section 8) | no state support in the interface |

**Firewall, not settled.** One web search found no Microsoft text saying whether a loopback-only UDP socket can raise the
Windows prompt. Route (a) would need its own test on the PC. Route (b) makes the question go away.

**Route (c)** gives route (b)'s work an extra set of rules and nothing back: we own both the core patch and the host.

## 8. Recommended: route (b), copies stepped together

**Core patch** (next free number, 0021 if no other phase 16 lane takes it):
- `lazpy_net_enable(on)`. Off is stock behaviour.
- When on, `SendPacket` sets the sender MAC from the console MAC and appends type, channel, both MACs and data to an outbox.
- `lazpy_net_take(buf, size)` empties the outbox. `lazpy_net_put(buf, size)` hands one packet to `OnWifiPacketReceived`.
  The host calls both only between two `retro_run` calls, on the thread that runs the core.
- The outbox has a size limit. Passing it is an error the script sees, never a silent drop.
- Download Play gate: only a UDS session opened by the guest's own Initialize call may send. DLP opens it internally.
- Export names go into `libretro.osx.def`. I did not trace the Windows export route; the existing `lazpy_*` calls use it.

**Host:** after every frame of a batch, take the outbox and tag each packet with its frame in the batch. One combined worker
op, "put these, run N, return result and packets", keeps it to one round trip per step.

**Python** (names are a proposal):
```python
with Emulator(app, ...) as a, Emulator(app, ...) as b:
    b.run(40)                        # optional head start, before joining
    link = Wireless([a, b], step=1)
    link.run(600, inputs={a: [...], b: [...]})
```

**One step:**
1. Every copy runs N frames at the same time, each in its own worker.
2. Wait for all of them.
3. Sort the packets by (frame in step, copy index, order sent).
4. Route: broadcast to all but the sender, unicast to the matching MAC.
5. Put them into the receivers now, at the edge. The next step starts with the packets already there.

**Latency** [I]: a packet arrives at the end of the step it was sent in, so 0 to N frames one way. At N=1 an app that
answers every frame gets a round trip of about 2 frames. A lockstep link game may run slower in guest time than on real
radio. Default N=1; a larger N trades latency for speed.

**Upper limit for N** [I]: a connect takes 4 one-way hops, so at most about 4N to 5N frames against a 299-frame timeout.
Cap N at 30.

**Speed** [I]: about 0.1 ms of call cost per step at N=1, plus waiting for the slowest copy. Two copies in step were not measured.

**Repeatability** [I]: identical runs, provided that
- each copy alone is repeatable (`docs/USING.md` section 10a);
- the group writes a fixed generated `mac.txt` per copy index, never a copied one;
- copies start from fresh folders or the same state, with the same head start;
- the app does not use the still-random parts: PS/SSL random bytes and the console id in a fresh folder.

Host load changes how long a step takes, not what it contains. A `wall_limit` stop is the exception, as it is today.

**Fallback if edge delivery misbehaves:** queue in the core and deliver at the top of the next VBlank through a hook of its
own. That context already runs our input code. It costs one more frame of latency and puts packets in flight at an edge,
which the group state must then hold.

### Savestates of a connected copy
- Extend `NWM_UDS::serialize` with every missing field in section 4, under a class version.
- A **group state** is all copies saved at the same edge, after the packets were put. Nothing is in flight then.
- If any save drained k > 0 frames, discard the set, step on and retry; give up with a clear error after a limit.
- Loading one copy of a connected pair alone breaks the pair. The group refuses single loads while it is active.
- Until the serialize piece lands: refuse to save a copy whose UDS is open.

## 9. With what exists

| Feature | Behaviour |
|---|---|
| Exact inputs | Compatible. Batches already split without changing the result unless `set_input` is called between them. The group splits each copy's input list and shots by step. |
| `state=` at start | Works for a state made before UDS was opened. Needs the serialize piece for anything later. |
| Live sessions | Version 1 refuses with a plain message. A session holding a group is a later item. |
| Copy limits | The group takes all its slots or none, then backs off and retries. The PC rule of two copies allows one pair. |
| Fault, exit and break watch | If one copy stops early, the others finish that step, then the group stops and names the copy, reason and frame. |
| Breakpoint in one copy | The others wait. No UDS link drops, since AZ has no link timeout. |
| `Pool` | Unchanged. It runs one job per Emulator; a group is a separate object. |
| Calling `a.run()` on a member | Refused while it is in a group, so clocks cannot drift. |

## 10. Legal conditions (`docs/reviews/p16-ip-report.md`, section 2)
- Loopback only: met by having no socket. Still prove it by listing the worker's sockets.
- Its approved USING sentence says traffic "stays on the loopback interface". With route (b) that is wrong. Proposed:
  "No network socket is opened." Have the new sentence checked.
- No Download Play: the gate above. Web service stays off. MACs are generated. Prove with our own app.
- Say "local wireless" or "UDS". The other feature names it lists stay out.
- USING must also say: a pass here proves the app's logic, not real radio, and list the gaps from section 1.

## 11. Riskiest unknown and its spike

**Unknown:** does a libctru app get through scan, connect and data when packets are handed over between two `retro_run`
calls, and are two such runs identical? AZ's receive path normally runs on a network thread. Nobody has run it this way.

**Spike** (throwaway, one Sonnet lane, Mac, under the Mac lock):
- Patch a dev core copy with the outbox and the put call. Write a tiny two-role test app. Drive two copies from a script.
- Time: about 1 to 1.5 hours. Basis: the phase 13 core spikes took 0.15 to 0.65 h, the two debug-patch lanes 1.0 and
  1.3 h (`docs/hours.tsv`). A full core rebuild, if the dev tree is stale, is 27 minutes of that.
- **Pass:** at N=1 and N=4 both sides print the other's bytes, and two runs give the same packet log, screens and test
  app memory.
- **Fail:** a connect timeout, a hang, or two logs that differ. Then try the VBlank fallback once. If that also fails,
  stop and re-plan; do not switch to route (a), which cannot repeat.
- **Also record:** frames per second for two copies in step, and k at a save.

## 12. Pieces, each one Sonnet lane

| # | Piece | Needs | Test that proves it | Planted fault it must catch |
|---|---|---|---|---|
| 1 | `testapp-uds/`: role from an SD file; scan, connect, send a counter; logs frame, status and bytes to SD | - | builds; alone, it hosts and logs "no peer" | host logs a peer when alone |
| 2 | Core patch: outbox, take, put, limit, Download Play gate, exports | spike | two copies exchange 100 counters; net off gives the same result as the old core | drop every 10th packet; leave net on by default |
| 3 | Host: packet framing, the combined op, ABI bump, prototypes | 2 | pure C tests of framing: empty, one, largest, truncated, wrong length | length read one byte short |
| 4 | Router as pure Python, plus fixed MAC per index | - | unit tests: broadcast, unicast, unknown MAC, order, same MAC refused | sort by arrival; sender gets its own broadcast |
| 5 | `Wireless` group: stepping, input and shot split, early stop, all-or-nothing slots | 3, 4 | pair runs 600 frames; one copy exits at a known frame and the report names it; two groups compete for slots | ignore one copy's early stop; take slots one by one |
| 6 | Full UDS serialize, group save and load | 2, 5 | save while connected, load, continue; same log as the uninterrupted run | leave out channel_data |
| 7 | Client learns of eject and of a destroyed network | 2 | client's status event fires and status is "not connected" | ignore the deauthentication again |
| 8 | Gate and docs: repeat test, three copies, socket listing, Windows pair, USING section | 5, 6, 7 | two runs equal at N=1 and N=4; no socket in any worker | random MAC in one run; open a UDP socket in a worker |

- Order: spike, then 1 and 4 in parallel, 2, 3, 5, then 6 and 7 one after the other (same file), then 8.
- Pieces 6 and 7 can ship later. Then USING must say so and saves must be refused while UDS is open.
- Pieces 2, 6 and 7 all change the core. One release rebuild for all three is cheaper than three.
- Test size: one app and one pair cover the common path. Three copies are needed once, because client-to-client packets are
  re-sent by the host (uds:380-388), which is different code. No commercial game.

## 13. Not checked
- Anything at run time: no UDS call, no packet, no speed for a pair, no k at a save.
- Which wake order results on a multi-core guest after an edge delivery. The spike answers it.
- How our host words a worker that died on an AZ `ASSERT` (section 1); a group must name that copy.
- The Windows export route for new core calls, and the Windows and Linux builds of the patch.
- Firewall behaviour, beyond the one search above. Only route (a) needs it.
- Real console behaviour for spectators, connected scans, passphrase refusal and eject, so piece 7 follows libctru's
  documented meaning, not a capture.
- Whether the dev core tree under `runs/p9/` is current enough to build on incrementally.
