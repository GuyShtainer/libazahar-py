# Roadmap 4: version 1.11.0, less glue code in the projects that use the library

The projects that test with this library each wrote the same helpers around it: press-and-wait functions, and a way to keep one big game file out of every
state. 1.11.0 brings both into the library, and lets a fresh folder start with the same console ID every time. No new core: core lazpy.8, host ABI 13 and live
protocol 10 stay. One building phase, then one release.

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-26 | opus planner (laz-3300) | first version, from reading only |
| 1 | 2026-12-26 | the same | after the review (`runs/p33/review.md`) and step 0 (`runs/p34/step0.md`): the state library is cut, fixed ids are in, the game file is never shared with the guest. Answers in section 8 |

**[M]** measured, **[R]** read, **[A]** assumed: a lane checks each [A] of its part first. Paths without a project name are in this repo; `BW2-3DS/`,
`Gen3D/`, `3DPlatinum/` and `3DS-MCP/` are the sibling projects. Hours are summed as in `docs/hours.tsv`; they are not clock time.

## 1. What the projects work around

| # | Need | Where it shows [R] | In 1.10.0 | Answer |
|---|---|---|---|---|
| N1 | Press, hold, tap and wait in one line | 10 tools of BW2-3DS define their own, e.g. `BW2-3DS/tools/tour_server.py:48-70`, `tools/state_remake.py:199`, `tools/lm_judge.py:89-94`; `Gen3D/tools/phase10/lanelib.py:145`, `lanesession.py:197` | The step language exists (`python/libazahar/_live_steps.py`) but only a live session can use it | **Part 1** |
| N2 | A state without the one big game file in it | `BW2-3DS/tools/gamecopy.py:98-109` replaces our `save_state`, `load_state` and `shutil`; 11 tools import it, and `BW2-3DS/docs/emu-states.md:6-8` orders every new tool to | `run` and `live` can link a file in; `Emulator` cannot, and nothing can be left out of a state | **Part 2** |
| N3 | A library of states, each with its recipe, made again per build | Four separate ones: `BW2-3DS/tools/state_remake.py` (286 lines), `Gen3D/tools/emutest/lazbackend.py:104-125`, `3DS-MCP/threeds_mcp/recipes/emu_states.py` with `tools/emu_states.py` (1002 lines), `3DPlatinum/titles/bw2/tools/states.py` with `states_meta.py` (951 lines) | Nothing | Cut: it would remove code in one project only (section 7) |
| N4 | The same recipe gives another result in a fresh folder | `BW2-3DS/docs/emu-states.md:194-195`, `docs/lessons.md:180` (another wild encounter in each of two PC runs) | `docs/USING.md` 10a says why this can happen and how to keep one folder. **Step 0 [M]:** two fresh folders with random ids gave two encounters; two with the same console ID and MAC gave the same one, on the same frames, with byte-identical screens | **Part 4** |
| N5 | Is there room on the PC for one more copy? | `BW2-3DS/tools/pc_room.py:9-18` | `live start` checks memory on Windows (`_live_win.py:112`); batch runs do not | Left out (section 7) |
| N6 | Calling `tools/live_remote.py` from Python | `BW2-3DS/tools/cs4_lib.py:34-46` and four more tools | A command line that answers in JSON | Left out: a wrapper is 12 lines |
| N7 | A run breaks while we merge, or a project stays on an old version | `3DPlatinum/docs/map/runners.md:101` ("size_layout 6452, ctypes 7732"), `:147` (still 1.4.0) | Solved by a second folder at a release tag, but no text says so | **Part 5**, text |
| N8 | No sound in an app without `dspfirm.cdc` | `BW2-3DS/docs/reports/LOG2.md:21`, `3DPlatinum/tools/emu/lazpy/README.md:8` | Any made-up file works, because the core imitates the sound chip (`docs/reviews/p16-au-report.md:4`, `tests/python/dsp_component.py`); `USING.md` never says it | **Part 5**, text |

**Already solved, the projects only have to use it:** a C-stick step (asked in `BW2-3DS/docs/reports/GYM1.md:15`), a save that waits long enough for a big
SD card (`GYM3.md`), states that follow a new working folder (since core lazpy.5). `3DGBA` does not use the library.

**What the ranking rests on.** Nobody logged the hours the helpers cost, so "use per hour" is judged by the number of tools that carry the copy [R], not measured.

## 2. The phases

| Phase | Item | What | Touches | PC | Hours | Basis |
|---|---|---|---|---|---|---|
| 34 | 3400 | Steps, linked game file, fixed ids, texts | Python, one test app, guide | one short job | 1.4-2.7 | phase 30 step 4 (0.29) and lane B (0.44), phase 26 lanes C1 to C3 (0.10-0.15 each), as-built review 0.12, fix round 0.15 |
| 35 | 3500 | Release 1.11.0 with the cores of 1.10.0 | release files | yes, one full run | 1.6-3.0 | phase 24, the only release with a carried core (0.92 for staging and installs, 0.18 publishing, 0.15 audits, 0.4 push and host files); phase 32 (about 3.5, with a new core) |

Together 3.0 to 5.7 hours. If time runs short, `run --steps` goes first; nothing else depends on it. It cannot be a 1.10.1: new calls need a new minor version.

## 3. Rules
1. The 1.x promise holds: no call changes its meaning, every new thing is off by default, standard library only, Python 3.10.
2. Nothing in `core/`, `host/` or the live protocol changes. A lane that finds it needs that stops and reports.
3. Other projects run straight from this working tree. So `main` gets phase 34 in **one** merge, after the as-built review and its fixes.
4. The review of this file is the plan review of phase 34. One opus reads the result once. At most one opus and three sonnets at once; no file has two writers at one time.
5. We do not edit the sibling projects. Each one drops its helper when its own agent next works there; part 5 gives it the list.
6. **The owner's game file is never writable by the guest through a new call, and a missing, wrong or changed file is refused with its name, never dropped without a word.**

## 4. Phase 34 (item 3400)

### 4.1 Step 0: done
Measured on the Mac, 1.10.0, one recipe, four boots: the table is in `runs/p34/step0.md`. Not separated: the MAC file alone. Not tested: random bytes, the PC. So part 4 pins the
console ID and the MAC together, and the guide claims only that.

### 4.2 Lanes, one after the other
| Lane | Work | Files it writes | Hours | Starts |
|---|---|---|---|---|
| A (sonnet, `p34-a`) | Part 1 | `emulator.py`, `_cli.py` (`--steps`), new `tests/python/test_p34_steps.py`, `test_p34_steps_live.py` | 0.2-0.4 | now |
| B (sonnet, `p34-b`) | Parts 2 and 4, the text in `_abi.py` | new `_links.py`; `emulator.py`, `_live_holder.py`, `_cli.py`, `_abi.py` (text only), `testapp-sdopen/`, new `test_p34_links.py`, `test_p34_links_live.py` | 0.5-0.9 | from A's last commit |
| D (sonnet, `p34-d`) | Part 5 and the guide of parts 1, 2 and 4 | `docs/USING.md`, `README.md`, `examples/` | 0.1-0.3 | from B's last commit |
| main | PC job, one run of step 0's recipe with the new option, joins, records | records | 0.3-0.6 | |
| opus | as-built review, once; fixes by the lane's sonnet | report | 0.3-0.5 | after D |

Each lane branches from the one before, so there is nothing to join by hand. Briefs: `runs/p34/brief-A.md`, `brief-B.md`, `brief-D.md`.

### 4.3 Part 1: `Emulator.do`
`result = emu.do("press A 5; wait 25; touch 202 215; until app/log.txt READY 600; shot")` runs the step language of `live do` and returns the `RunResult` of `run`. It takes `audio`,
`exact_inputs` and `stop_on_fault`, all off as in `run`. `run --steps TEXT` (or `@FILE`) does the same from the command line: it replaces `--frames` and `--inputs`; with either of them, or with
none of `--steps` and `--frames`, `run` ends with 2 as today.

- `compile_steps` is pure and gives frames, inputs, shots, the stop rule and the input held after it [R `_live_steps.py:307`]. No new steps, no loops: `"press A 5; wait 25; " * 10` does that.
- **The release after the last frame.** Without `exact_inputs` it is sent at once with `set_input`. With it, it is kept for frame 1 of the next run, so that the guest sees N whole frames, as in
  the live session (`_live_holder.py:860-867`) [R]. `run` and `do` put a kept release at frame 1, first, and the caller's own items win.
- **Everything else that runs frames or changes what is held sends it first**, as the live session's `_flush_pending` does (`:1063-1072`; it is **sent**, not dropped): `set_input` (so also `press`,
  `release`, `set_keys`), `save_state`, `load_state`, the raw pair, `reset`, `back` and `record`. Not `step`: nothing changes input at a debug stop (`:1064-1065`), and the run that stopped there has already used the release. `close` forgets it.
- The release leaves the waiting list before the run starts, because a run can save a state in its middle (rewind). It comes back only when the run was refused and no frame ran.
- After an early stop (`until` hit, debug stop) the held input is that of the last frame run; the steps' tail is not kept.
- Steps that run no frame (`down A`) give a result with 0 frames. A `shot` before the first frame, `home` without `home=True` and `motion` without `motion=True` are refused. No automatic last shot.

### 4.4 Part 2: one game file outside the states
**Placing: `Emulator(sd_links=[(source, "app/game.bin")])`.** The guest never gets the owner's file itself:

| System | What the guest gets | Cost |
|---|---|---|
| Mac | a clone (it parts from the original at the first write); if cloning fails, a copy | none |
| Windows | a hard link to **a private copy** in `<workdir>/links/`, made per emulator and deleted by `close`. The link is there because the host then links instead of copying at each save and load (`host/plat/win_sdcopy.c:73-100`) [R] | one copy of the file on disk per running emulator |
| Linux | a copy | the same |

`sd_seed` stays what it is (`shutil.copytree`). `rewind=` together with linked files is refused on Windows: its points would share bytes with the running guest. The library keeps the sha256 of each source, worked out once per
emulator, and again when size or time changed.

**Saving: `save_state(path, leave_links_out=True)`**, on the command line `run --save P --leave-links-out`.
1. Every save, with or without the option, first removes an old `<path>.links`. The host saves as always.
2. Each linked place in `<path>.sd` is compared by sha256 with its source (about 0.4 s for 512 MB [A]). If the app wrote to it, deleted it, or the source changed: `StateError` with the file's name. The state stays whole and can be loaded.
3. Else `<path>.links` is written (temporary name, then rename): place, source, size and sha256 of each file, the size of the state file, and **the text of `<path>.meta`**. Then `<path>.meta` is removed, then the files in `<path>.sd`.
4. A plain save on Windows gives the state its own copy of each linked file, so that the running guest cannot change a saved state.

With no linked file in the emulator the option is an `ArgumentError`, not a whole state without a word. A state without `.meta` is what 1.10.0 already refuses, before anything changes (`host/state.c`, `restore_check`) [R]: "not a complete state". So an old version can never start without the game file.
If both `.meta` and `.links` are there, `.meta` counts. If the size of the state file is not the one in `.links`, the load is refused (an old version was cut off while saving over it).

**Loading** (`load_state`, `Emulator(state=)`, so also `run --state` and live sessions): for a state with `.links`, Python checks each source (there, same size, same sha256), builds a private copy of the state in the
working folder, puts the files and the `.meta` in, lets the host load that and deletes it. The small files in it are clones on the Mac and **real copies** on Windows. The state library is never written, so two emulators can load one state at once.
- A missing, other or changed source is a `StateError` with its name, before the host is asked. `sd_links=` names another source for the same place (a state moved to another machine); it must have the same sha256.
- After a load the emulator's list of linked files is the state's; after a plain state it is empty.
- `run` and the live holder build the SD card after a boot from a state (`_cli.py:463`, `_live_holder.py:372`), which is too late for a left-out file. So they hand the `--sd-link` pairs whose place the state names to `Emulator`, and place the others as today. A live session cannot leave files out (its protocol stays).
- Rewind points and raw states are not touched.

**`run --sd-link` and `live start --sd-link` stay as they are**: on Windows they link the owner's file itself, which is documented as free of cost and pinned by `test_live_windows.py:67-82`. `run` gets the check the live session has: after the run, one line on stderr when a linked source changed, no new exit code.
The guide says it plainly. With `--leave-links-out`, `run` uses the safe way for all its links. See section 6.

### 4.5 Part 4: `Emulator(fixed_ids=True)` and `run --fixed-ids`
The console ID blocks and the MAC file of copy 0 of a wireless group, for a single emulator. The code exists (`_cfg.set_console_ids`, `Emulator._write_address`, `_second_boot`) [R]. A fresh folder boots twice, as `username=` does today,
and an SD card that was empty is emptied again between the two. A folder that has its ids already gets the fixed ones, and keeps them afterwards. Refused with `state=` (its ids are in it) and in a wireless group (which has its own).
The guide says: "In one game, on one Mac, this made the same steps give the same random encounter in two fresh folders. Random bytes the app asks for, and the timing of another machine, are not fixed by it."

### 4.6 Part 5: texts
In `USING.md`: "Run from a release, not from the working tree" (a second clone at a tag with `tools/fetch.sh`, one folder per version); "Which of your own helpers can go", each with the new call. It starts with: **take the helper out first**, because one that replaces `save_state` with a function of `path` alone breaks the new option (`BW2-3DS/tools/gamecopy.py:104`). It also says that a tool which copies states by
file name must copy `.links` too, and that `.links` holds the full path of the source, so do not publish it. Then the sound row in section 19 (any small made-up `3ds/dspfirm.cdc` lets libctru's sound start here; never take or share a console's own file), and 10a points to `fixed_ids`. The host-and-Python mismatch message (`_abi.py:272`) gets
"the host and the Python code are of different versions: run `make` or `tools/fetch.sh --host`".

### 4.7 Test plan
"Red" is the planted fault that must turn the row red once. Files of about 1 MB are enough. Mac runs take `tools/maclock.sh`, the PC job takes `D:/lazpy/p8/pc.lock`. "Fake client" is the pattern of `tests/python/test_audio.py:128-160`: the real `Emulator` over a client that records the requests (`fakeemu.py` replaces `Emulator`, so it cannot test this).

| # | Behaviour | Exact input | Tool, where | Pass | Red |
|---|---|---|---|---|---|
| A1 | `do` equals `live do` | `testapp.3dsx`, `CASE1` of `test_live_recipe_live.py:24`, then `wait 5`; once by `emu.do`, once by a live session, exact inputs on | `test_p34_steps_live.py`, Mac | the app's log is equal on every frame | the last release dropped |
| A1b | The last frame before a kept release is whole | probe app, `hold A 3` then `wait 3`, exact inputs on | `test_p34_steps_live.py`, Mac | A is seen in the same 3 frames at all three read times | the last release sent at once |
| A2 | The kept release: first in the next `run`; sent before a load and before a save; still kept after a refused run | `hold A 3` with exact inputs, then each of the four | `test_p34_steps.py`, fake client | the requests in the expected order | release not sent before the load |
| A3 | Refusals, and steps without frames | `shot` first, `home`, `motion`, `down A` | same file | the error's type and text; 0 frames | - |
| A4 | `run --steps` | three steps; with `--frames`; with neither | same file, through the command line | the call reaches `do`; 2; 2 | - |
| B1 | A linked file reaches the guest, the original is not shared | `testapp-sdopen`, a file made by the test as `sd530/rd_<n>.txt`, button A | `test_p34_links_live.py`, Mac and PC | bytes right; the original has link count 1; Mac: report says `clone` | - |
| B2 | A file held open over a save and a load, left out of the state | one new button: Y opens the linked file, keeps it open, reads the next 16 bytes at each press. Y, save, Y, load, Y; then the guest writes its log | same file, Mac and PC | third read = second read; no such file in `<path>.sd`; the state's folder is byte for byte the same at the end | small files linked instead of copied (PC); file not put back (Mac) |
| B3 | The app writes to a linked file | linked as `sd530/wf_<n>.txt`; plain save, button B, then `leave_links_out=True` | same file, Mac and PC | the original and the first state unchanged; the second save refused with the file's name | the original itself hard-linked |
| B4 | Source missing, other size, same size but other bytes; another source by `sd_links=`; `.links` older than a plain save; state file of another size; the list after a load; the option with nothing linked | small files, a fake client that writes the files of a state | `test_p34_links.py` | refused before the host is asked, or loaded, as 4.4 says | sum check off |
| B5 | Fixed ids | `testapp`, two fresh folders with the option, one without; `state=` with it | `test_p34_links_live.py`, Mac | the id blocks and `mac.txt` equal in two, other in the third; refused | ids not written |
| B6 | The option does what step 0 measured | step 0's recipe once, with `fixed_ids=True` in place of the prepared files (`runs/p34/drive.py`) | main, Mac | the battle at frame 725 and the screens of runs f1 and f2 | - |
| D1 | The guide's examples run | the texts of A1 and B2 | `docs_check` | 0 problems | - |

**PC job, one:** B1 to B3 on the joined tree, because hard links exist only there. One emulator; it waits for about 3 GB of free memory and 3 GB of free commit (`docs/map/runners.md`), not for the full run's room.

**Size.** Not too narrow: every new call is once on the real core, and both systems run where they do different things. Not overkill: the step language is not tested again (its file does not change), `do` is compared with the live session once, and refusals run on the fake client.
Edge cases are those that would give a **wrong** result without a word: a lost release, a changed original, a changed state, a file not put back. Loading a plain state on the old path is in the full suite of phase 35, which does not run here.

### 4.8 Risks
- The kept release (4.3) is where a quiet fault can hide. A1 cannot see it: the test app reads the buttons once, at the start of a frame, so a release sent at once passes (measured 2026-12-26). Row A1b does: the probe app reads 0, 8 and 15 ms into a frame. The host latches the held input when a batch starts (`host/run.c`, `azh__core_flags_begin`) and puts the items of frame 1 in after that, so a release sent early cuts the last frame short.
- Windows needs room for one copy of the game file per running emulator, and the copy takes time at each boot and each load of a left-out state. The guide says so.
- `.links` keeps the state unreadable for tools that look for `.meta` by name; that is meant, and the guide names it.

## 5. Phase 35: release 1.11.0 (item 3500)
The route of `docs/plans/phase-32.md` without its core steps, with scripts from `runs/p32`; a short file with the changed numbers, not a new plan.

1. Version 1.11.0, texts, notes. The cores, their sources and `NOTICES.md` are those of 1.10.0, byte for byte. The release tools can carry a core only from v1.6.0. A sonnet gives each tool **one** variable for the tag and its sum, and sets it to v1.10.0 (0.2-0.4 h, in the hours above):
   - `tools/mkrelease.sh`: the comment `:27-33`, the sum `:46`, the usage `:55`, the test `:71`, `carry_release` `:230-281`, `carry_source_md` `:283`, the call `:440`;
   - `tools/release_check.py`: the header `:16-22`, `CARRY_TAG` and its sum `:1358-1359`, `CARRY_DIFF_SKIP` `:1360` (used `:1398`), `CARRY_STAND_TAG` `:2144`, its self-test `:2148-2248`.
   Checked by its self-test, a dry run, and one changed byte that it must refuse.
2. Source audit by `release-legal-audit`: new Python code, the test app's button, the sound sentence.
3. Push of the branch once the checks are clean; host files from GitHub; staging, pins, fresh installs. The PC's fresh install holds **the one full suite** (5.6 GB of free memory and 7.5 GB of free commit [M], nothing else running there). On the Mac only `test_state.py` and `test_live_session_live.py`; phase 34's live files again only if the tree changed after they ran.
4. Audit of the staged files, then **Guy's word: publish**, install from GitHub on both machines, records, clean-up through ClearCache.

| Behaviour | Input | Tool | Pass |
|---|---|---|---|
| The carried cores are 1.10.0's | the staged zips | `release_check.py` | the sums of v1.10.0 |
| A state of 1.10.0 loads on 1.11.0 | the v1.10.0 fixtures of phase 32, both systems | `test_release_fixture.py` | 0 failed, 0 skipped |
| 1.10.0 refuses a state with files left out | the state of B2, one boot with the 1.10.0 install, Mac | by hand | `StateError`, "not a complete state" |
| The staged files install and run as a user gets them | fresh clone | `clone_check.sh`, both systems; the PC with the full suite | quickstart ok; 0 failed, 0 unlisted skips |

**Size.** Core gates, end-to-end recording, speed and core-crossing rows are not repeated: core and host sources do not change. One full suite, because `emulator.py` is under every test.
**Risks.** Carry mode was last used for 1.7.0 and may need more than the variable. If the PC has no room for the full run, the release waits; it is not published on a part.

### Old versions against new ones
| Pair | What must happen | Proof |
|---|---|---|
| 1.10.0's script on 1.11.0 | same results | full suite |
| 1.10.0's state on 1.11.0 | loads | fixture |
| 1.11.0's state, saved without the new option, on 1.10.0 | loads: same core, host and meta | nothing in the host's save changes [R]; not run |
| 1.11.0's state with files left out, on 1.10.0 | refused: not a complete state | the row above |
| A 1.10.0 live session with a 1.11.0 client, and the other way round | works, protocol 10 on both | live files unchanged |

## 6. What only Guy can decide
1. **Publishing 1.11.0** (phase 35, step 4). Recommended: yes, once the installs and the audit are clean. It is asked then, not now.
2. **The old `--sd-link` on Windows** links the owner's own file, so an app that writes to it changes the original. Recommended: leave it in 1.11.0 (a 1.x promise, and it costs no disk), with the warning of 4.4. The other choice is a private copy there too: safe, but it costs one copy of the file per session and changes a documented behaviour.

Building does not wait for either.

## 7. Not in this plan
- **A state library with recipes (was part 3).** Written out on paper against the two projects that could use it. `BW2-3DS/tools/state_remake.py`: 14 of its 15 rows can be said in the step language, one needs a function, three need a second seed folder; about 200 of 286 lines could go. `Gen3D/tools/emutest/lazbackend.py:104-125,207-221`:
  it takes a state in the middle of a normal scene run and needs its own log position with it, so a recipe would add a run and remove no code. The two other libraries are tied to their own job runners. One project is not enough; with `do` and `leave_links_out` that table gets short anyway. Taken up when a second project asks. The smallest form: one INI section per state with `parent`, `seed` and `steps`.
- **Room check for batch runs (N5) and a Python class for the remote PC (N6):** the limits in `pc_room.py` are the rules of one test machine, and the wrapper is short. Taken up when a second project asks.
- **`fixed_ids` for live sessions, and leaving files out of a live save:** both need a word in the live protocol or its command line; nobody asked.
- **Infrared between copies** (`BW2-3DS/docs/status/bw2/3-waiting-on-guy/1110-online-play-wireless-and-infrared.md:19-24`): needs a new core, and the app has no infrared yet either.
- **Seeded random bytes for the guest:** needs a new core, and step 0 did not need them.
- **Arguments or environment for the app** (`BW2-3DS/docs/reports/XT3.md:32`): one report, probably a core change [A].
- **Raw GPU registers and code writes that act at once** (item 2590), and the open rows of `docs/plans/roadmap-2.md` section 6: nobody has asked since.

This file still has to pass the push check when it moves to `docs/plans/`.

## 8. Answers to the review
| Finding | Taken | Where, or why not |
|---|---|---|
| B1 a left-out state must be refused by 1.10.0 | yes | 4.4 saving, step 3; proven once in section 5 |
| B2 an old `.links` beside a newer state | yes | 4.4: every save removes it, `.meta` counts first, size of the state file; B4 |
| B3 the guest could write into the state library or the original on Windows | yes | 4.4: private copy, real copies of the small files; rows B2, B3 |
| B4 a changed file was thrown away | yes, otherwise | sha256 instead of size and time, which a guest's write can leave equal; the save is refused |
| B5 the kept release must be sent, not dropped | yes, but not for `step` | 4.3. The live session leaves `step` out on purpose: `_live_holder.py:1064-1065` |
| S1 INI sample was wrong | falls away | part 3 is cut |
| S2 leave the seed's `copytree` alone | yes | 4.4; 4.6 tells projects to remove their replacement first |
| S3 `run` and `live` place links after a state boot | yes | 4.4 loading; `_live_holder.py` is in lane B's files |
| S4 list of links after a load | yes | 4.4 loading; B4 |
| S5 method of step 0 | yes | done that way, 4.1; part 4 is firm |
| S6 when is a library state old | falls away | part 3 is cut |
| S7 part 3 has one user | yes | cut; the paper test is in section 7 |
| S8 A before B, `_abi.py` owner | yes | 4.2: A, B, D in a row; `_abi.py` is B's |
| S9 `run --sd-link` has no check | yes, in part | 4.4: a line on stderr. No warning when a file was copied instead: a copy is the safe case |
| S10 `fakeemu.py` cannot test `do` | yes | 4.7, fake client |
| S11 list of places in the release tools | yes | section 5, step 1 |
| S12 repeats in the tests | yes | two-emulator row cut, Mac list in section 5 shortened |
| NIT1 `--frames` is required today | yes | 4.3 |
| NIT2 exit codes of `states` | falls away | part 3 is cut |
| NIT3 `.links` holds the full path | yes | 4.6 |
| NIT4 fixed ids with a wireless group | yes | 4.5: refused |
| NIT5 name the PC's memory numbers | yes | 4.7, PC job |
| NIT6 wording, push check | yes | section 7 |
