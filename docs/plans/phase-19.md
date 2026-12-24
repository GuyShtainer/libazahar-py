# Phase 19 plan: measure first

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-24 | opus planner (laz-1900) | First draft from docs/briefs/p19-plan.md. Nothing built, no emulator run. |

Item: laz-1900. The table it answers: `docs/plans/roadmap-2.md`, section 4, phase 19. [C] = checked by the planner on 2026-12-24 (path or line given), [I] = inferred. `AZ` =
`dl/azahar-src/unpacked/azahar-unified-source-2126.2/`. `MAIN` = the main checkout. The phase also holds a private side test, details kept outside the repo.
## 1. Goal and exit gate
Know the facts that phases 20-25 rest on. No new feature. Exit gate:
1. Each row of section 3 has its answer, its numbers and its log path in `docs/research/phase-19-measurements.md`.
2. Section 1 of the roadmap is confirmed or changed by the rules of section 7, in the same commit.
3. The three wrong statements of section 5 are corrected and `docs_check` is 0.
4. Every script of ours went RED on its planted fault (section 3) before its result counts.
## 2. What is measured, and on which files
- **Code:** `host/`, `core/` and `testapp/` are unchanged since v1.6.0 [C]. `python/` differs in one file, `memory.py` (laz-1901, 6dc8d0bb, main loop, after this draft): `domains()` now lists the
  linear heap at 0x30000000, which M2's hashes need. So both machines run the Python of `main`, not the released one.
- **Core:** the published lazpy.5 on both machines, unpacked from `MAIN/runs/release/v1.6.0/`: Mac dylib sha256 `0451569ebd73`, Windows DLL `ffc7e9fd2e4e` [C]. Trap:
  `MAIN/build-core/azahar_lazpy_libretro.dylib` is another build (`35053e45168a`) [C]. So every run passes `--core`.
- **Test app:** `build/testapp.3dsx` (`f076f4a2c53f`), its `build/testapp.elf`, `build/testapp-tone.3dsx` (`8ab4b6a21840`) [C]. The PC gets these files, not a build.
- **The real 3D scene:** the exact app of `docs/research/real-scene-v3.md` (sha256 starts f2f80aee) is **gone**: no `.3dsx` in Gen3D's checkout has that sum, nor has any of its builds seen on the PC
  [C]. Its driver script lived in a session scratchpad and is gone too. What replaces it:
  - the app: Gen3D's present flip dev build, `projects/Gen3D/Gen3D-flipdev.3dsx`, sha256 starts 9299f4ec, 5,434,988 bytes, 2026-11-17 [C];
  - the world cache: a local folder (30 MB), its path in the git-ignored `runs/p19/scene/scene.json` [C]; a GBA game and its save, local, never named or copied into the repo;
  - the way in: START, then A presses, as in `docs/research/real-scene-j.md`; Gen3D's log `Gen3D/voxel.log` says `flip: top=WORLD` when the 3D world draws
    (`projects/Gen3D/tools/emutest/lazbackend.py:49, :54`) [C]. That it still gets there with this build is [I]; lane S proves it. The numbers are then "a real 3D scene of the same app", not a
    repeat of V3; the result file says so. Gen3D is only read, never changed, and nothing here imports its code (rules.md 8).
## 3. The measurements
Shared parts, fixed here so that the lanes can start together:
- `tools/scenes.py`: `open_scene(spec, workdir, core, base=None) -> Emulator` stopped at the scene's ready point, and `walk(spec, frames) -> inputs`. `spec` is `testapp-2d`, `testapp-3d` (control
  file through `tests/testapp_log.py:14`, 300 warm-up frames), or a JSON file with `app`, `seed`, `start` (frame, keys, length), `ready_file`, `ready_text`, `ready_max`, `settle`, `walk`. `base` is
  a working folder made once by a short boot and copied for each run: a fresh one draws a random console id (`docs/USING.md:634`), a false difference.
- `tools/quiet_run.py --lane L --log F -- CMD`: section 4. All scripts take `--scene`, `--core`, `--out` and write one JSON with every raw number.
- In the commands below `Q` = `nice -n 10 python3 -I tools/quiet_run.py --lane p19-<machine> --log <out>/load.tsv --`; `C` = that machine's core; `REAL` = `runs/p19/scene/scene.json` (git-ignored);
  `O` = `runs/p19/<machine>/<row>`. The PC runs the same lines from its tree, `python` for `python3`.
- **Planted faults, each must turn its script RED:** M1 `--plant slow`, 2 s of sleep inside one timed call. M2 `--plant poke`, one byte written into the heap of F at frame 700; the hash at 1,200
  must differ. M3 `--plant slow`, 20 ms of sleep per picture. M4 `--plant 2d`, the `.cxi` boots with `draw=2d`. M6 `--plant same`, the old instruction is written; it must say "no effect".
### M1. Time of the four state calls
- **Input:** `testapp-2d`, `testapp-3d`, `REAL`. **Tool:** new `tools/state_times.py`; it reuses `load_now` (`tools/speed_table.py:69`).
- **Command, both machines:** `Q python3 -I tools/state_times.py --scene testapp-2d --scene testapp-3d --scene REAL --rounds 20 --core C --out O`
- **One round:** `run(30)`; time `save_raw_state`, `save_state`; `run(60)`; time `load_raw_state`, `load_state`; time the next `run(60)` (`back()` pays for slow first frames too). 20 rounds in one
  instance; round 1, the cold one, is also shown alone.
- **Written down:** median, lowest, highest of each call; bytes; `k` (raw save: `frame_total` after minus before, `emulator.py:1057`); for file states the parts from the `state save` and `state
  load` lines of `host.log` (`host/state.c`). Raw states log no time; there the Python time counts, with the copy between two processes. State files are deleted after.
- **Pass:** the worst save median over both kinds and both machines is at most 1 s (test app) and 2 s (`REAL`), no load median is over 10 s, every `k` is 0.
- **Else:** a slow save: rewind's spacing becomes 600 x (median / limit), rounded up to the next 600. A load median over 10 s: 21 moves behind 25. Any `k` other than 0: the number rule of roadmap
  3.3 gets its own test in 21. The file kind stays the default unless its save median is more than 1.25 x the raw one; then 21's plan must choose again.
### M2. Does saving change the run?
- **Input:** `testapp-3d` and `REAL`, 1,800 frames of `walk`. Not the 2D scene: the CPU draws it, so the flush of AZ src/core/core.cpp:968-969 has less to do there [I], and 3D runs the same code and
  more. **Tool:** new `tools/save_effect.py`.
- **Command:** `python3 -I tools/save_effect.py --scene testapp-3d --scene REAL --core C --out O` on the Mac; on the PC the same without `REAL` (another GPU driver, same code). Not a timing run: it
  needs the lock, not a quiet machine.
- **Four runs per scene, each from a copy of the same base folder, each three batches of 600:** N1 and N2 save nothing, F makes a file state after frames 600 and 1,200, R a raw state. N2 is the
  control: if N1 and N2 differ, the scene does not repeat and says nothing about saving.
- **Compared:** a picture every 100 frames (`run(shots=...)`, limit 64, `_abi.py:71`); the sound of each batch (`audio=True`); at 600, 1,200 and 1,800, before the save, a hash of each memory region
  from `emu.memory.domains()` (`memory.py:277`).
- **Pass:** N1 = N2, and F and R equal N1 in pictures, sound and all regions. **One case to read with care [I]:** the flush writes GPU results to guest memory, so `vram` and `linear` may look newer
  after a save in an unchanged run. If only those two differ, it passes, and USING says so.
- **Else:** the promise of `back()` is "equal to a run with the same rewind setting". N1 differs from N2 on `REAL`: only the test app's result counts. **Sound:** the test app is silent [I], so its
  sound proves nothing. `REAL` counts only if its samples are not all zero. If they are, one more set runs with `testapp-tone.3dsx` (its made-up sound component: `tests/python/dsp_component.py`).
- **One more step in R:** load the raw state of 600, replay to 1,200, compare with R's own 1,200. That is `back()` in small. A difference goes to 21's plan.
### M3. Cost of one raw picture per frame
- **Input:** `testapp-3d`, 600 frames; then `REAL`, 600 frames, because reading back a heavier picture may wait longer for the GPU [I].
- **Tool:** new `tools/picture_cost.py`. A shot inside `run()` is always a PNG and at most 64 per batch (`emulator.py:808`, `_abi.py:71`) [C], so a raw picture in every frame needs one call per
  frame. Three ways, in turn: (a) `run(600)`; (b) `run(1)` x 600; (c) `run(1)` + `screens()` + a copy, x 600.
- **Command, both machines:** `Q python3 -I tools/picture_cost.py --scene testapp-3d --scene REAL --repeats 5 --core C --out O`
- **Written down:** frames a second of each way, lowest and median of 5; cost of a call (b - a) and of a picture (c - b) in ms.
- **Pass:** the lowest (c) of `testapp-3d` is above 60 frames a second on both machines; `REAL` too. **Else:** video takes every second frame by default (phase 20). Only `REAL` fails: every frame
  stays the default and USING gives the number. The video encoder's cost is not in this; phase 20 measures it.
### M4. Does our core boot an unencrypted `.cxi`?
- **From the code:** the loader accepts it (AZ src/core/loader/loader.cpp:24-38, 102-105) and refuses only encrypted ones (AZ src/core/file_sys/ncch_container.cpp:239-242) [C].
- **Input:** `testapp.elf` packed by `3ds-toolkit/tools/bin/makerom` (v0.19.0 [C]) with a copy of `3ds-toolkit/3ds-tool-template/app.rsf` (`EnableCrypt: false` [C]): `makerom -f ncch -target t
  -exefslogo -elf build/testapp.elf -rsf runs/p19/cxi/app.rsf -o runs/p19/cxi/testapp.cxi -DAPP_TITLE=testapp -DAPP_PRODUCT_CODE=CTR-P-HBRW -DAPP_UNIQUE_ID=0xFF3FF -DAPP_SYSTEM_MODE=64MB
  -DAPP_SYSTEM_MODE_EXT=124MB -DAPP_SAVE_SIZE=0K` (the flags of the template's own `cia` target, its Makefile:136-144). That it packs without an icon is [I].
- **Tool:** new `tests/p19_cxi.py`. **Command, Mac, 1 run of each file:** `python3 -I tests/p19_cxi.py --cxi runs/p19/cxi/testapp.cxi --cia runs/p19/cxi/testapp.cia --core C --out O`
- **Steps:** `python -m libazahar info` says `ncch`, and byte 0x18F has bit 0x04 (no encryption). Boot the `.3dsx` and the `.cxi` with `draw=3d ready_at=600`; stop on the log text `ready f=600` with
  `stop_every=1`; hash `screens()` there and on the next 4 frames. The app's own frame 600, not the host's, because the two formats may need a different number of frames to start [I].
- **Pass:** both reach 600, the five pictures are the same, allowing one fixed shift of a frame, and the logged `f`, `k`, `tx`, `ty` fields match.
- **Else:** before "no" is written, one more pack with `APP_SYSTEM_MODE_EXT=Legacy`: a packing mistake is not a fault of the core. Still no: `mods=` and `.cia` move to 25.
- **Also:** the same pack with `-f cia`, given to `python -m libazahar run`. Expected: a typed error, a non-zero exit code, no crash (fix 3 of section 5). Signal handlers first (rules.md 5). One
  machine is enough: the loader is the same code.
### M5. Unwind entries: done, not a lane
Result: `docs/research/unwind-tables.md` (agent of 2026-12-24). Pass rule: every C function has an entry in `.debug_frame`, the C++ app too. **It failed for the C library**, and `.ARM.exidx` would
not help. Roadmap 3.4 already carries the change (prologue reading in 22).
### M6. Does a write to code memory take effect?
- **Input:** `testapp` with `bp=2` and `elf=`. A thread on core 1 calls `bp_core1` every 10 frames and the app logs its result (`testapp/source/hooks.c:93, 113-126, 190`) [C]. The instruction:
  `bp_core1+8`, `add r3, r3, #1` = `0xE2833001` at 0x101A58 in this ELF [C: objdump]. The new one: `add r3, r3, #100` = `0xE2833064`.
- **Tool:** new `tests/p19_codewrite.py`. **Command, both machines, 3 fresh boots each:** `python3 -I tests/p19_codewrite.py --core C --repeats 3 --out O`. Both, because the translator has a
  separate back end for ARM64 and for x64 [I].
- **Steps:** run 300 frames, so the code is translated. (1) `emu.memory.write_u32`, read it back, run 60 frames. (2) Add and remove a breakpoint on `bp_target`, called only at frame 120, run 60
  frames. (3) Write the old instruction back, run 60, then the breakpoint step again, run 60.
- **How it is read:** the log's `value` grows by x + 1 at each call, x being the app's frame, about 10 x `calls`. The new instruction makes that x + 100. All 5-6 calls of a block must agree.
- **Pass:** step 2 takes effect and is undone the same way in step 3. **Else:** step 1 works in all repeats on both machines: the detour of roadmap 3.5 is dropped. Step 1 works only sometimes, or on
  one machine: the detour stays. Neither works: the fix in the write export is a must-have of 25.
## 4. What makes the numbers true
- **One job per machine.** Mac: `sh tools/maclock.sh wait p19-mac`, released in a `trap`. PC: the folder `D:/lazpy/p8/pc.lock`, made with `mkdir`, and the memory rule of our PC scripts (at least 5
  GB RAM and 8 GB commit free). A lock binds only our lanes, so `quiet_run.py` also counts other emulators and notes them.
- **M1 and M3 are timing runs. Nothing of ours runs beside them on that machine:** no builder lane, no test, no second copy. So Mac timing starts only after all lanes are merged. The PC does not
  wait for that.
- **Quiet, Mac:** 1-minute load under 6 from start to end (the rule of real-scene-v3), on mains power. **Quiet, PC:** whole CPU under 10% for 30 s before the start and under 25% during it, no other
  emulator, no `C:\lazpy\ALONE`. The power plan ("Balanced" today) is written down, not changed.
- **`quiet_run.py`** waits up to 60 minutes for quiet, then samples every 10 s into `load.tsv`: load or CPU, the five busiest processes by name, power source. It ends with `quiet` or `loaded`, which
  goes into the result. It never stops a process. **Planted fault:** `--max-load 0` must give `loaded`.
- **The Mac was not quiet when this was written:** load 11.30 at 19:48, an editor's code indexer and a plugin helper at about one core each [C]. Load only makes our calls slower, so **a pass on a
  loaded machine is a pass** (written "at most"); a fail on one is no result and is repeated when quiet. **Order:** the three ways of M3 and the four calls of M1 alternate inside each repeat, so a
  slow minute hits all of them.
## 5. Doc fixes (lane D)
1. `STATUS.md:238-239` (Known limits) says each Windows state load leaves about two handles open. Patch 0013 fixed it in 1.4.0 (`STATUS.md:131-134`) [C]. **Delete the two lines.**
2. `docs/USING.md:615-616`, "The bytes are the core's whole state (hundreds of MB on a real game), so keep few of them." **New text:** "The bytes are the core's whole
   state, compressed by the core: 3.9 MB for the real 3D scene we measured, more for a larger app. Saving and loading take time (0.3 to 7 s on record)." M1's numbers replace these.
3. `python/libazahar/_cli.py:712`, "the .3dsx / .cia / .elf file to run", and `python/libazahar/live.py:1284`, "the .3dsx / .cia / .elf file" [C]. **New text:** "the .3dsx or .elf file to run (a
   .cia cannot be run)" and "the .3dsx or .elf file (a .cia cannot be run)". No test pins the old text [C: grep in tests/]. The help of `info` (`_cli.py:699`) is right and stays. Checks: `python3 -I
   tools/docs_check.py`, and the fast tests of the CLI and live. No other wrong `.cia` claim in `README.md`, `STATUS.md`, `docs/USING.md`, `python/` [C: grep].
## 6. Lanes (cheap agents, each in its own worktree; the main loop merges and runs `mkmap`)
| Lane | Does | May touch | Starts | Machine |
|---|---|---|---|---|
| D | section 5 | `STATUS.md`, `docs/USING.md`, `_cli.py`, `live.py` | at once | none |
| B | `scenes.py`, `quiet_run.py` | those two files in `tools/` | at once | one short boot |
| T1 | M1's script | `tools/state_times.py` | at once, against section 3's signatures | short boots |
| T2 | M2's script | `tools/save_effect.py` | at once | short boots |
| T3 | M3's script | `tools/picture_cost.py` | at once | short boots |
| X | M4, script, packs, run and answer | `tests/p19_cxi.py`, `runs/p19/cxi/` | at once | Mac |
| W | M6, script, and its Mac run | `tests/p19_codewrite.py`, `runs/p19/mac/` | at once | Mac |
| S | the real scene: seed, `scene.json`, a picture that shows the 3D world | `runs/p19/scene/` | when B is merged | Mac |
| P | the PC tree `D:/lazpy/p8/p19`: `git archive`, the published host and core zips, test apps, `REAL`'s files; quickstart runs | `runs/p19/pc/` | at once; again after the merge | PC |
| R-pc | PC queue: M6, M2 (test app), M3, M1 | `runs/p19/pc/` | scripts merged, S and P done | PC, alone |
| R-mac | Mac queue: M2, then in the quiet window M3, M1 | `runs/p19/mac/` | all lanes above done | Mac, alone |

- D to P (nine) can be open together; a boot on the Mac takes the lock. `runs/p19/`, the host build and the test apps are `MAIN`'s, given by path: a worktree has none of them. The two R lanes run
  side by side, on different machines. P copies no GBA game: the PC has the same file, found by sha256.
- Phase 20 also edits `USING.md`, `_cli.py` and `live.py`. **D merges before any lane of 20 starts.** Phase 20's plan can go on meanwhile. `tests/p19_*.py` are one-off checks. 22 and 23 turn them
  into tests or delete them.
## 7. Results
One file for all, `docs/research/phase-19-measurements.md`: per row the question, the answer in one line, the table, quiet or loaded, date, core and app sums, log path; M5 links `unwind-tables.md`.
The R lanes write their JSON and a draft table in `runs/p19/`; the main loop moves the tables. Then section 1 of the roadmap:

| Finding | Change in section 1 |
|---|---|
| all pass | one line under "What phase 19 can change": "Measured, the order stands", with the link |
| M1: a load over 10 s | 21 moves behind 25. Only saves are slow: new spacing in 3.3, order stands |
| M2 not equal | wording in 3.3 and in 21's goal, order stands |
| M3 under 60 | the video default in 20, order stands |
| M4 no | `mods=` and `.cia` move from 23 to 25, both hour estimates change |
| M6 neither way | the write fix joins 25's must-have list |
| a fault Python or the host can fix / one that needs the core | a fix phase before 20 / 25 moves forward to where the fix is needed |

A fault with no quick cause becomes its own item and holds 20 only if 20 builds on that part.
## 8. Size of the tests
Each question has one input per code path: M1 has three scenes because state size sets the time; M2 one 3D test scene and the real one; M4 one app in two formats; M6 one instruction. **Too narrow?**
One real scene, one Mac, one PC: enough to choose defaults, not to promise speeds. M6 patches code on core 1 only; the clearing is per core and the same code (patch 0020). M4 runs on the Mac only.
**Overkill?** 20 rounds and 5 repeats cost minutes, and the roadmap asks for them; M2 on the PC could go, but it is the only check of the flush on another GPU driver. **Too edge-heavy?** No: no
broken files, no many-copies case. The `.cia` refusal is one call and proves a text we correct.
## 9. Hours, risks, what needs Guy
- **Hours: 5-7 agent hours.** Basis, `docs/hours.tsv`: 101 build runs average 0.45 h, 27 measuring runs 0.34 h. Here 7 builders, 4 runs, and the plan, review and main loop. Less on the clock,
  because lanes overlap. The wait for a quiet Mac is not in it.
- **Risks:** the Mac never gets quiet: the one-way rule of section 4, and the PC gives the other set. The new Gen3D build does not reach the 3D world: lane S stops after two tries, and M1-M3 run
  with the test app only, marked "no real scene"; then the 2 s limit stays open and 21's plan must say so. `makerom` refuses the ELF: M4 stays open and 23's plan starts with it.
- **Needs Guy:** nothing to start. It helps if the editor's code indexer is off, or the editor is closed, during the Mac timing window (about 15 minutes [I]).
- **He may want to flip:** a pass on a loaded Mac counts; Gen3D's present build stands in for the lost one; the `.cxi` check on one machine; the default file kind unless 1.25 x slower.
