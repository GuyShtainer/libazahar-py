# laz-1620 spike (lane ws): do copies link when packets are handed over between frames?
Marks: [M] measured here, [I] inferred. Throwaway code. Machine load was 44-54 (other sessions) during every run, so speeds are rough.

## Verdict: PASS (at N=1 and N=4; the VBlank fallback was not needed)
A libctru app got through scan, connect and data with packets put between two `retro_run` calls, no hang, no timeout.

## What was built
- Dev core `runs/p9/devcore-mac`: its source already equalled patches 0000-0020 [M: `diff -rq` against a fresh unpack of
  src-nokeys.tar.xz + 0000-0020 showed no content difference; only build products (`mig/`) and two `.orig` files]. Its
  `build.inputs` still lists only 0000-0015 (stale record). Now also holds 0021; incremental build took about 1 minute.
- `core/patches/0021-lazpy-net-spike.patch`: outbox in `SendPacket`, `lazpy_net_enable/pending/take/put` (macOS def only).
  Record = type, channel, tx mac, dst mac, u32 length, data. No Download Play gate, no Windows export.
- `testapp-uds/`: role from `sdmc:/uds/role.txt`; host creates (2 nodes max), client scans every loop turn, connects; once 2
  nodes, both send a 32-byte counter packet per frame, pull up to 16, log frame/status/counters to SD, screen and a global
  `g_uds` struct. Builds clean with `-Wall -Wextra -Werror`.
- `tools/p16_ws_spike.py`: two Emulators in threads; step = N frames in both, take, sort by (frame, copy, order), put. Fixed
  MAC per copy via `mac.txt`. Spike-only worker ops `net_enable/net_take/net_put` in `python/libazahar/_worker.py` reach the
  core by `ctypes.CDLL(same path)` (no host change).

## Numbers [M]
| | N=1 (take every frame) | N=4 (take every frame, put every 4th) |
|---|---|---|
| host network up (first beacon sent) | frame 3-4 | 4 |
| client sees beacon (scan returns) | 39 | 40 |
| host sees client (connected) | 42 | 52 |
| first data | 43-44 | 56-60 |
| data after 600 frames, host rx / client rx | 557 / 558 | 544 / 548 |
Stage frames are read at step edges, so N=4 values are rounded up to a multiple of 4. The client's first scan call sleeps
about 18 frames; the beacon had been delivered at frame 10 (beacon every 6 frames, as designed).
- Repeat: two runs each of N=1, N=4, and N=4 with one take per step: packet log, both screens, `g_uds` struct, an 0x40000
  heap window + data page, and the SD log all hash identical [M]. Packet counts 1220 (N=1), 1203 (N=4).
  Hashes cover those regions only, not all guest memory.
- Check can fail: net off (never call enable): 0 packets, host stage 2, client stage 1 after 34 scans, no peer [M].
  The compare also failed for real before the fix below (beacon bytes differed).
- Speed, frames per second of each copy [M, load 45-54]: pair N=1 (per-frame take, one put per packet over the pipe) 115-135;
  pair N=4 with one take per step 130-150; one copy alone: run(1)+take per step 167-188, one run(600) 222-263. So a pair in step
  costs about 0.5x to 0.7x of one copy alone [M]; how much is the pair and how much the extra pipe round trips (about 2 per
  packet at N=1) was not separated [I].
- Save while connected: `save_state` of both copies after 600 frames gave k = 0 and 0 [M]. This app has no async work;
  a bigger k is not ruled out. Loading a saved state was NOT tried (design says UDS is not fully serialized).

## Findings that change the plan
1. **Console id is random per fresh folder and reaches the beacon** (encrypted node data, bytes 91-116 of the beacon). First
   runs differed only in beacon bytes (99 of 1220 lines). The guest never saw it here, but an app could. The group must start
   every copy from a saved `nand/` of its own (I used a golden copy per copy index, `runs/p16/ws/golden`); identical after that.
   The design's "console id in a fresh folder" caveat is real and costs one prep boot. Report section 1's "no random in nwm"
   holds for the nwm code; the randomness is in cfg (`GenerateConsoleUniqueId`).
2. The mac.txt that counts is `<sys>/Azahar/sysdata/mac.txt` (the worker's `--sys` plus `Azahar`), not `<sys>/sysdata`.
3. UDS data event fires once per signal. A step that queues several packets needs a pull loop until empty; gating on
   `udsWaitDataAvailable` per packet lost 3 of 4 at N=4 (136 of 552 received). Say so in USING.
4. Real op must batch: put all packets, run N, return result + packets tagged with their frame, in one round trip. The spike
   used one pipe request per put and per take. The outbox limit (1 MiB, error on overflow) is in 0021 but untested.
5. Delivery at the edge worked with the guest in any state seen (scan sleeping, connect waiting): no case of the
   "reply inside SendPacket" problem; the beacon-first connect handshake (types 2,3,0 then data) completed in order.
6. Not covered: three copies, Download Play gate, Windows export, group save/load, eject/destroy, ASSERT death of a worker.

## Files
Worktree `.claude/worktrees/p16-ws` (branch p16-ws). Outputs in main `runs/p16/ws/` (165 MB: run folders n1a.. m4b, golden/,
scripts build.sh locked.sh all.sh mem.sh). Mac lock released.
