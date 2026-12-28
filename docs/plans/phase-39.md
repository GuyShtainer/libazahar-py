# Phase 39: random play that hunts crashes, and compares two builds (item laz-3900, for 1.13.0)

Rev 0, 2026-12-28. Facts: `docs/research/hunt-trial.md` [T]. Places marked [check] are for the review to confirm in the code.

## 1. What and why
One command plays an app at random from its saved states and reports what broke, with the shortest steps that repeat it. The trial found nothing in two
healthy apps, so its worth is on fresh builds: run after a change, or overnight. The same sessions can also compare a new build with the old one, which
says something even when nothing crashes; that part ships only if its false alarms are few (gate G2). No new core, no new host, no ABI change.

## 2. The command
`python -m libazahar hunt LIB.ini [STATE ...] [--sessions 24] [--frames 3600] [--seed 1] [--copies 2] [--keys A,B,...] [--no-touch] [--out DIR] [--against OTHER.3dsx]`
- `LIB.ini` is a state library (1.12.0). Its states are the start places; an old state is made again first, by the library's own code. No new file format.
- Session i takes state i mod n and seed S+i. Same command, same sessions. `--copies` obeys the machine's slots.
- Exit 0 nothing found, 1 findings, else the CLI's present codes. Output: one line per session, `DIR/report.md`, one folder per finding.

## 3. Design
1. **Moves** (`python/libazahar/hunt.py`, pure). A seeded generator gives a list of events, one after another: press, chord, mash, circle, tap, drag, each
   with its wait. Weights as in the trial. HOME and the power button are never pressed. An event prints as steps of `emu.do` [check: chords, circle and drags].
2. **Ends.** Finding: `fault`, `guest_error`, `guest_break`, `HostTimeout`, `HostCrashed`, `stuck`. Not a finding, but listed: the app closed itself.
   `stuck` = 4 equal pictures 300 frames apart although events were sent, and still equal after B, A, START, each direction and a tap, 30 frames each. The report
   says "looks stuck": a still screen that ignores all of these reads the same.
3. **Same finding?** Key = kind + function. `fault`: the symbol holding `fault.pc`. `guest_error`, `guest_break`: the first sure frame of the thread that
   stopped. `stuck`: kind + start state. Without an ELF: the address. Sessions with one key are one finding; the first is shrunk.
4. **Shrink.** Replay once to confirm; cut everything after the failure; then drop halves, quarters, ... single events (ddmin), each candidate a run from the
   start state in the same emulator (`load_state`). A dropped event leaves its time as a wait; a last pass tries to remove the waits. Keep a candidate only when the
   key is the same. Limit 60 replays; the best so far is always a list that failed. Ideas from our sibling's shrinker (GPLv3, ours), written anew.
5. **A finding's folder.** `steps.txt` (start state + steps), both screens before and at the failure, the place in the code (3.3) and the app's threads,
   `host.log`. `hunt LIB.ini --replay FOLDER` runs it again: exit 1 while it still fails, 0 when fixed.
6. **Compare** (`--against`). The library's steps make the states for the other build in its own folder [check: app override]. Both play the same sessions
   without shrink. A look every 300 frames; when unequal, the other build's 4 frames either side are tried. Equal there = `timing`. A session is `apart` when 2
   looks in a row have no equal frame. The report gives the first such look, side by side with the difference. It calls it "apart here", never "a fault".

## 4. Steps
| Step | What | Who |
|---|---|---|
| A | M1: on the trial's three builds, 6 seeds, how many sessions are `apart` by rule 3.6; again with gentle moves (holds of 12 frames or more, 12 between) | main loop, trial scripts |
| B | moves, ends, key, shrink, command, replay; `fault_keys=` in testapp-probe; tests; `docs/USING.md` section | one sonnet lane |
| C | compare, only if G2 is met | same lane |
| D | one opus as-built review, fixes, then the release phase | opus, main loop |

**G2:** at most 1 session of 6 `apart` between the two builds with no visible change. Else compare is left out, the numbers go in the item, and 1.13.0 is the hunter.

## 5. Test plan
| # | Behaviour | Input | Tool | Pass | Red |
|---|---|---|---|---|---|
| H1 | a seed always gives the same events; events to steps and back; key; shrink reaches the known smallest list and never returns one that did not fail | made lists, a stand-in runner that fails when events 7 and 19 are both there | fast pytest | equal; exactly 2 events left | shrink keeps a candidate with another key |
| H2 | found, shrunk, replayed | testapp-probe, `fault_keys=` L and R together: the app stores to address 4 | one live test | one finding in `probe_fault_here`, one chord left, replay exits 1 | the key in 3.3 taken from `backtrace()` |
| H3 | a hang is reported, a healthy run is not | testapp with `hang=`, and without | one live test, 2 short sessions | `stuck`; none | the extra presses left out |
| H4 | compare sees a change and no change (step C) | testapp against itself, and against a copy built with one other colour | one live test | no `apart`; `apart` at the first look | the 4-frame search left out |

**Size.** Too narrow? Each end path runs once; `HostTimeout` and `HostCrashed` have their own tests already, here they are only read. Overkill? No second app
in the suite: Gen3D and the port are one hand run each on the final tree. Edge cases left out: Ctrl-C, full disk. H2 to H4 stay under a minute together.
Each runs once in the lane, once on the final tree; GitHub's Windows jobs run them there, no extra PC job.

## 6. Risks
| Risk | Answer |
|---|---|
| Finds nothing on healthy apps | said in the guide; one session costs seconds; a planted fault proves it works |
| `stuck` on a still screen | wording; `stuck` alone never shrinks for more than 20 replays |
| Runs walk apart on a press near a game frame's edge | M1, gentle moves, G2 |
| Random play saves over the game | every session has its own card from the state; the source is never written |
