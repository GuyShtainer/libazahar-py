# Phase 39: random play that hunts crashes (item laz-3900, for 1.13.0)

Rev 1, 2026-12-28, after one opus review (`docs/reviews/p39-review.md`: GO WITH CHANGES, all taken). Facts: `docs/research/hunt-trial.md`.

## 1. What and why
One command plays an app at random from its saved states and reports what broke, with the shortest steps that repeat it. The trial found nothing in two
healthy apps, so its worth is on fresh builds: run after a change, or overnight. No new core, no new host, no ABI change.

## 2. The command
`python -m libazahar hunt LIB.ini [STATE ...] [--sessions 24] [--frames 3600] [--seed 1] [--copies 2] [--keys A,B,...] [--no-touch] [--elf FILE] [--out DIR]`
and `python -m libazahar hunt LIB.ini --replay FOLDER`.
- `LIB.ini` is a state library (1.12.0). Its states are the start places; an old state is made again first, by the library's own code. No new file format.
- Session i takes state i mod n and seed S+i. Same command, same sessions. `--copies` obeys the machine's slots.
- `--elf`: default the `.elf` beside the app when there is one. The report says when no symbols were used.
- Exit 0 nothing found, 1 findings, else the CLI's present codes. Output: one line per session, `DIR/report.md`, one folder per finding.
- `--replay`: exit 1 while the finding still fails, also when it fails with another key (it says so); 0 when nothing fails.

## 3. Design (`python/libazahar/hunt.py`; the command in `_hunt_cli.py`)
1. **Moves.** A seeded generator gives a list of events. An event is a piece of step text for `compile_steps`: press, chord (two different keys), mash
   (repeated press), circle, touch, a drag along one straight line, each with its wait. Its length is what `compile_steps` says. Weights as in the trial.
   HOME and the power button are never used.
2. **One runner** for session, shrink and replay: release all input (`Buttons(0)`, `Touch.up`, circle and C-stick centred) **before** `load_state`; compile the
   whole text; run it in 300-frame pieces with `exact_inputs=True, stop_on_fault=True`. The emulator is closed, or a load fails: open a new one from the state.
3. **Ends.** Finding: `fault`, `guest_error`, `guest_break`, `HostTimeout`, `HostCrashed`, `stuck`. Listed, no finding: the app closed itself; when sessions
   end so and START was in use, the report names `--keys` without START. `SlotTimeout`, or a state that cannot be made, ends the command.
4. **`stuck`** = 4 equal pictures 300 frames apart although events were sent, and still equal after B, A, START, each direction and a tap, 30 frames each,
   only those that `--keys` and `--no-touch` allow. The report says "looks stuck": a still screen that ignores all of these reads the same.
5. **Same finding?** Sessions with one key are one finding; the first is kept.
   | End | Key: the kind and |
   |---|---|
   | `fault` | symbol of `fault.pc` |
   | `guest_error`, `guest_break` | symbol of `PC` in the first report `host.log` got in this run; `LR` when that symbol starts with `svc`; no report: the message without its numbers |
   | `stuck` | start state and the digest of the still picture |
   | `HostTimeout` | start state |
   | `HostCrashed` | signal or exit code |
   Never from `backtrace()`: without a thread it names the wrong one. No ELF: the address.
6. **Shrink** (`fault`, `guest_error`, `guest_break` only). First the empty list of the same length; then cut all after the failure; then drop halves, quarters,
   ... single events (ddmin). A dropped event becomes a `wait` of its length; a last pass tries to remove waits. A candidate stays only when the key is the same;
   none is run twice; 60 runs at most. The final list runs once more in a new `Emulator(state=)`; if it does not fail there, the uncut list is kept and
   marked. `stuck`: cut after the first equal look, confirm once. `HostTimeout`, `HostCrashed`: confirm once.
7. **A finding's folder:** `steps.txt` (state + steps), `host.log`, both screens before and at the failure, the place in the code and the app's threads. After
   `HostTimeout` or `HostCrashed`: steps, log and the last look's pictures.

## 4. Compare two builds
Out of 1.13.0 unless gate **G2** passes: 0 of 12 seeds `apart` between two builds with no visible change (a wrong "apart" in every second run and nobody reads
the report twice). `apart` = 2 looks in a row, 300 frames apart, whose picture is in none of the other build's 9 pictures around that look. M1 so far, without
`exact_inputs`, wild moves: 4 of 6 for both older builds, so it fails there. The last try is gentle moves (12 frames or more) with `exact_inputs`; the numbers go in the item.

## 5. Steps
| Step | What | Who |
|---|---|---|
| A | M1, gate G2 | main loop, done |
| B | sections 2 and 3; `fault_keys=` in testapp-probe; tests; a section in `docs/USING.md` | one sonnet lane |
| C | one opus as-built review, fixes; one hand run each on Gen3D and the port; then the release phase | opus, main loop |

## 6. Test plan
| # | Behaviour | Input | Tool | Pass | Red |
|---|---|---|---|---|---|
| H1 | same seed, same events; the empty list first; shrink reaches the known smallest list; keys; `SlotTimeout` is no finding; a closed emulator is opened again; a still picture that reacts to START is not `stuck` | a stand-in runner that fails when events 7 and 19 are both there; a recorded `host.log` report with `PC` in an `svc` wrapper | fast pytest | equal; exactly 2 events left; key from `LR` | shrink keeps a candidate with another key; START left out of the extra presses |
| H2 | found, shrunk, replayed | testapp-probe with `fault_keys=` L and R together, storing to address 4; 1 session, 600 frames, `--keys L,R`, a seed known to hit | one live test | one finding in `probe_fault_here`, one chord left, replay exits 1 | the release before `load_state` left out |
| H3 | a hang is reported | testapp with `sys=1` and `hang=` after the start state's frame, 1 session | one live test | `stuck` | the equal-pictures rule left out |

**Size.** Too narrow? Each end path runs once; `HostTimeout` and `HostCrashed` have their own tests, here only H1 reads them. A load after a `guest_error` in
one emulator is unproven, and rule 3.2 makes the answer harmless. Overkill? No healthy run in the suite: the two hand runs are that. H2 and H3 stay under a
minute together. They run on the Mac and in the PC's fresh-clone check; GitHub's runners have no devkitARM, so both skip there and go on the `winlive`
list of `tools/skips_check.py`. Each runs once in the lane, once on the final tree.

## 7. Risks
| Risk | Answer |
|---|---|
| Finds nothing on healthy apps | said in the guide; one session costs seconds; a planted fault proves it works |
| `stuck` on a still screen | wording, and the picture's digest in the key |
| Random play saves over the game | every session has its own card from the state; the source is never written |
