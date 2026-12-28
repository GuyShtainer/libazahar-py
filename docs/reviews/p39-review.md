# Review of phase 39 (random play that hunts crashes), Rev 0

2026-12-28. Read-only: code and records read, no emulator started, no test run. "Inferred" marks what was not measured.

**Verdict: GO WITH CHANGES.** The hunter is buildable on what exists. Findings 1 and 2 must be in the plan before the lane starts; 3 to 9 change
what the lane builds or tests.

## The [check] places and the design rules, answered
| Question | Answer |
|---|---|
| Chords | Yes: `press L+R 4`, `hold L+R 4` (`_live_steps.py:141-243`) |
| Circle pushes | Yes: `circle X Y N`, back to 0,0 after N |
| Drags with several points | **No.** `drag X1 Y1 X2 Y2 N` is one straight line and always lifts. The trial's drags had 2 to 6 random points. See 4 |
| Frame for frame | Only if the moves are step text from the start and run with `exact_inputs=True`. See 4 |
| States for another app | Yes, if **both** `app=` and `folder=` are given to `StateLibrary` (`library.py:160-170`, `477`). With `app=` alone the folder is the first app's, its states count as "the app was rebuilt" (`library.py:545`) and are made again in place |
| `load_state` = `Emulator(state=)`? | The restore is the same code (`host/state.c:596`, `615`, both `restore_apply`). **The held input is not.** See 1 |
| Loadable after a fault? | The emulator stays open and runs on after a fault (`tests/python/test_fault_live.py`). A load after a `guest_error` or a hang is measured nowhere. See 3 |

## Findings

### 1. BLOCKER: the failing keys stay held across `load_state`, so shrinking lies
After a fault the steps' tail is not applied and the last input stays held (`emulator.py:1074-1075`). `load_state` keeps held input (`USING.md:1088`;
`tests/python/test_determinism.py:94`, `test_held_input_across_load_state`). `do` then compiles on top of that mask (`emulator.py`, `compile_steps(text, held=...)`).
So after a crash on L+R every candidate starts with L+R down, even an empty one, and the shrinker returns a list that does not fail by itself. The trial's
`m1.py` already clears the input after a load; plan 3.4 does not say it.

**Change to 3.4:** before each `load_state`, `set_input(buttons=Buttons(0), touch=Touch.up, circle=Circle(0, 0), cstick=CStick(0, 0))`. Run the final list
once more in a new `Emulator(state=...)`, the way `--replay` does; that also covers the NAND, which a state does not hold. If it does not fail there, the
finding is kept with the unshrunk list and marked so. **H2's red check becomes: this release left out.**

### 2. BLOCKER: "the first sure frame of the thread that stopped" cannot be read as planned
The batch result names no thread for `guest_error` and `guest_break` (`host/run.c:342-353`: flags set from the message). `backtrace()` without a tid falls to
the last debug stop, else core 0's current thread (`emulator.py:1969-1979`). That is how both planted faults in the trial came out as
`svcArbitrateAddress...`. Used as a key, different crashes become one finding and all but the first are hidden.

What does exist: `host.log` holds the whole report, with `Thread: NAME (ID: n)` and the registers including `LR` and `PC`. The result's message is cut at 256
bytes (`host/azhost.h:67`), which ends around R6, before the PC.

**Change to 3.3:** for both kinds the key is the symbol of `PC` in the first report `host.log` got during this run. When that symbol is an `svc...` wrapper
(always so for `svcBreak`, else every panic is one finding) use the symbol of `LR`. No report: kind + the message with its numbers removed.
Also give the two kinds that have no key in the plan: `HostTimeout` = kind + start state; `HostCrashed` = kind + signal or exit code.

### 3. SHOULD: "in the same emulator" needs a way out
After `HostTimeout`, `HostCrashed` and a guest exit the Emulator is closed (`emulator.py:1206-1217`; USING section 8). After a guest error or a hang the load
first drains the guest and can fail with "drain timed out" (`host/state.c:498-514`). If the card was already replaced, the instance is dead (`state.c:615-617`).

**Change to 3.4:** one rule. The emulator is closed or a load fails: open a new one from the start state and go on. `HostTimeout` and `HostCrashed` are
confirmed once and not shrunk (each `HostTimeout` replay costs the whole timeout, 30 s by default). **Change to 3.5:** their folders hold the steps, `host.log`
and the pictures of the last look; there are no threads or screens to read any more.

### 4. SHOULD: the moves must be step text from the start, with one runner for all
Frame costs differ per step: `press K N` takes N+1, `hold K N` takes N, `touch` N+1, `drag` N+2, `circle` N. Events converted to steps afterwards shift by a
frame here and there. The trial ran without `exact_inputs`, where a change lands on its frame or the next one (USING section 4).

**Change to 3.1:** an event *is* one or more steps, and its length is what `compile_steps` says. Drag = one straight line. Mash = repeated `press`. A chord
is two **different** keys (`random.sample`; the trial's `choices` can pick one key twice). Session, shrink and `--replay` use one function: compile the whole
text, run it in 300-frame pieces with `exact_inputs=True, stop_on_fault=True`. A dropped event becomes `wait` of the same length. H1's "events to
steps and back" then falls away: there is nothing to convert. **M1 should be run with `exact_inputs=True`** too, or it measures another tool than the one built.

### 5. SHOULD: a busy machine would be reported as a finding
`SlotTimeout` is a `HostTimeout` (`errors.py:184`), and 3.2 lists `HostTimeout` as a finding. The CLI already has to except it (`_cli.py:392`).
**Change to 3.2:** `SlotTimeout`, and a state that cannot be made, end the command with the CLI's present codes and are never findings.

### 6. SHOULD: H2 and H3 do not prove what they say, and GitHub does not run them
- **H2, probability.** L and R together at random, with all keys, is well under 1 % of the moves. Give the test `--sessions 1 --keys L,R` and a seed known to hit.
- **H2, still picture.** The probe app draws nothing (`testapp-probe/source/main.c:150-161`), so four looks without a fault are `stuck`. Keep the
  session at 600 frames; then no change to the app's drawing is needed.
- **H3, the hang.** `hang=N` acts only while `home`, `bp`, `watch` or `sys` is on (`testapp/source/hooks.c:258`). The control file needs `sys=1`, and N must lie
  after the start state's frame.
- **H3, the red check.** "The extra presses left out" stays green: a hung app is `stuck` with or without them. Prove that rule in H1, with a stand-in whose
  still picture changes on START: no finding. H3's own red: the equal-pictures rule left out.
- **GitHub.** `probe_app` and `source_app` are optional there because a runner has no devkitARM (`test-windows-live.yml:80`), and the released test app has no
  `hang=` (`tests/python/test_p30_calls_live.py:56`). H2 and H3 **skip** on every runner. Correct the "Size" paragraph: they run on the Mac and in the PC's
  fresh-clone check, and their skips go on the `winlive` list or `tools/skips_check.py` fails.

### 7. SHOULD: `stuck`
- The extra presses must obey `--keys` and `--no-touch`; a user who leaves out START does so for a reason.
- Key = kind + start state puts a real hang and a harmless still screen in one finding. Add the digest of the still picture.
- Do not shrink it. Each replay needs over 900 still frames plus the extra presses, for a finding that may be no fault. Cut the steps after the first equal
  look, confirm once, stop. The "20 replays" row in section 6 goes.

### 8. SHOULD: shrinking starts with the empty list
A fault that needs no input (the trial's planted store, or a crash 200 frames after a state) otherwise costs a full ddmin and still ends with one needless
event. **Change to 3.4:** the first candidate is "no events, same length"; and a candidate already tried is not run again.

### 9. SHOULD: compare (step C) and gate G2
- **G2 is too loose.** 1 false `apart` in 6 is about 4 in every default run of 24, and nobody reads the report twice. Ask for **0 of 12** (12 seeds between two
  builds with no visible change), gentle moves, `exact_inputs`. Otherwise leave compare out, as the plan already allows.
- **The 4 frames either side cannot be "tried" after an unequal look:** the run has passed them. Take the other build's 9 pictures at every look, as `m1.py` does.
- Compare the two start pictures first. If they differ, name the state and skip it: every look after it would be `apart`.
- **H4:** a second build with another colour cannot be made on a runner. Change the bytes of a copy of the `.3dsx` in the test.

### 10. SHOULD: nothing says where the symbols come from
The library file has no `elf` key and `Emulator` reads symbols only from `elf=` or an app that is itself an ELF (`emulator.py:691-707`). Without them every key is an
address, and a rebuilt app gives new keys. **Change to section 2:** `--elf FILE`; by default the `.elf` beside the app when there is one; the report says when none was used.

### 11. NIT: two outcomes to word
- Many homebrew apps close on START. When sessions end that way, the report should say so and name `--keys` without START, or most of the hunt is lost unseen.
- `--replay` that fails with **another** key is not "fixed": exit 1, and say that it differs.

## Test plan, in one place
| # | Keep? | Change |
|---|---|---|
| H1 | keep | drop "events to steps and back"; add, with the stand-in: `SlotTimeout` is no finding, a closed emulator is opened again, the key from a recorded `host.log` report (`PC`, and `LR` under an `svc` wrapper), the empty list first, the still picture that reacts to START |
| H2 | keep | one session, `--keys L,R`, 600 frames, known seed; red = finding 1's release left out |
| H3 | half | only the hang; **cut the separate healthy run**: the looks before the hang already differ, and the two hand runs on real apps are healthy runs |
| H4 | only with C | patched copy, no second build |

Real path left unproven: a load after a `guest_error` in one emulator. No new test: finding 3's rule makes the answer harmless, and H1 covers the rule.

## Scope that can go with no loss to a user
Shrinking of `stuck`, `HostTimeout` and `HostCrashed`; drags with several points; the healthy half of H3; compare, unless it passes the stricter G2.
Keep `--replay`: `run --state --steps` can play the file, but does not make the state again after a rebuild.
