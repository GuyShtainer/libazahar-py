# Phase 16, lane fix: the faults of the core review in patches 0023 and 0021

Branch `p16-w2`: 4c82a5f (patch 0023), 72e22c5 (testapp-uds options), on a639252. Not merged, not pushed.
Output: `<MAIN>/runs/p16/fix` (core, both patches, drivers, row results in `rnew/` and `rold/`, model in `model/`).

## 1. Verdict
All five findings in 0023 (B1, S1, S2, S3, nit 1) are fixed and proven; S4 (0021) is fixed in a patch file, compiled, not proven live.
Three of the review's fixes were not enough; what was added is marked **more** below.
**0023 as committed does not apply after 0021 and 0022** (section 5); a version that does is ready.

## 2. Findings
Line numbers: `nwm_uds.cpp` in the `<DEV>` tree. Every change in it acts only when `LazpyNet::Enabled()`. No serialized type, no export changed.

- **B1, two networks in one group.** All three sender checks are in: node map (399), logoff on a connected client (354), app data (548).
  A joiner knows its host's address from the beacon before it starts to connect, so its first node map and the host's answer still arrive (every join row proves it).
  **More:** the review's app data check accepts any address in the node map, and the other clients never heard that a node had left.
  A node that moved to another network was still heard by its old partners. Now the sender's node id must match its entry too, and the host sends a new node map when a node leaves (end of `LazpyRemoveNode`).
- **S1, two joiners for the last seat.** The host forgets the second one before the ASSERT and does not answer it (235).
- **S2, stale addresses.** A node map is only taken from the own host, and not while disconnected (399).
  **More:** a copy whose join failed keeps that network's map and, hosting later, refused those addresses. `BeginHostingNetwork` now clears the map.
- **S1/B1, heap overflow in a client's node list. More:** a host that vanished without a word and hosts again with more seats, on the same address, still overflowed the client's list. A logoff whose seat count is not the client's own is dropped (354).
- **S3, short records.** `lazpy_net_put` answers -3 under the minimum data size:
  beacon 12; data 8 (header), 22 (app data), 56 (EAPoL start), 672 (any other EAPoL); authentication 6; association 6; deauthentication 0; node map 8 + 8 per entry, at most 16.
  **More, also -3** (each would stop the core or read past the record): app data that claims more bytes than it has, the management flag, an association that is not "successful", a logoff with over 16 seats or a node id above its seats.
  Changed for callers: an empty beacon record is now -3; only a deauthentication may be empty. The check comes before "nobody listens" (1).
- **Nit 1.** `lazpy_net_state(NULL)` answers -3 (by code only; no row calls it with NULL).
- **S4, camera (0021).** `if (!camera.impl) return std::vector<u16>{};` first in the deferred lambda. The out-of-memory bound is not in: it is not one line.

## 3. Live rows
Old = the W2 core. Test app of 72e22c5. Load average 40 to 50 during the runs.

| Row | New core | Old core |
| --- | --- | --- |
| F1 four copies, two networks, 600 frames | each hears only its partner: 82/83/82/83, missing 0, bad 0, 2 nodes each | red: bad 82/83/82/83 |
| F2 two seats, two joiners in one step | host lives, 1 join; the winner hears 100 packets, missing 0; the loser's connect times out after 5 s and it tries again | red: host dies, ASSERT in nwm_uds.cpp |
| F3 record sizes, on a host and on a joiner | 11 shapes: one byte under -3, at the minimum 0; 8 wrong values all -3; then 120 frames, +20 packets each way, missing 0 | red: the core dies (signal 11) |
| F5 (added) a node leaves for another network | its old partner hears 20 -> 20, bad 0, and still hears its host | red: 20 -> 94, bad 74 on two copies |
| R1a / R1b two copies, step 1 / 4 | 132+133 / 130+131, missing 0 | not run again |
| R2a / R2b three copies / late third | all pairs, missing 0 | not run again |
| R4 eject | joiner reads 3/4 after 1 frame, back in 24 frames (limit 60), missing 0 | not run again |
| R5a / R5b flood of 600 | moved once per 4 frames: 81 of 681 arrive, 600 lost with one -4 from take, as in the W2 report; moved every frame: 683 of 683, 0 lost | not run again |
| R6 switch off | log and g_uds equal to the core without 0023, host and joiner | - |
| R7 wrong calls | pass, with an empty deauthentication as the empty record | - |
| R8 older states | both load; g_uds after 60 frames as on the core without 0023 | - |

R5 in the W2 report is a two-copy row; R2 is the three-copy one, so both ran.

## 4. Model (address and undefined-behaviour checks on the real function bodies)
The review's cases: old red where it said, new right. Three cases added: `swap2` (failed join, then hosting), `stale` (node moves away), `rehost` (more seats).
All three are red on the old source **and** with only the review's fixes; right with the final source.
`swap2` and `rehost` have no live row; `stale` is F5.

## 5. Patches
- 0023: 0 rejects, 0 fuzz, alone and followed by 0025 on the branch's base; the result equals the `<DEV>` tree.
- **After 0021 and 0022 it has rejects** in `citra_libretro/CMakeLists.txt` and `libretro.osx.def` (both lanes append at the same place). The version before this lane has the same rejects.
  Ready for the rehearsal lane: `<MAIN>/runs/p16/fix/0023-lazpy-net.on-0022.patch`, same code, only those two files differ.
  Proven on a clean copy: main's 0000 to 0022 with the new 0021, then this one, then 0025: 0 rejects, 0 fuzz. That whole tree was not compiled.
- 0021: main's 0000 to 0022 and 0025 with it in place: 0 rejects, 0 fuzz; `cam.cpp` compiles with the flags of the camera lane's build.

## 6. New options of testapp-uds (role.txt)
- `id=N` (1 to 255): the host marks its network, a joiner joins only a network with that mark. Without it: the first one found.
- `seats=N` (2 or 3, host): seats with the host. Without it: 3. Out of range: `rc_init = 0xFFFFFFFF`.
- F1 used `host id=1 seats=2`, `join id=1`, `host id=2 seats=2`, `join id=2`.
- Default unchanged: base app and new app give the same 164 bytes of `g_uds` and the same log lines (start line with the address left out) in 5 pairs: plain, eject, quit, flood, unknown word.

## 7. Not proven
- S4 live (a state load or camera switch during a capture).
- Any real game, real hardware, a lossy link with these fixes, more than four copies.
- Windows and Linux builds. The project gate and the full suite were not run.

## 8. Left behind
- `<DEV>` holds the final source and its build; the copied core is that build.
- For the storage map: `runs/p16/fix` needs a row in the main checkout's list; not added, docs are not this lane's.

sha256
- core `runs/p16/fix/azahar_lazpy_libretro.dylib`: afe75e9f1b75bf7128009a6f227eed653a49b83613af6d0142d8155b8d8640ca
- `core/patches/0023-lazpy-net.patch` (branch): cffd2322fee6470000b964f8cc1a4ba8f6b0a71de4761e2cbc5d658076c3cf86
- `runs/p16/fix/0021-lazpy-camera.patch`: 9159dd9534a8713514233cf9f05c639bbc97a5c466d9c845068cdae28f841c39
- `runs/p16/fix/0023-lazpy-net.on-0022.patch`: 2c6e4718a5030e2238068173073e20014a75e593becb4973a5091c89ffba0db4
