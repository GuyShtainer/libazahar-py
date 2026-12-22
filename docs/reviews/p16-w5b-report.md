# Lane p16-w5b (laz-1620): the `Wireless` class

Built by an opus agent, stopped for a restart before its first emulator run; the main loop ran, corrected and landed it on
2026-12-22. Core: the rehearsal build of lazpy.5 (sha256 starts 70d118f8). Mac only. The Mac was shared: load 45 to 60 on 12 cores.

## What it is
`python/libazahar/wireless.py`: a link of 2 to 8 copies. Each step runs the same frames on every copy at the same time, then
the packets are put in one fixed order and handed over at the start of the next step. `Wireless` and `WirelessResult` are public names.

## Live tests (tests/python/test_p16_wireless_live.py, 16 tests, all green on their first run)
| Row | Measured |
|---|---|
| N1 | host open at frame 59, joiner linked at 97, first data at 100 and 64; 133 packets heard each way |
| N2a, N2b | two equal runs give equal packets (261 from boot, 285 from one saved lobby state) |
| N2b | copies started from one state both send that state's console id, not their own, and the link is whole |
| N4 | the host's quit is seen after 1 frame; an ejected member is back after 21 |
| N6 | a copy that crashes is named with its exit code; the other lives; no crash window |
| N10 | 731 packets heard, none missing; at most 272 sent in one frame, 64 taken per turn |
| N16, N17 | a full network lets one of two joiners in; a spectator hears both and sends nothing |
| N14 | a break in one copy keeps the link, and the packets of the cut step still arrive |
| N3 | a leave is seen after 3 frames (host) and 4 (node 2) |

## Planted faults
N1, N2a, N2b, N6 and N9 were red at once. Two survived, and both tests were too weak or the fault could not show:
- **N14** (drop the packets of the cut step): the step that was cut held only a beacon of the host, so nothing was lost. The
  test now starts 2 frames later and checks that the cut step held a data packet of the host.
- **N3** (a broadcast goes back to its sender): the core drops a console's own data by node id, so no app can see it. The fast
  test of the router catches that fault. The live fault is now "when all three are connected, node 2 misses every third data broadcast of the host".

Both corrected tests are green and both faults red (d000114): N14 "the cut step held no data packet of the host", N3 "7 missing".

## The gate
On 13b6a01 (main merged in), 18:25 to 18:47, load 45 to 59:
- Fast suite in three parts: 434, 440 and 525 passed, 19 skipped, 1 failed (below; corrected).
- The live file twice: 16 passed, 16 passed, 0 skipped.
- `test_p13_debug_live.py` 6 passed, `test_p15_open_frame_live.py` 3 passed. `docs_check.py`: 0 FAIL. Worktree clean.

One fast test failed once: `test_a_failed_start_leaves_the_held_slot_alone`. It is no leak. After a program start that fails, macOS
lets go of the child's copy of the lock 0.3 to 7 ms late (151 of 3974 tries, measured apart). The test now waits for it.

## Speed (shared Mac, so not a number to publish)
A pair at step 1: 660 and 177 frames/s; step 4: 612 and 1419; step 10: 368 and 411. One copy alone in one batch: 1235. The same
setting moved by up to 3.7 times within a minute. A bigger step links later: joiner at 97, 106 and 118 for step 1, 4 and 10.

## Behaviour the user guide should state (for lane W6)
- `stopped_by` is `"frames"` and `stopped` None when all frames ran. A stop on the last frame of a step counts as a whole step.
- After a cut step the next `run` first finishes it: it needs at least that many frames and takes no new inputs or shots for them.
- A frame that `Emulator.step` finished by hand has no shot. A debug step into the next step's frame holds that copy's packets
  until no frame is open, and feeds that frame's inputs late.
- When a guest exits, the packets of that step are in `packets` with a frame number above `frames`.
- Ctrl-C waits for the step and the link goes on; packets already handed over in that call are not returned.
- Joining a copy stopped inside a frame: "copy 1: a frame is open: run on first".
- Copies from one saved state share its console id; give copies their own ids by starting from boot when the app looks at them.

## Not proven
- Windows: N1, N2, N6, N9 (lane W6; N9 uses `lsof`, which Windows lacks). The shipped lazpy.5 core: step B's gates.
- A SIGKILL between the two boots that fix a new folder's console ids. That a deleted config is written again with fixed ids is
  measured (both copies).

## Kept
`runs/p16/w5b/keep/uds-lobby.state` with `RECIPE.txt` (not in git): a lobby state of the wireless test app.
