# Phase 16: re-check of the wireless fixes in core patch 0023

Looked at: the change of 0023 from a639252 to 72e22c5, the version for the rebuild (`0023-lazpy-net.on-0022.patch`), and the two
new lines in 0021. Line numbers are those of the patched source below `src/`; `nwm_uds.cpp` is in `core/hle/service/nwm/`.

## Verdict: GO AFTER FIXES
The blocker B1 is closed and nothing new is a blocker. Three should-fixes, all small, all in 0023. N1 and N2 are side
effects of the new sender checks and the new node map; N3 is a gap in the new record check. No serialized type is touched.

**What "proven" means here.** No core was built and no emulator was run. The cases ran in the model of lane fix, extended:
real function bodies copied from the source, stubs around them, address and undefined-behaviour checks. "Old" is 0023 at a639252.

## Old findings
| Finding | State | How checked |
| --- | --- | --- |
| B1 two networks in one group | closed | model `pairs`, `seats`, `stale`, `rehost`; code read |
| S1 last seat | closed | model `lastseat`, `seatfree` |
| S2 stale addresses | closed | model `swap`, `swap2` |
| S3 short records | closed for short data; wrong values still get through, see N3 | code read, model `pull` |
| Nit 1 state(NULL) | closed | code read |
| S4 camera (0021) | closed | code read: the guard comes before every use of the camera, and an empty picture is safe in both branches of the completion event, trimming included |

## New findings

### N1. Should fix: a spectator no longer hears the clients
- **Where:** `nwm_uds.cpp`, HandleSecureDataPacket (the new sender check) with HandleEAPoLPacket, branch
  `ConnectionType::Spectator`: the host sends no node map when a spectator joins.
- **Input:** A hosts, B joins, S joins as spectator. B sends a broadcast.
- **Result:** S's node map is empty, so S drops everything B sends, without an error, until some client joins or leaves. Old: S heard it.
- **Proven:** model `spec`: old "from-A" "from-B", new only "from-A".
- **Smallest fix:** in the spectator branch, after `.spec = true;`: `if (LazpyNet::Enabled()) { BroadcastNodeMap(); }`.
  Tried in the model: S hears both. The map lists clients only, so nothing changes for the others.

### N2. Should fix: SendTo now fails for a node that left, and the app was never told that it left
- **Where:** `nwm_uds.cpp`, end of LazpyRemoveNode (the new `BroadcastNodeMap()`), GetNodeMacAddress, SendToHLE.
- **Input:** A hosts, B and C join, C leaves. B sends to node 3.
- **Result:** B's connection status still says 3 nodes, mask 7 (upstream never tells the clients). The new map took C out of
  B's list, so SendTo answers "not found". Old: success, into the void. An app that treats a failed send as fatal stops here.
- **Proven:** model `gone` for the address lookup and the status; the step from there to the error code is read.
- **Smallest fix:** after that `BroadcastNodeMap()`, broadcast the node list too:

      Network::WifiPacket list;
      list.channel = network_channel;
      list.type = Network::WifiPacket::PacketType::Data;
      list.destination_address = Network::BroadcastMac;
      list.data = GenerateEAPoLLogoffFrame({}, 0, node_info, network_info.max_nodes, network_info.total_nodes);
      SendPacket(list);

  The clients then get the right count, mask and changed nodes, and their status event. The client address in it is zero, so nobody
  who is still connecting takes it as an answer. Tried in the model: B shows 2 nodes, mask 3, after C left.
- **Or** leave it and document it. The sentences "SendTo always reports success" (phase-16-b.md, for USING) and "the other clients
  are not told" are then half wrong. With the fix the second one goes and the first needs a new wording.

### N3. Should fix: `lazpy_net_put` takes app data with an impossible size
- **Where:** `citra_libretro/lazpy_net.cpp`, GoodSecureData. It checks only that the named size is not larger than the record.
- **Input 1:** a named size (`protocol_size`) under 14, for example 0. PullPacket computes size minus 14, gets about 4 billion,
  answers "too large" and does not remove the packet: that channel is blocked for good, also for good packets behind it.
- **Input 2:** more than 1480 data bytes (a record may hold 4096) and an app that pulls with a buffer above 1480: PullPacketHLE
  writes past its 1480-byte buffer.
- **Proven:** model `pull 0 0 1480` (three pulls, three errors, the good packet never comes) and `pull 2014 2000 2048`
  (heap-buffer-overflow, WRITE of size 2000).
- **Reach:** only a hand-made record, as S3; SendTo limits its data to 0x5C6 bytes.
- **Smallest fix:** also require `protocol_size >= sizeof(SecureDataHeader)` and `protocol_size <= sizeof(SecureDataHeader) + 0x5C6`.
  Tried: 14 and 1492 are taken, 13 and 1493 are -3.

With all three fixes in the model, 14 other cases ran without a failure. 12 print the same as before; `stale` and `eject` differ
only in that a remaining client now shows the right count.

### Nits
1. `lazpy_net.cpp`, GoodData: a hand-made beacon of up to 4096 bytes is taken. A few of them overfill the app's scan buffer, and
   `MappedBuffer::Write` (`core/hle/kernel/hle_ipc.cpp:358`) asserts. Read only. The export's comment promises -3 for such values.
2. A host that vanishes without a word and hosts again with the same number of seats keeps its old client as a ghost: it still hears
   the host's broadcasts. As before; new is that the host now ignores what the ghost sends, which is better. Model `again`.
3. An app that calls DisconnectNetwork while it hosts stays "host" with an empty node map (upstream), and now also ignores its
   clients' data. Read only.

## Checked and found sound
1. **Sender checks:** a joiner hears the map before the answer; an answer to another joiner is ignored; data the host passes on
   arrives (sender is the host); eject and rejoin; two clients that leave and come back with swapped ids (`two`).
2. **New node map:** two leave in one step: two maps, the last one is right, and the remaining client's data of that step arrives.
   The host leaves: its sign-off ends the clients, no map is needed. An ejected client's data of the same step is now dropped; at a
   large step that is up to one step of its data. Lock: `connection_status_mutex` is recursive, and the outbox lock is taken last
   and calls nothing.
3. **Last seat:** after the refused joiner the host has total 2, one map entry; when the seat frees, the refused one joins and
   data flows both ways.
4. **Record sizes:** each minimum equals what its handler copies (12, 8, 22, 56, 672, 6, 6, 8 + 8 per entry). No record the core
   itself makes is refused (by the code that makes them). All reads are byte copies, so alignment does not matter; the entry count
   is limited before it is multiplied, and the record size before it is added.
5. **Off:** every changed line in `nwm_uds.cpp` is behind `Enabled()`. With it false, old and new source printed the same in 11
   cases, the two that end in the upstream ASSERT included. The camera guard only acts when the camera is gone.
6. **The two patch versions** differ only in `CMakeLists.txt` and `libretro.osx.def`. The branch's version matches the source tree
   read here (reverse dry run), and the rebuild version applies to a tree with 0000 to 0022 (dry run, that tree has the older 0021).

## Not proven
- Any of this in a real core: N1 and N2 have no live row, and `testapp-uds` has neither a spectator role nor a send to one node.
- Whether a real game uses a spectator, or stops on a failed send.
- What a real console answers to a send to a node that just left.
- The proposed fixes were compiled in the model only. S4 has still not run live.

## Left behind
`<MAIN>/runs/p16/fix/recheck` (`gen.py`, `model.cpp`, folders `old`, `new`, `fixed`). It lies under `runs/p16/fix`; the storage
map was not touched. No process is left, the machine lock was not taken, nothing was committed.
