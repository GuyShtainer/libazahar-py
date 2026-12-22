# Lane W2: core patch 0023, local-wireless packets go to the host

Verdict: done. The patch is built, R1-R9 pass, the gate is green, all three planted faults were caught. One of them (a)
was **not** caught by the check as the brief words it; see "Planted faults".

Paths are relative to the main checkout. `<OUT>` = `runs/p16/w2`, `<DEV>` = `runs/p9/devcore-mac`.

## Commits (branch p16-w2, base 23b77aa, not merged, not pushed)
- `bae8334` core: patch 0023 hands local-wireless packets to the host
- `a639252` core: patch 0023, say what an ejected client really runs into (one code comment)

Only file: `core/patches/0023-lazpy-net.patch`, 540 lines, sha256 `6c357c72...3524215`. It applies with fuzz 0 and no offset
message to the clean tree (0000-0020), alone and followed by 0025; the second result equals the tree that was built.

## Rows, on the clean full build (`<OUT>/final/`; R9 on the red build)

| Row | Result | Numbers |
|---|---|---|
| R1 step 1 | PASS | 900 frames, both at stage 4; 132 and 133 counters heard, missing 0, bad 0, crc right. Largest packet 672 data bytes (692 with its head). 300 frames/s (196 on the first build, with the Mac under heavy load) |
| R1 step 4 | PASS | 130 and 131 counters, missing 0, bad 0, crc right. 209 frames/s (310 on the first build). The speeds are only as good as the load at the time |
| R2 together | PASS | joiners are nodes 2 and 3, host bad 0; every copy hears both others, 132-133 counters, missing 0 |
| R2 third at frame 200 | PASS | nodes 2 and 3; nodes 2 and 3 hear each other, 109 counters each way, missing 0 |
| R3 quit_after=300 | PASS | the joiner reads status 3, reason 4, one frame after the host's packet was taken |
| R4 eject_at=300 | PASS | the same after 1 frame; the host counts 1 node after 1 frame and 2 again later; second join 24 frames after the eject; joins 2; 79 and 80 new counters, missing 0 |
| R5 step 4, one take a step | PASS | -4 exactly once (frame 172), then takes work again; the 600 flood packets are the ones lost |
| R5 step 1 | PASS | no -4, missing 0, at most 272 packets in one frame |
| R6 nothing enabled | PASS | host and joiner alone: log and `g_uds` equal to the lazpy.4 core's; every take 0 bytes |
| R7 | PASS | enable while open: -2, state unchanged, the outbox stays empty. enable(NULL) in a connected pair: 0 and 0, both ran 300 more frames, still connected, sent counters rising. Also: too small a buffer gives -3 and loses nothing; the four bad records give -3 each; put with nobody listening gives 1 |
| R8 state of the lazpy.4 core | PASS, **not refused** | a state from before wireless was opened, and one with a network open: both load and run 60 frames, `g_uds` then equal to the same state run on the lazpy.4 core. The first one can then enable and open a network |
| R9 Download Play stays off | PASS | after a straight `Initialize` and one `SendPacket`: 0 bytes; after the app's own call: one packet (23 bytes) |

R7 and R9 each printed FAIL once before that. Both times the core's answer was right and my throwaway driver expected the wrong
value of `lazpy_net_state` (the brief's own order: open by anyone, then open by the guest). I fixed the driver and ran again.

## Planted faults (one red build, switches in the tree only, gone again)

| Fault | Result |
|---|---|
| (a) no node removal in `EjectClientHLE` | **SURVIVED the brief's check** ("R4 has no second join"): the second join does come. **RED** with a tighter R4: host at 1 node after 320 frames instead of 1, second join after 342 instead of 24 |
| (b) `guest_session = true` in `Initialize` | RED: R9 has 23 bytes waiting |
| (c) no address test in `Connecting` | RED: R2 together has two copies with node id 2; host bad 132 |

Why (a) survived: the brief says the ejected copy is refused "for good". It is not. Its first try to join gets no answer and times
out after 300 frames, then it signs off, the host drops it, and the next try works. The removal is still needed (5 s of silence, and
a host that counts a client it threw out). A test for this must check **when**, not only that `joins` gets to 2.

## Gate, word for word
    PASS keyblob all f1 checks hold
    PASS symbols.ours the 25 retro_* names plus the 12 lazpy_* names
    PASS symbols.stock exactly the 25 retro_* names
    gate_f2: 0 FAIL, gate_c.failed 0
    4 passed, 9 warnings in 65.10s (0:01:05)
- `gate_f2` exit 0. "the 12 lazpy_* names" is fixed text, the core has 16. Checked: without `--extra-names` it FAILS and names my
  four; with a made-up fifth name it FAILS as missing.
- `tools/docs_check.py`: exit 0, no FAIL. `git status` of the spike worktree: still empty.

## Builds
- Full build, LTO off: 10 min 23 s (14:47:42 to 14:58:05). sha256 `e9d7989a...c3be8`, in `<OUT>` and `<DEV>/build-core`.
- The small builds took 1 to 2 minutes each.
- `<DEV>` is left built with 0023 + 0025, nothing planted (searched). It now also has a `tests` folder, for the gate.

## Clash with 0021 (measured: 0021 as on main 77e8c33, then a dry run of 0023)
Three hunks are refused; everything else in 0023 applies, some of it perhaps with offsets later.
- `CMakeLists.txt`, hunk 2 of 2: `lazpy_debug.h)` becomes `lazpy_debug.h`, `lazpy_net.cpp`, `lazpy_net.h)`. 0021 puts its two camera
  lines just above, so only the context differs. (Hunk 1, my "Modified by" line at the top, applies.)
- `libretro.osx.def`, hunk 1 of 2: the "Modified by" line 3 that lists every export. 0021 changes the same line.
- `libretro.osx.def`, hunk 2 of 2: four names after `_lazpy_watch`; 0021 adds `_lazpy_camera_frame` at the same place.
- 0022 does not exist yet, so its clash is not measured; by its brief it touches the same three places.

## What W3 (host) needs
- Record head, 20 bytes, little-endian: u32 size, u8 type, u8 channel, src[6], dst[6], u16 zero; then the data. `take` gives many
  records in a row, `put` takes exactly one.
- `take`: -3 = buffer too small, nothing lost, `*len` is the size needed. -4 = something was dropped since the last take; the outbox is
  emptied and the mark cleared, so **everything** waiting is gone, not only the packet too many. Limits: 512 packets or 1 MiB.
- `put` tests the record first (-3), then whether anyone listens (1). A 1 is normal while the other app has not opened wireless.
- All four belong between two `retro_run` calls on the thread that runs the core.
- `enable` must come before the app opens wireless (-2 after that), and after the core runs (-1 before).
- A loaded state always has wireless closed: Azahar does not save the open flag or the connection status (upstream, the same on
  lazpy.4). The app in it believes it is connected and gets errors. This is what the save refusal must prevent.
- The switch and the address live in the process, not in a state: loading one leaves them on.

## What W5 (Python) needs
- Hand packets over after every frame. With one take per 4 frames a burst of 600 overflows; with one per frame the most was 272.
- The sender's address is always the enabled one, whatever `mac.txt` says (the runs used a different one there). Every copy needs its own.
- `enable(NULL)` does not put the old address back in the shared page, and a connected copy goes on believing it is connected.
- Host leaves or ejects: the client sees it one frame later. But the **other** clients are not told that one left (upstream gap), a
  client that is still connecting when its host goes waits out its 300 frames, and an app that only calls `udsExit` tells nobody.
- Only pass on records that came from a copy's `take`: Azahar does not check the size of a NodeMap packet's contents.

## Differences from the brief
- One more public function in `nwm_uds.h`, `LazpyConnection`: `lazpy_net_state` cannot use `GetConnectionStatusHLE`, because that call
  clears the `changed_nodes` the app is waiting for.
- A broadcast eject removes the **connected** clients only. One that is still connecting ignores the packet, so it is kept.
- The brief's "refuses the ejected copy for good" is wrong, as above.

## Not done here
- Nothing ran on the PC and nothing with 0021 in the same core.
- An app that opens wireless through the older call (`InitializeDeprecated`) was not run; it got the same one line.
- No test in the repo covers the patch yet: the driver is throwaway, in `<OUT>`.

## Lines for the main loop
`core/README.md`, before the 0025 row:

    | `0023-lazpy-net.patch` | Local wireless through the host: `lazpy_net_enable`, `lazpy_net_take`, `lazpy_net_put`, `lazpy_net_state`. What the app's wireless service sends waits in an outbox (512 packets or 1 MiB) and the host hands in what other copies sent (`src/citra_libretro/lazpy_net.cpp`). While enabled, a client learns that its host left or ejected it, an ejected client can join again at once, and clients that join together get their own node ids. Off until enabled; Download Play never uses it; the state format is unchanged |

`docs/storage/in-use.tsv` (tab-separated):

    runs/p16/w2	laz-1620 lane W2: core with patch 0023, throwaway driver, row and gate logs	2026-12-22	laz-1620 done

This lane does not hold the lock, no process of it is left, and the run folders, the red core and the saved sources are deleted.
