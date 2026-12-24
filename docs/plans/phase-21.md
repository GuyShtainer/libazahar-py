# Phase 21 plan: rewind (go back to an earlier frame)

| Rev | Date | By | What |
|---|---|---|---|
| 1 | 2026-12-24 | planner (opus) | first plan, before its review |
| 2 | 2026-12-24 | planner (opus) | the one revision: every finding of `docs/reviews/p21-review.md` taken in (table in section 7); lanes in `docs/briefs/p21-lanes.md` |

Item laz-2100. Source: `docs/plans/roadmap-2.md` sections 3.3 and 4 (phase 21), `docs/research/phase-19-measurements.md`, item laz-1904. **[C]** = checked in the source or measured, **[I]** = inferred.
`EMU` = `python/libazahar/emulator.py`, `SPLIT` = `_split.py`, `HOOKS` = `_hooks.py`, read on branch `p20` at 0b2f8fb8. Go by the method's name.
**Exit gate:** the rows of section 5 pass on the Mac and the PC; USING has the measured cost, the limits, and what a failed load does. **How it works:** while the script runs, a file state (a "point") is saved every so many frames, and every input and poke is noted. `back(n)` loads the newest point before the wanted frame and repeats what was noted.
Python only: no host change, no new ABI, standard library only. Not used: nothing changes, and a run sends what 1.6.0 sent (the gate `test_p20_gate.py` stays).

## 1. Public calls
```python
Rewind(every: int = 600, keep: int = 20, max_mb: int = 1024)            # frozen dataclass, exported
Emulator(app, workdir, *, ..., rewind: Optional[Rewind] = None)
emu.back(frames: int) -> int                                            # the frame it is on now (== emu.frame_total)
emu.rewind_range -> Tuple[int, int]                                     # property: (oldest frame back() reaches now, frame_total)
emu.recorded_inputs() -> List[Tuple[int, Item]]                         # for run(inputs=...)
```
- **`every`** 10 to 100,000 frames (`MAX_EVERY`, as every other `every=`); **`keep`** 1 to 1000 points; **`max_mb`** 1 to 1,000,000. Anything else, a bool, or `rewind=` that is not a `Rewind`: `ArgumentError` before the boot.
- **`back(n)`** takes 0 to `frame_total - oldest`. It lands where frame `F = frame_total - n` had just ended: pokes made after F are undone, the inputs held in F are held. `back(0)` undoes the pokes since the last whole frame, and leaves a frame that a breakpoint left open. What came after F is forgotten: there is one past, no "forward".
- **`rewind_range`** is `(frame_total, frame_total)` when there is nothing to go back to; then `back(0)` is refused too. The oldest frame is one after the oldest point, so that a replay always runs a frame: straight after a load `screens()` would still show the old picture (only a reset clears `frame_kind`, `host/api.c` [C]).
- **`recorded_inputs()`** covers the frames *after* the oldest one `back()` reaches in the newest unbroken stretch. Go back to that frame, run the list, and you are where you were. Frame 1 of the list is the frame after it, with all that was held there. With no break since the oldest point, that frame is `rewind_range[0]`.
  It holds buttons, touch, pads and motion of whole frames; not pokes, pictures or tags, and not `exact_inputs`: exact gyro needs it passed again.

**Changed against the roadmap, and why**

| Roadmap | Here | Why |
|---|---|---|
| `sd=False` for states in memory | **cut**: always file states with the SD folder | On an SSD a file state costs 0.02 s more than one in memory (0.623 against 0.603 s; load 1.340 against 1.319) [C, 1904]. States in memory cannot put the SD card back, and would be a second path to test |
| `max_mb=200` | 1024 | The large test scene has 12.6 MB of state and 46 MB of SD [C]: 200 MB holds 3 points, 1024 MB holds 17 |
| a new window after any outside change | the older points stay; only the frames between the change and the next point cannot be reached | going back to before a register write or a reset is the useful case |

**This settles item laz-1904.** Rewind keeps file states with the SD folder. The slow case was the USB disk, not our code. When one point takes over 2 s, one `RuntimeWarning` per emulator gives the seconds and says: put the workdir on an SSD, or raise `every`. Nothing changes by itself.

**Odd cases**

| Case | What happens |
|---|---|
| no `rewind=`; `back()` in a callback | `StateError`: "boot with rewind=Rewind()" (`rewind_range` is then `(frame_total, frame_total)`); in a callback `refuse_in_callback`: stop the run first |
| target too old, or between a break and the next point | `StateError` with the range and the nearest reachable frame on each side; nothing changed |
| an exception, Ctrl-C, or a refused camera or tag event in a run | the frames up to the last finished part stay reachable; then a break. After Ctrl-C only `close()` is useful, as in phase 20 |
| `stop_run()`, a stop text, `wall_limit` | normal: a part records the frames that really ran. Saving points counts in `wall_limit` |
| breakpoint or watchpoint stop inside a frame | the journal goes on; the part after the stop finishes that frame. Changing the guest or its input while the frame is open is a break |
| `back()` while stopped | allowed; the stop is gone, the user's breakpoints are put back at the end and never stop the replay |
| `set_reg`, `step`; `reset()` | a break. `step` moves the guest inside a frame; a register write has no frame border to repeat it at. Points before a reset stay usable (same app) [I, V1]; the next one comes after one frame |
| `load_state`, `load_raw_state` by the script | another past: all points and the journal are deleted. A *refused* load deletes nothing |
| `save_state`, `save_raw_state` by the script | nothing, unless the save had to run frames (its `k` is not 0; 0 in all 833 saves on record): `before_part` sees another `frame_total`, a break |
| memory writes, `freeze`, `set_camera`, `nfc_place`, `nfc_remove`, a run's `camera=` and `nfc=`; all input, `press`, `exact_inputs=` | recorded and repeated at their frame, input with the whole held state. A freeze goes on after `back()` and notes one write per frame |
| `mic=` with `rewind=` | `ArgumentError`: each load starts the feed at sample 0 (`host/api.c` [C]), so a replay would hear other sound. `set_mic` needs `mic=`, so it is closed too |
| `cheats=` | allowed. A load connects the cheat engine again, which may act some frames earlier or later (USING 14a) [I]; USING says so |
| the clock; random bytes of the process or SSL services | the clock is fixed and repeats; random bytes are not, so a replay may differ [C, USING 10a]. USING shows how to compare by hand: note `screens()` and a memory read, `back`, play again, compare |
| NAND (system saves, shared data); on Windows an SD file with more than one hard link | NAND is in no state (USING 10) and keeps its later content [C]. A hard link is copied as a link (`host/plat/win_sdcopy.c`), so a later write also changes the point [C]. USING says both |
| the script changes SD files between runs | noticed by name, size and time: a break. Changed inside a callback: not noticed. `back()` takes away files the script put on the card since that point; USING says both |
| `record`, `on_log`, `on_save_written`, `on_frame` | the replay is not filmed and calls none of them. A film goes on and shows the jump (`Recorder.changed` [C]). `on_log` needs two fixes (step W2) |
| a Wireless link; GDB (phase 22) | `_join` refuses a copy with a cutter [C], so `Wireless.open(rewind=...)` fails too; its text gets the word "rewind". `GdbServer` refuses a copy with `rewind=` when it is made, before a port is opened, and in `serve` |
| `Pool(rewind=...)` | works: each copy has its own workdir. `live` and the command line wait for phase 26 |
| guest exit; guest crash | after an exit the emulator closes, as today: no `back()`. A crash (`stopped_by == "guest_error"`) is a break; the emulator stays open [C, USING 7] and `back()` to before it should work [I: no row boots it] |
| a point cannot be saved (disk full: `HostError`; drain time-out: `StateError`) | the user's run goes on: one `RuntimeWarning` with the reason, the partial files are deleted, a break (a failed save may have run frames [C]), next try after `every // 10` frames. `HostTimeout` and `HostCrashed` go out as they are |
| too little free space for the point's SD folder in `back()` | `StateError` before the load, nothing changed: the host empties the live SD folder first (`replace_sd`, `host/state.c` [C]) |
| a load refused in `back()` | `StateError`; the emulator lives, points stay, a stop stays a stop; a break |
| a load that fails later | the host is dead, but its process answers (`host/state.c`, phase DEAD [C]). `StateError`: "the emulator is closed, the SD folder is incomplete; point <file> is kept, older ones beside it; copy it out before the next boot with rewind=; Emulator(state=...) can boot it". `close()` then keeps the files |
| `close()` | deletes the points. A killed script leaves them; the next emulator with `rewind=` in that workdir deletes them |

**A replay that does not match.** Each piece must run its whole length and end by `"frames"`; if not, `StateError` "the replay of frame A to B ended early (reason)". A quiet difference (random bytes) is not noticed.

## 2. The journal and the ring
Two new files. `_journal.py` is pure (no emulator, no file); `_rewind.py` has `Rewind`, the cutter `Rewinder` and `back`.

**Journal** (all frames absolute; each point owns the journal from itself to the next point; `broken_at` ends it early, that frame included):
- `inputs`: `(frame, Held)`, only when the held state differs from the one before. At a part's start its `Part.held`, then its records (15 ints, `Held.as_record`) with `frame <= Part.frames`. A record on a frame left open is not lost: the next part's `held` has it.
- `pokes`: `(after_frame, op, args)` with op `write`, `camera`, `nfc_place`, `nfc_remove`, args as the worker takes them. A part's device event at its frame N is a poke after the frame before N: an event acts at the start of its frame (`test_p16_camera_live.py` [C]). So there is one form.
- `exact`: `(from_frame, bool)` when `exact_inputs` changes.

**Point:** path, frame, bytes, `sd_bytes` (every file of the `.sd` folder by size: too high where files are cloned, never too low), and the pictures set then, `{lens: (rgb, w, h)}`, because a load keeps the present ones (USING 10). The table of pictures starts from `emu._camera_boot`: those were sent before the cutter was attached. Tag, clock and counters are in the state.
Files: `<workdir>/rewind/point-<counter>` with `.sd/`, `.meta`, and what a save cut short leaves: `.tmp`, `.sd.tmp/`, `.sd.old/`, `.meta.tmp` [C]. Only names of this pattern are ever deleted.

**Limits:** over `keep` or `max_mb` (points, their pictures and the journals; one picture for three lenses counts once) the oldest point goes with its journal. While a point is saved the disk holds up to one more; the newest stays even if it is larger alone. A single journal over `max_mb / keep` asks for a new point, but the `every // 10` rule below wins.

**When a point is saved.** One is *wanted* after the boot, a reset, a load by the script, a break, and when a due one was missed because of a stop. Two are at least `max(1, every // 10)` frames apart: a script that writes a register each frame must not save each frame. After `back` none is wanted.

**On the splitter:** `Rewinder(Cutter)`, `order = 20`, attached at the end of `Emulator.__init__`, so both boots of `_second_boot` are over. It holds the emulator weakly. No second run loop: `back` uses `run_quietly`.

| Cutter method | What it does |
|---|---|
| `run_started` | the SD folder's scan against the one of the last `run_ended`: a difference, or a scan that fails, is a break |
| `before_part(frame, is_open)` | a part that never came to `part_done`, or a `frame` that is not the end of the last part: a break. Then, if a point is wanted and far enough, `emu._stop is None` (the host refuses any save while stopped [C]), no frame is open and a frame has run since the boot, reset or load: save it. The loop reads `frame_total` again after this [C] |
| `next_cut(frame)` | the next multiple of `every`; when one is wanted, `frame + 1` or the first frame far enough |
| `part_done(part)` | journal the part. If a frame was open at its start and the part has a record or event on its frame 1: a break |
| `at_cut(frame, stopped)` | save a point if due or wanted; `stopped`: it stays wanted. Before `on_frame` (order 60), so a callback's pokes come after the point |
| `changed(kind, args)` | pokes: journal, or a break while a frame is open. `input`: a break while a frame is open, else nothing. `reg`, `step`, `reset`: a break. `load`, `raw_load`: delete all. While `back` works: ignored |
| `run_ended` | `stopped_by == "guest_error"`: a break. Scan the SD folder |
| `emulator_closing` | delete the points, unless a `back` left the host dead or the client closed |

**`back`:**
1. `_live`, `_refuse_in_group`, `refuse_in_callback`; find the newest point with `frame < F` whose journal reaches F; compare the free space with its `sd_bytes`; drop the cached memory list.
2. Request `load_state` directly, not `emu.load_state`, which would tell the cutters and arm the breakpoints before the replay. If it fails: ask `audio_count` (harmless, and refused with "needs a successful azh_boot" only when the host is dead [C]; `stats` would answer), then one of the two errors above.
3. Only now `_stop = None`. Send the point's pictures where they differ from now (a lens never set shows black, the same as `None`, patch 0021 [C]). Replay in pieces, cut at the pokes' frames and where `exact` changes; the first piece's inputs start from `emu._held`, because a load keeps what is held (USING 10a).
4. Once the load worked, also when the replay failed and the emulator lives: `_split.changed(emu, "load", ())`, then `_reapply_debug()`.
5. Forget all after F. Last: store a new scan of the SD folder and set the end of the last part to F; without it the next run would see the old scan and make a false break. (A replay that failed: a break where it stands.)

**What this needs from phase 20:** `Cutter`'s eight methods and `order`; `Part` as really sent, also with `frame_open`; no `part_done` after a raise; `changed` with these kinds and arguments; `at_cut` with `stopped`; `run_ended` only after `run_started`; `run_quietly` without cutters; `save_state` allowed in a cutter; `_scan`; `_join` refusing cutters; that a run cut into parts equals an uncut one (its row V1; for `camera=` and `nfc=` V2 here is the first). All there at 0b2f8fb8 [C].

## 3. Steps
**Step 0** (being measured, `docs/briefs/p21-memory.md`): is all guest memory equal after a load and a replay, with and without a breakpoint stop? It decides V1a's pass rule, and R waits for it.
**Lane J** (`_journal.py`): 1. `items`. 2. `Journal`. 3. `pieces`; it also cuts a run at 100,000 frames, so that one run never holds a million inputs (`AZH_MAX_INPUTS`). 4. `Ring`. *U1, U2.*
**Lane R** (`_rewind.py`): 1. `Rewind`. 2. `Rewinder`: saving, the slow warning, the failed save, deleting (Windows: retry a held file once, then leave it for the next start). *U2b, U3.* 3. `back`, with the free-space check, the dead load and the kept files. *U4.* 4. `rewind_range`, `recorded_inputs`. *U5.*
**Lane L** (after W): the rows V1 to V3, `tools/rewind_cost.py`, the numbers for USING. Signatures, planted faults and commands of all lanes are in the briefs.
**W** (main session):
1. EMU: `rewind=`, its checks, attaching, three thin methods. `load_state` and `load_raw_state` set `_stop = None` before the request today: move it behind, so that a refused load leaves the stop. *U5, U7.*
2. HOOKS: `LogHook.changed("load", ...)` moves its place to the end of the file and drops the rest of a half-written line; `_HOST_LINES` gains `b"[info] state save k="`, or `on_log` would report each point. *U6.* A script's own save and load lines are then left out too: USING 12h says so.
3. `wireless.py` text; `GdbServer.__init__` and `serve` (branch `p22`): `StateError` when `emu._rewind is not None`; whichever of 21 and 22 is wired second does it. `Rewind` in `__init__.py` and `test_api.py`.

## 4. Lanes
| Lane | May touch (nothing else) | Waits for |
|---|---|---|
| J pure part | `_journal.py`, `tests/python/test_p21_journal.py` | nothing: a branch from `p20` |
| R engine | `_rewind.py`, `tests/python/test_p21_rewind.py` | J, step 0 |
| W wiring | main session: `emulator.py`, `_hooks.py`, `wireless.py`, `_gdb.py`, `__init__.py`, `test_api.py`, `test_p21_wiring.py`, V3 in `test_p20_live.py`, docs, maps | phase 20 on main; R; not at the same time as the wiring of 22 or 23, which edit `emulator.py` too |
| L live, cost | `tests/python/test_p21_live.py`, `tools/rewind_cost.py`, small fixes in `_rewind.py` | W |

## 5. Test plan
Without a boot (the same Python on both systems):

| Row | Proves | Input | Pass |
|---|---|---|---|
| U1 | the journal gives back what was sent | three hand-made parts: buttons, a touch that ends, motion, a camera event, a write, a frame left open | `fold` over the pieces gives the same held state for each frame; each poke after its frame |
| U2 | the ring's arithmetic | one table: regular points, a break, a hole, both limits, back and on again, a load | ranges, chosen point, paths to delete |
| U2b | points at the right frames, breaks where they belong | the real part loop on the fake client: boot, a stop with an open frame, one with `frame_open=0`, a raised part, a guest crash, an SD file changed between runs, a register write each frame | the frames of the saves; the breaks; no save while stopped |
| U3 | a failed or slow save | the fake refuses one save with `AZH_E_IO`; a clock that jumps 3 s | the run returns normally, one warning each, none of the seven names left, the next try later |
| U4 | `back` sends the right requests | boot pictures, a camera changed after the point, a write, a breakpoint; then: a refused load; "err" to the load and to all that follows; too little free space; a replay that ends early | the requests in order, the breakpoint last; after a good `back`, `run_started` makes no break; the errors' texts; no space: no request at all; dead: files still there after `close()` |
| U5 | refusals | one line per row of section 1 that refuses | error class and its key words |
| U6 | `on_log` skips a load's and a point's lines | a log file that grows before `changed("load")`, ending in half a line; a "state save k=" line | only the user's lines after it |
| U7 | a refused `load_state` and `load_raw_state` change nothing | the fake refuses, after a stop | `_stop` as before, no `changed`, no breakpoint sent |

With a boot:

| Row | Proves | Input | Pass |
|---|---|---|---|
| V1a | `back` gives the frame of the first pass, between points and just after one | one boot of `build/testapp.3dsx` (`draw=3d`, `cheatword=1`), `Rewind(every=60, keep=3)`: points at 1, 60, 120, 180 (1 goes). Button 110 to 130, across a point; touch 125 to 135; pad 130 to 140; after 140 a write to one half of `g_cheat_word`; over 141 to 145 a freeze of its other half; in 148 a breakpoint stop on `hidScanInput` that leaves the frame open; end at 200. Notes at 61, 121, 160; back to 160, 121, 61 | pictures, SD log and memory equal at each (rule below) |
| V1b | the emulator goes on right, and `recorded_inputs` is complete | from 61, 80 frames with inputs only; note the end (141) and the list; back to 61, run the list | equal to that end |
| V1d | a second `back` after a run works, and a reset does not spoil older points | `back(10)` to 131; note, `reset`, 5 frames, back to 131 | after the first `rewind_range[0]` is still 61; equal to the note |
| V2 | camera pictures and a tag go back and are repeated | one boot of the camera and NFC app (`camnfc_app`, `mode=both`), `every=60`: picture 1 by `camera=`; note 125; a run of 50 with picture 2 at its frame 10 and a tag at 20; note 175; 3 frames more; back to 175, then to 125, then 30 frames | the app's log and `nfc_state` equal both notes; the last captures show picture 1 again |
| V3 | saving points breaks neither sound nor a film | phase 20's tone row, `rewind=Rewind(every=10)` added: no new boot | that row's own checks (75 frames, no jump in the sine); `rewind_range[0] < 75`; no `RuntimeWarning` that a point "could not be saved" |
| V4 | the cost, a measurement and not a test | `tools/rewind_cost.py`: `testapp-3d` and the large scene on an SSD, off / 600, 1800 frames each, and 300 times `run(1)` for the two SD scans | the table in USING; no limit to fail |

**V1a's rule after step 0.** *Memory equal:* pictures, SD log and all memory blocks equal. *Not equal:* pictures, SD log and all blocks except those that step 0's report names, by symbol or address, in the test.
If only a *breakpoint stop* shifts the guest: each stop that leaves a frame open becomes a break (one line in `part_done`), and V1a's stop moves to frame 20, out of the compared stretch.
**Boots:** V1 one, V2 one, V3 none new; on the Mac and the PC, because file copies, open files, file times and clones differ there. V2 needs its own app. V1 cannot start from a saved state: it has to show the first point after a boot. V4 runs once per machine, on a quiet one.
**Size.** Too narrow: `back()` after a guest crash is on the fake only, and so are a full disk and a dead load, which need a special volume. V3 no longer shows phase 20's film on a tone *without* rewind: accepted, the loop is the same. The large app gets only V4, without a comparison. Overkill: V2 repeats V1's journal, but its pokes go through other host code (`guestdev.c`), and pictures are the one thing put back by hand. Too edge-heavy: V1a, the common case, is first and largest; the rare cases are single lines in U2b, U4 and U5.

## 6. Docs, gates, hours, risks, choices
**Docs:** USING: a new section after the last 12x one (example, limits, cost table, disk use, what is not repeated, how to compare by hand, what a failed load leaves on disk), 12h, 10a, 20; STATUS; README's list; the draft of the release notes; roadmap 3.3 (`sd=False`, `max_mb`); item 1904 closed with section 1's paragraph; `docs/map` through `mkmap.py`; `docs/storage/in-use.tsv` for `<workdir>/rewind`.
**Gates** (`docs/map/runners.md`): each lane its own files. Once on the merged branch, Mac: under `sh tools/maclock.sh wait p21`: `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python`. PC, shared lock, in the lane folder: `sh <lane>/cenv.sh .venv/Scripts/python.exe -m pytest -q -rs -m "not slow" tests/python`, then `test_p21_live.py` and `test_p20_live.py` with `LAZ_REQUIRE_EMULATOR=1`; `tools/skips_check.py` on the junit files. `docs_check.py`, `status_check.py --strict-handoff`, `map_check.py`.
**Hours:** 3.5 to 5.8 of agent time (roadmap: 5 to 11). Basis [C, `docs/hours.tsv`]: phase 19 took 2.64, phase 20 2.48 when rev 1 was written, of which building 1.37. J 0.4, R 0.6, L 0.5 with the PC, one fix round 0.4; plan, review and as-built review 0.8; wiring, docs, merge and the full suites 1 to 2.5 [I].

**Risks**
1. A state right after a boot's first frame may be refused: the core waits up to 5 s for open file work [I]. That costs a warning and a later try; V1 sees it.
2. Cost: in the light scene (1912 frames a second on the PC) 600 frames take 0.31 s and a point about 0.6 s: a run takes three times as long. In the large scene (252 frames a second) a quarter longer. USING says it with V4's table; a cheaper drain is phase 25's.
3. The two SD scans cost each `run()` something; with many files and `run(1)` in a loop it may show, most on Windows [I]. V4 measures it. If it hurts: a scan only before a point and at a `back`. On Windows a file's time may also be written late, a false break [I]: V1's `back(10)` on the PC shows it.
4. After `back()` a write to code acts only when the core has translated that code again; a load forgets translations, so a replay can see such a write earlier [I]. USING names it.

**Choices Guy may flip** (the first is what gets built)
1. Every point carries the SD card. Or also a mode without it, for apps with a huge SD folder: about 0.4 h more, and `back()` would refuse when the card changed.
2. A point every 600 frames (10 seconds of play). Or 1800: a third of the cost, up to three times the wait at `back()`. And up to 1 GB on disk; or 200 MB, which is 3 points for a large app.
3. A point that cannot be saved warns, and the run goes on. Or it ends the run with an error.
4. `mic=` with `rewind=` is refused. Or allowed with a warning that sound input will not repeat.
5. Points are deleted at `close()`. Or kept, to look at later.

## 7. What each finding changed
| Finding | Change |
|---|---|
| B1, N3; B2 | `recorded_inputs()` starts after the oldest reachable frame, without `exact_inputs`; `back` ends with a new SD scan and the last part's end (U4, V1d) |
| B3, B4 | V1's frames and order are written out. Own addition: write and freeze take different halves of the word, or the freeze would hide the write |
| S1, S15; S2, S3, S8 | a failed save also catches `HostError`, the four temporary names are cleaned (U3). Dead load told apart by `audio_count`, points kept over `close()`, free space checked first (R, U4) |
| S4, S5; S9, S10 | no save while stopped, a guest crash is a break (U2b); pictures from the boot are in the table (U4, V2), NAND and hard links are named |
| S6, N5; S7 | `on_log` leaves out save lines and half lines (U6); a refused load changes nothing, in `back` and in both load methods (U4, U7) |
| S11, S12, S13 | limits put in order; step 0 before R, V1a's rule for both answers; `check=True`, R4, V1c and `present=True` are cut. Own: `every` at most 100,000, replay runs cut at 100,000 frames |
| S14, N6; N1, N2, N4 | V3 asserts that points were saved, V4 without the 1800 column; method names in place of lines, `save_raw_state` named, the emulator held weakly |
