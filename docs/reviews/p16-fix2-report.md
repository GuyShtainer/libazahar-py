# Lane fix2: local wireless in the core, second fix round (N1, N2, N3)

**Verdict: N1, N2, N3 and nit 1 are in, and every row passes on the new core.** One old row (R7) had to change: it handed in a
4096-byte beacon as its "largest record", which nit 1 now refuses. Branch `p16-w2`, not merged, not pushed: `9530d6d` (patch 0023),
`e4c0d0a` (test app). `<MAIN>` = the main checkout. Line numbers are those of the patched source.

## The fixes (all only while the network is handed to the host)
| what | where | change |
|---|---|---|
| N1 spectator hears only the host | `nwm_uds.cpp:270`, HandleEAPoLPacket, spectator branch | the host broadcasts its node map after it takes a spectator in |
| N2 the others never learn who left | `nwm_uds.cpp:617`, end of LazpyRemoveNode | the host broadcasts the node map, then the node list (the existing EAPoL-logoff frame) |
| N3 named size of app data | `lazpy_net.cpp:173`, GoodSecureData | the named size must be 14 to 1492 (14 + 0x5C6) and fit in the record |
| Nit 1 oversized beacon: **in** | `lazpy_net.cpp:228`, GoodData | a beacon is 12 to 1024 bytes. The largest the core can make is 795 (16 seats, 200 app bytes; more stops at its own asserts) |

Two things beyond the re-check report:
- `nwm_uds.cpp:385`: a connected client keeps changed-node bits its game has not read yet. Without it, two nodes leaving in one step
  showed only the second (model: mask 8; now c).
- Nothing is sent when a spectator leaves: nothing changes for the clients, and the list would only raise an empty event.

Nits 2 and 3 stay as they were. No serialized type changed, no new export.

## Step 1 answers
**(a) Can the list reach a client still connecting, or a spectator, and do harm? It can reach both; no harm found.**
- Connecting client: ignores it, because its client address is still zero and does not equal its own. Only an all-zero own address given
  to `lazpy_net_enable` would match, and the host C code does not check for that.
- Not connected, or a host: ignores it.
- Connected spectator: takes it and gets the right count, mask and names. Its node id is untouched.
- An ejected client gets its deauthentication first, so it has already left when the map and list arrive.

**(b) Is there an order in which count and map never disagree for longer than a frame? Yes: map first, then list.** Both go out in one
function, under one lock, into the same outbox, so they leave in the same take and no guest code runs between the two puts. Model case
`steps`: count and map agree after every step. This holds only if the caller hands over all records of one take, in order.

## Rows (Mac, own test app, own driver)
| row | new core | old core |
|---|---|---|
| G1 host, joiner, spectator | pass: S hears A 63 and B 63 packets, 0 missing; status 10, node id 0 | **red**: S hears A 63, B 0 |
| G2 third node leaves | pass: B shows 2 nodes, mask 3, in the same frame as the host (304) | **red**: B stays at 3 nodes, mask 7 |
| G2 sends | to the gone node `C90113FA`, then to node 1 `0`; the host hears that one, 0 missing | same codes |
| G3 app data, named size | 0, 13, 1493 refused (-3); 14 and 1492 taken; good packets go on, 0 missing | **red**: 13 is taken, then the game's pull fails (`E10113E9`) and it hears nothing more |
| G3 beacon | 11 and 1025 refused; 12, 795, 1024 taken | 1025 is taken |
| F1, F2, R1 (1 and 4 frames), R4, R5 (both), R8 | pass | not run again |
| R7 wrong calls | **failed at first**, passes with the changed row | **red** on the 4096-byte beacon only |

- **R7:** first run `good records [1, -3]`, everything else as before (kept as `rnew/r7.first.out`). The row now uses a 4096-byte
  deauthentication as the largest record and also requires -3 for a 4096-byte beacon. The host C code still allows 4096 bytes for any
  type, so such a beacon now passes its check and gets -3 from the core.
- The named size 1493 was not run on the old core, because it can write past the game's buffer there.
- R5 has no pass line in the driver: its numbers were read, and they equal the last round's line for line (so do R4's). Moved once per
  4 frames, the outbox overflows and the 600 flood packets are lost (81 of 681 arrive); moved every frame, 683 of 683 arrive.
- **Model with the real function bodies, ASAN and UBSAN:** no error. All old cases unchanged; with the network not taken, the four
  cases run (control, gone, spec, twogone) behave as before.

## Test app options (role.txt), for W5b
- `spec=1` (joiner): joins as a spectator; only listens, node id 0, never sends.
- `to=N` (1 to 3) with `to_at=N` (turns after linking): one packet to node N alone, one turn later one to node 1. Log line for each:
  `to node=<n> counter=<c> rc=<hex>`. Only a send that worked uses up its counter; `rc_last` holds the last code.
- `big=1`: pulls with room for the largest packet instead of 256 bytes.
- Without them: `g_uds` (164 bytes) and the log are equal to the app of 72e22c5 in 6 pairs (plain, eject, quit, flood, id and seats,
  unknown word). The committed source rebuilds to the tested `.3dsx`, byte for byte.

## What USING must say
- A send to a node that left fails with `C90113FA`; it does not vanish. In the short gap before the host has seen the leave, a send still
  returns 0 and goes nowhere. Success never means "arrived".
- When a node leaves, the other clients are told: count, mask, changed nodes and the status event, one exchange after the host.
- Hand over all records of one take, together and in order.
- `put` refuses (-3) app data that names a size outside 14 to 1492, and beacons over 1024 bytes.

## Not proven
- Real consoles: nothing here ran on hardware, and what a real console returns for a send to a node that left is unknown.
- A real game that uses spectators or reacts to a failed send; a link that loses or splits records.
- Two nodes leaving in one step, a spectator leaving, and a client connecting while a node leaves: model or code reading only.
- Windows and Linux builds. Main's 0000-0022 + the on-0022 version + 0025 applies cleanly, but that tree was not compiled.
- A beacon scan buffer smaller than 0x4000 can still be overfilled by 15 beacons of 1024 bytes.

## Patches, core, sha256
- `core/patches/0023-lazpy-net.patch`: 0 rejects, 0 fuzz alone and with 0025; equals the built tree.
  `4bd0c5b99542d3e636e40f5cc568d09752a097ea3c0ef4bffbd2748afd70591e`
- `<MAIN>/runs/p16/fix/0023-lazpy-net.on-0022.patch` (overwritten; old one is `fix2/old.on-0022.patch`): differs from the branch's only
  in `CMakeLists.txt` and `libretro.osx.def`. `7a9088fc6790170b0aca65904fc1902ad5683c6ba7297109eab0f19ebd964ff0`
- New core `<MAIN>/runs/p16/fix/fix2/azahar_lazpy_libretro.dylib`, 16 lazpy names.
  `eb7874decc2f31dce60bad79142a259ad896bb8d2b9e62c1842a5176afe4f42f`
- `<MAIN>/runs/p9/devcore-mac` holds the final source and build. The new core there is
  `build-core/build/bin/Release/azahar_libretro.dylib`; `build-core/azahar_lazpy_libretro.dylib` beside it is a different, older file.

## Left for main
- Merge; the USING lines above; a storage-map row for `runs/p16/fix/fix2` (about 41 MB, mostly the core).
- Scripts, results and notes stay in `runs/p16/fix/fix2`. Throwaway source copies, model binaries and the old app are removed, the lock is
  released, nothing of this lane is running.
