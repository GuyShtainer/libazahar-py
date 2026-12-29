# Roadmap 6: the seven ideas, versions 1.14.0 and 1.15.0

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-29 | opus planner | first version, from reading only |
| 1 | 2026-12-29 | opus planner | after one opus review (`docs/reviews/p41-47-review.md`: 7 blockers, 38 should-fix); all blockers taken; order as decided by the main loop. Nothing was built or run |
| 2 | 2026-12-29 | opus planner | a seventh idea, Old and New 3DS (`phase-49.md`, after its own opus review), and the fix for a crash it found |

[C] = checked at the place named, [A] = assumed. All seven ideas are in. Two are weak and say so: the explorer and the comparison may fail their first measurement;
each then ships in a smaller, named form.

## 1. Order
| # | Idea | Plan | Version | Why there |
|---|---|---|---|---|
| 1 | Explorer | `phase-41.md` | 1.14.0 | needs no new core; its screen rule and saved places are used by the comparison |
| 2 | Compare two builds | `phase-42.md` | 1.14.0 | needs the screen rule; makes the scene player that `speed` uses |
| 3 | pip install | `phase-43.md` | 1.14.0 | Python only; Guy's few clicks can happen meanwhile |
| 4 | Speed watch, part 1: draws, vertices, drawn frames, loading time | `phase-46.md` | 1.14.0 | works with today's core; the scene player plus a file |
| 5 | Finish Linux | `phase-47.md` | 1.14.0 **if** its steps A and B are green when round 3 starts, else 1.15.0 | needs no new core; never holds 1.14.0 back |
| 6 | Which code ran | `phase-45.md` | 1.15.0 | needs a core change |
| 4b | Speed watch, part 2: busy ticks | `phase-46.md` | 1.15.0 | needs a core change (three lines and an export) |
| 7 | Old and New 3DS, part 1: choose the console, refuse the other one's states, hunt on both | `phase-49.md` | 1.14.0 | Python only; the explorer, the comparison and `speed` take the model from it |
| 7b | Old and New 3DS, part 2: a thread on a core the console lacks gets an error; the New 3DS's fast mode | `phase-49.md` | 1.15.0 | two small core patches, in the same build |

If G1 or G2 is still open when phase 43 is audited, 1.14.0 goes out with what is ready; the rest follows in 1.15.0 at the latest, in its full or its fallback form.

## 2. Phases
| Phase | What | New core / host | Hours of work [A] | Basis [C, `docs/hours.tsv`] |
|---|---|---|---|---|
| 41 | explorer | no | 1.5-3 | the hunter, trial included: 1.88 |
| 42 | scene player, compare | no | 1.5-2.5 | the same kind; the gate is now 430 pieces |
| 43 | pip | no | 1-2 | phase 36, Python plus tools: 1.33 |
| 46, part 1 | `speed` without busy ticks | no | 0.5-1 | [A] player exists by then |
| 49, part 1 | choose the console | no | 1-2 | phase 36, Python plus tools: 1.33 |
| 47 | Linux | no | 1.5-3 | [A] mostly waiting for GitHub's machines |
| 44 | release 1.14.0, then TestPyPI and PyPI | carried core lazpy.8, host 13 | 1.5-3.5 | releases with a carried core: 1.39 (1.12.0), 2.87 (1.7.0) |
| 45 | which code ran | patch 0043 | 1.5-3 | [A] a third to a half of phase 30: 4.67 |
| 46, part 2 | busy ticks | patch 0044 | 0.5-1.5 | small patch |
| 49, part 2 | thread-core check, fast mode | patches 0046, 0045 | 1-2 | [A] two small patches, one red run on the PC |
| 48 | release 1.15.0 | lazpy.9, host 14 | 3-5 | releases with a new core: 2.24, 3.74; a third system on top |
Together 15-29 hours of work; side by side it takes less by the clock. 44 and 48 follow the usual release list and have no plan of their own.

## 3. Shared pieces, built once
| Piece | Built in | Used by |
|---|---|---|
| Test app: keys `rooms=`, `load=`, `fast=1`, builds `changed`, `shift`; probe app: key `thread_core=2`; all in **one commit before round 2** | step T | 41, 42, 46, 49 |
| Screen rule: cells, moving parts left out (`_screens.py`) | 41 step A2, right after G1 | 41, 42 |
| Scene player: steps from a saved place, looks, counters, JSON (`_scene.py`) | 42 step A | 42, 46 |
| States per build from one library file; moves, runner, findings | exist: `library.py`, `hunt.py` [C] | 41, 42, 46 |
| The console of a library (`lib.model`), and the check of a state's console | 49 step A | 41, 42, 46 |
| `fetch` in Python, one list of pins (`data/pins.json`) | 43 | 43, 47 |
| Test apps built in GitHub's job | 47 step A | 47; later the Windows and macOS live jobs |
| One core build: patches 0043 to 0046 together, host 14 | before 45 step C | 45, 46, 47, 49 |

## 4. Who waits for whom
```
41 A trial (G1) ─> A2 screen rule + T test app ─┬─> 41 B ──────────────────┐
                                                └─> 42 A player ─> G2 ─> 42 C ─┤
                                                         └─> 46 part 1 ────────┼─> review ─> audit ─> 44: GitHub 1.14.0 ─> TestPyPI ─> PyPI
43 A,B ─> 49 A (before 41 B and 42 A) ─────────────────────────────────────┤
47 A ─> 47 B ─ green when round 3 starts? ─> 47 C,D (else after 44) ───────────┘
49 C1 (M5 red on today's core) ─> 49 C2 (G7b, G7c) ─┐
45 A + 46 part 2 A (development core: G3, G4b) ─────┴─> one core build ─> 45 C ─> 46 part 2 C ─> review ─> audit ─> 48: 1.15.0
```
Hard edges: G1 before explorer code; G2 before the compare command; 43 A,B before 49 A; 49 A before 41 B and 42 A; G3, G4b, G7b and G7c before the release core; the audit before **any** upload; GitHub release before PyPI (the pins need it).

## 5. Side by side (at most 1 opus and 3 sonnet; emulator runs take turns through `tools/maclock.sh`)
| Round | Opus | Sonnet 1 | Sonnet 2 | Sonnet 3 |
|---|---|---|---|---|
| 1 | - | 41 A trial (the Mac's emulator time) | 43 A, B (no emulator) | 47 A (GitHub does the work) |
| 1b | - | 41 A2 and T, one small lane | 49 A, once 43 A, B is merged | 47 B |
| 2 | patches 0043 to 0046 | 41 B; before it 49 C1, a few minutes on the PC | 42 A, G2, C | 46 part 1 once 42 A is in; 47 B goes on when a slot is free |
| 3 | review of 41, 42, 43, 46 part 1, 49 part 1 (47); legal audit | fixes | 47 C, D if green, else 45 A + 46 part 2 A + 49 C2 | - |
| 4 | - | release 1.14.0, TestPyPI, PyPI (main loop) | 45 A and 49 C2 if not done, then 45 C, 46 part 2 C with 49 D | 47 C, D if not done |
| 5 | review of 45, 46 part 2, 49 part 2 (47); legal audit | fixes, release 1.15.0 | - | - |
Round 1's three lanes own separate files (each brief lists them). Files with several users go one after the other: `emulator.py` (43, 49, 45, 46), `tools/fetch.sh` (47 only; 43 reads it),
`_cli.py` and `docs/USING.md` (the main loop joins each lane's lines). Measurements of host time (G3b, G3c) run alone.

## 6. Gates and fallbacks
| Gate | Number | If it fails |
|---|---|---|
| G1 explorer | 1.5 times the screens of plain play, same frames, median of 3 seeds, on both apps; no seed under 1.0; no cap per parent in the count; at most 1 false "new" in 3,600 idle frames; 16 of 20 new screens really differ from their **nearest** known one | `hunt --map`: the picture map and library file from plain play |
| G2 compare | 430 pieces over two quiet pairs, 0 reported after the shifted confirm; CHANGED found at the right frame ±1; SHIFT 0 reported | no verdict: fixed steps side by side, sorted by difference, "look at these" |
| G3 which code ran | entry bits equal one-shot breakpoints for 128 functions, with at least 20 reached and 20 not; off: no cost; on: 5 % at most; the app's run unchanged | breakpoints: up to 64 named functions per run, no core change |
| G4a speed, part 1 | same build twice: 0 spread; quiet pairs: 0 warnings; more draws found | numbers shown, no warnings |
| G4b speed, part 2 | busy ticks: 0.5 % spread at most; quiet pairs: 0 warnings at 5 %; `load=` doubled gives double ±5 %; 10 % more work found on a swinging scene | ticks shown only; part 1's warnings stay |
| P3 pip | empty environment, no checkout: `pip install`, `fetch --testapp`, `doctor` with a real 60-frame boot, macOS and Windows; audit clean **before** the first upload | wheel as a file on the GitHub release; PyPI later |
| G5, G6 Linux | every test under the seven test-app inputs **runs** and passes (at most 3 named known faults, none in basics); released files work on 3 systems | build steps only, as today, with a green job |
| G7a console, part 1 | the test app as Old has memory type 2 (New: 6); a state of each opens by itself; all wrong ways refused with 0 requests to the worker | the model stands in the library's record and in a file beside the state |
| G7b fast mode | busy ticks a third ±5 %, also after a load; off: 3,600 frames equal the old core's | no patch 0045; the guide names the clock option for the whole run |
| G7c thread on a missing core | `thread_core=2` as Old: HostCrashed on lazpy.8, an error code and 60 frames on lazpy.9 | patch 0046 goes in all the same; the other app's crash gets its own item |
Patch 0046 cures a crash, so lazpy.9 is built even if G3, G4b and G7b all fail; it then holds only 0046.

## 7. Tests
17 rows in all: E1, E2, C1, C2, P1, R1, R2, S1, S2, M1, M2, M3, M4 in the suite; P3, L1, L2, M5 once per release or core (M5 on the PC). The kept form of G3a runs in the core's gate, once per system. Cut or merged after the review: E3, L3, P2,
R3 and half of S2. Each row has its planted fault. The full suite runs once per release on the final tree, on the Mac and the PC.

## 8. What only Guy can do
1. Accounts on pypi.org and test.pypi.org, one pending publisher on each, two environments on GitHub: about 15 minutes [A], any time before 44; list in `phase-43.md` section 4.
2. The word for the first public upload, naming **both** TestPyPI and PyPI, after the audit is clean; and the Approve click in the `pypi` environment. The standing yes for GitHub releases is not taken to cover them.
3. Optional: an hour of a rented Linux machine with a graphics card; without it the release says "never run on a real graphics card".
Nothing else waits for Guy, and 1 and 2 hold back only the two package indexes.

## 9. Risks over all
| Risk | Answer |
|---|---|
| **G1 or G2 fails like the first comparison did.** The largest: a 3D world makes every picture new, and builds drift | measured by scripts before product code; a smaller form is named for each; neither holds the release |
| A new core brings new faults | all four patches are small; one core for all; G3 checks that the app's run is unchanged. All library states become "the core changed" once |
| Three systems to release | Linux never holds back the other two |
| Disk | explorer cap 1 GB. `docs/storage/in-use.tsv:71` frees `runs/p41` when the plans move to `docs/plans`; it must stay until G1 and G2 are measured (main loop changes the row) |
| Speed numbers, or a pass on the Old model, read as a real console's | one fixed sentence in every report |

## 10. Review answers (all blockers and should-fixes taken; notes where the plan differs from the words of the review)
- No. 7: step A stays a script, as the main loop decided; the rule moves into `_screens.py` in its own small step A2 right after G1, and 42 A waits for that.
- No. 17: `fetch.sh`'s older page is a fallback for the test app only, not for cores or hosts (`tools/fetch.sh:28-34` [C]). The change (full URL per file) is taken all the same.
- No. 10, 38: CHANGED and SHIFT are **builds** of the test app, not keys: both sides of a comparison get the same seed folder, so a key would change both.
- No. 25, 37: the `runs/p30` row was already right when this was written (`in-use.tsv:59` [C]); only the `runs/p41` row is open.
