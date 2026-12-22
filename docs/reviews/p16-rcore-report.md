# Phase 16 core patches: early review before the one rebuild (laz-1600)

Reviewed: 0021 camera, 0022 tag, 0025 state paths (main 87e9d67) and 0023 wireless (branch p16-w2, a639252).
Line numbers are those of the patched Azahar 2126.2 source, below `src/`. `nwm_uds.cpp` is in `core/hle/service/nwm/`.

## Verdict: GO AFTER FIXES

One blocker and three should-fixes in 0023, one should-fix in 0021. All are a few lines and none touches a serialized
type. 0022 and 0025 are sound as they are.

**What "proven" means here.** No core was built and no emulator was run. The wireless findings were run in a small
program, `<MAIN>/runs/p16/rcore/model.cpp`: `gen.py` copies the real function bodies word for word out of the patched
source, and the program adds stubs and the group's delivery rule (at each step end a broadcast goes to all but the
sender, other packets to the matching address). Built with the address sanitizer. Its two control rows (a pair; three
members with client-to-client packets) behave correctly. Not modelled: beacons, the service calls, timing inside a
frame, spectators. The camera finding was run in a cut-down copy of the call order (`cam.cpp`), not on the real class.

## Findings

### B1. Blocker, 0023: two networks in one Wireless group mix without an error
- **Where:** `nwm_uds.cpp:138` (HandleNodeMapPacket), `:334-364` (HandleEAPoLPacket, already connected client),
  `:368-429` (HandleSecureDataPacket). None of them checks who sent the packet.
- **Input 1 (four copies, two pairs):** A hosts 2 seats and B joins. C hosts 2 seats and D joins. A and B do nothing.
  B's node names change from A, B to C, D. Then A and C each send one broadcast on the same data channel: B and D both
  receive both.
- **Input 2 (different sizes):** B sits in A's 2-seat network and a third node joins C's 3-seat network. B writes
  40 bytes past the end of `node_info` (`:360`): a heap overflow in the B process.
- **Proven:** model rows `pairs` and `seats` (sanitizer: heap-buffer-overflow, WRITE of size 40).
- **Origin:** upstream code, with the same weakness in Azahar's own rooms. 0023 makes it reachable here, and nothing in
  the phase plan says "one network per group". Two separate Wireless groups avoid it.
- **Smallest fix,** all only when `LazpyNet::Enabled()`:
  1. NodeMap: return if the status is NotConnected, or if `packet.transmitter_address != network_info.host_mac_address`.
  2. EAPoL, connected-client branch: return if the sender is not `network_info.host_mac_address`.
  3. Secure data: return if the sender is neither `network_info.host_mac_address` nor in `node_map`.
- **Fix tried:** `fix.py` and `model_fixed.cpp`: `pairs` and `seats` come out right, both control rows are unchanged.
- **If the owner prefers a documented limit of one network per group:** fixes 1 and 2 are still needed for the overflow.

### S1. Should fix, 0023: two joiners for the last seat kill the host copy
- **Where:** `nwm_uds.cpp:496` and `:507` (a seat is checked but not reserved), `:229`
  (`ASSERT(max_nodes != total_nodes)`; ASSERT ends the process in release builds too, `common/assert.h`).
- **Input:** A hosts 2 seats, B and C call ConnectToNetwork in the same step (for example the same script on both).
- **Result:** A's process dies. `docs/plans/phase-16-b.md:188` promises that a full network makes the client time out.
- **Proven:** model row `lastseat`. When C comes after B is connected (row `full`) it is refused correctly.
- **Smallest fix:** before the ASSERT, when enabled and full: erase the sender from `node_map` and return. Tried: A and B
  stay connected and A lives.

### S2. Should fix, 0023: a copy that only listened cannot be joined after it becomes the host
- **Where:** `nwm_uds.cpp:145` (a NotConnected copy stores the map), `:490` (refuses a known address). `:1002`
  (BeginHostingNetwork) does not clear `node_map`.
- **Input:** B has wireless open and is not connected; C joins A; C leaves; B hosts; C joins B.
- **Result:** B refuses C as "already connected", so C's attempt times out (5 s of guest time, `:1494`). That C's next
  try works, after its sign-off, is read only.
- **Proven:** model row `swap`. **Fix:** the first check of B1 already cures it (tried).

### S3. Should fix, 0023: a record with too little data crashes the core
- **Where:** `citra_libretro/lazpy_net.cpp:168` checks the record's frame but no minimum size per type. The readers
  copy fixed sizes: `uds_data.cpp:313`, `:319`, `:371`, `uds_connection.cpp` GetAuthenticationSeqNumber, and the entry
  count at `nwm_uds.cpp:149`.
- **Input:** `lazpy_net_put` with type 1 (Data) and size 0 while the app has wireless open.
- **Proven:** model row `short` (read of an address near zero) for size 0. The other types are read only.
- **Reach:** only a hand-made record; the core never sends one. It matters because the export promises -3 for a bad record.
- **Smallest fix:** in `Put`, -3 when the data is shorter than its type needs. Data: 8 for the header, then by its
  protocol 22 for app data, 56 for an EAPoL start, 672 for an EAPoL logoff. Authentication and association response: 6.
  Node map: 8 + 8 per entry, count at most 16. Only a deauthentication may be empty. Refuse logoff node ids above 16.

### S4. Should fix, 0021: a camera started twice, then closed, during a capture crashes the core
- **Where:** `core/hle/service/cam/cam.cpp:192-200` (the capture is now deferred), `:86-92` (Clear drops
  `is_receiving` but not the scheduled event), `:210` (CancelReceiving then does nothing), `:1135` (`impl = nullptr`).
- **Input:** SetReceiving, then DriverInitialize again, then DriverFinalize, all before the capture completes
  (33 to 200 ms by frame rate, usually 67).
- **Result:** the completion event runs the deferred capture on a null camera. Upstream started the capture at once
  on another thread, so the picture was normally taken already; the patch turns a rare race into a sure crash.
- **Proven:** in the cut-down copy (`cam.cpp`, row `twice`); the path through the real class is read only.
- **Smallest fix:** first line of the lambda: `if (!camera.impl) return std::vector<u16>{};`.

### Nits (all read only unless noted)
1. 0023: `lazpy_net_state(NULL)` writes through null (`lazpy_net.cpp:189`); `lazpy_net_take` answers -3 for its null.
2. 0023: `enabled` and the address survive `retro_unload_game` and `retro_deinit`. The host switches them off before
   a reset, so only a caller of the raw exports sees it.
3. 0023, 0021: an out-of-memory exception would cross `extern "C"` in `lazpy_net_put` and `lazpy_camera_frame`.
4. 0025: the comment "never text from the guest" is not true for the plugin path: `/old/Azahar/sdmc/backup/Azahar/sdmc/p.3gx`
   becomes `<new>/Azahar/sdmc/p.3gx` (proven, `rebase.cpp`). No libretro option turns plugins on, and the result stays
   inside the new workdir.
5. 0022: the tag's write date uses the machine's local time (`nfc_device.cpp:1008`, upstream), so the same run may
   store another day in another time zone. (Main loop, checked in the code: `GetCurrentTime` turns the guest's clock into
   local time first, so the zone cancels; at most a daylight-saving hour stays. No action.)

## Does any path open an internet socket?

**For wireless: no, with net on or off (read, not traced in a run).** The sentence "No internet socket is opened for it"
is true.
- **Net on:** `SendPacket` (`nwm_uds.cpp:83-86`) returns right after `LazpyNet::Queue`, which only fills a buffer.
- **Net off:** the upstream way needs a room member. `Network::Init` is called only by the Qt, room and Android
  programs (`citra_qt.cpp:436`, `citra_room.cpp:344`, Android `multiplayer.cpp:41`), never by the libretro core, so
  nothing is sent. The room sockets (`network/room_member.cpp:553`, `network/room.cpp:1030`) are never reached.
- The debugger stub, scripting server, web service and room program are compiled out of the libretro build.

**Not wireless, and independent of these patches:** the core can still open real sockets when the app asks. These are the
app's own internet sockets (`core/hle/service/soc/soc_u.cpp:845`, `:895`, `:1823`, and an own-address probe at `:2275`),
its HTTP service (`core/hle/service/http/http_c.cpp:481-536`), a title download (`core/nus_download.cpp`, from the AM
service) and a game file name that starts an Artic connection (`loader/artic.cpp:49`). So keep the companion sentence
"An app that uses the internet itself still opens real sockets", and never write "the core opens no socket".

## Checked and found sound

- **Old states (read):** no serialize function is changed by the four patches; 0025 changes the string only on load and
  saves the same bytes. A load during a capture gives an empty picture, not a crash, and does not schedule twice.
- **State paths (run, 14 strings, real header):** SD and NAND, nested workdir (the last marker wins), a Windows path, no
  marker, other letter case, only backslashes, empty, a bare root. The 14th is nit 4. Every archive type that holds a
  workdir path is covered (read). Mod patch paths are the one documented exception.
- **Threads (read):** the exports run between two frames on the core's thread. The wireless lock is taken last and is
  free before a packet is handled; the connection lock may be taken again by its owner. No lock-order problem found.
- **Tag bytes (read):** sizes are checked before every copy, no file is opened, and the encrypted path is not reached.
  Place, remove and read keep the right lifetime across start, stop and reset.
- **Wireless (read, plus the model's control rows):** outbox limits, a too small buffer loses nothing, eject and rejoin
  free the seat, a joiner ignores another joiner's answer.
- **Windows (read):** link order, type sizes and path separators are right. `common/lazpy_rebase.h` compiles with GCC 14.

**Known, not a finding:** the export count and lists in `build-core-win64.sh:182`, `release_check.py:74` and
`gate_f2.py:270` still expect 12. That is step 3 of `docs/briefs/p16-stepb.md`; no Windows build passes before it.

## Not done

- No Windows compile of the new files (no cross compiler on this Mac) and no GCC compile of the camera, tag and
  wireless files; their include lists were only read.
- Spectators and a wrong password were not modelled. The fixes were tried in the model only, not in a core.
- After the fixes, worth one live row each: four copies as two pairs, and two joiners for one seat.

Programs: `<MAIN>/runs/p16/rcore` (`gen.py`, `model.cpp`, `fix.py`, `model_fixed.cpp`, `rebase.cpp`, `cam.cpp`).
