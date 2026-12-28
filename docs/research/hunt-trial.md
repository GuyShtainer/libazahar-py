# Crash hunter trial (laz-3900), 2026-12-28

Measured on the Mac, core lazpy.8, up to 4 copies, other work on the machine (no speed figure counts). Scripts and pictures: `runs/p39/trial/` (not in git).
A session: load a saved state, 3,600 frames of random presses, chords, mashing, circle pushes, taps and drags from one seed, a look every 300 frames.

| What | Result |
|---|---|
| Gen3D, one start state, 25 seeds | no crash, bad memory access or stuck picture; end screens in menus, bag, map, settings, a house, a game reset |
| A second app, a young port, one start state, 13 seeds | none either; end screens in dialogs, menus, the save prompt |
| Same seed twice (Gen3D) | same 12 pictures, same end |
| Planted store to address 4 at app frame 700 | caught, `stopped_by=fault`, frame 703 of the emulator |
| Planted hang at app frame 700 | caught as four equal pictures in a row |
| Cost | 10 to 35 s a session, nearly all of it frames; state boot included |

**The place in the code.** `backtrace()` with no thread named `svcArbitrateAddress` for both planted faults: the wrong thread. A finding must take the
function from `fault.pc`, and for a hang list every thread of the app.

**Two builds, same seeds** (second app, newest build against two older ones, seeds 2 and 3). Pictures at the 12 looks were not all equal, but they
became equal again later. For seed 2 the look was repeated within 4 frames either way:
- against one older build every difference went away: timing only;
- against the other, looks 1 to 4 stayed different, 5 to 12 did not. The picture shows the player half a step further, the room the same: a press
  landed on another game frame, so the runs walked apart and met again. It is not a change of the build. This false alarm is the main risk of idea 2.
