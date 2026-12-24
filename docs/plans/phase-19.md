# Phase 19 plan: measure first

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-24 | opus planner (laz-1900) | First draft from docs/briefs/p19-plan.md. Nothing built, no emulator run. |
| 1 | 2026-12-24 | same planner | The one revision after `docs/reviews/p19-review.md`. Two lanes gone (their questions are answered), M2 rebuilt. Lanes start from this. |

Item: laz-1900. The table it answers: `docs/plans/roadmap-2.md`, section 4, phase 19. [C] = checked in code or files, [M] = measured, [I] = inferred. `AZ` =
`dl/azahar-src/unpacked/azahar-unified-source-2126.2/`. `MAIN` = the main checkout. The phase also holds a private side test, details kept outside the repo.
## 1. Goal and exit gate
Know the facts that phases 20-25 rest on. No new feature. Exit gate:
1. Each row of section 3 has its answer, its numbers and its log path in `docs/research/phase-19-measurements.md`.
2. Section 1 of the roadmap is confirmed or changed by the rules of section 7, in the same commit.
3. The three wrong statements of section 5 are corrected and `docs_check` is 0.
4. Every script of ours went RED on its planted fault before its result counts.
## 2. What is measured, and on which files
- **Python:** that of `main`. It differs from v1.6.0 in one file, `memory.py` (laz-1901, 6dc8d0bb): `domains()` lists the linear heap at 0x30000000 too, and a window name covers all its runs. M2 needs
  that. `host/`, `core/` and `testapp/` are unchanged since v1.6.0 [C].
- **Core and host:** the published ones on both machines, from the zips in `MAIN/runs/release/v1.6.0/`. Core lazpy.5: Mac `0451569ebd73`, Windows `ffc7e9fd2e4e`. Mac host: `20596f0bf419` [C]. Trap:
  `MAIN/build-core/` and `MAIN/build/libazhost.dylib` are other builds. So the main loop unpacks both zips once into `MAIN/runs/p19/mac/v1.6.0/`; every run sets `LAZ_HOST` and passes `--core`.
- **Test app:** `MAIN/build/testapp.3dsx` (`f076f4a2c53f`), `testapp.elf`, `testapp-tone.3dsx` (`8ab4b6a21840`) [C]. The PC gets these files, not a build.
- **The real 3D scene (`REAL`):** `MAIN/runs/p19/scene/scene.json` (git-ignored; keep `seed`, `core` and `try4` beside it). The exact app of `docs/research/real-scene-v3.md` is gone; this is Gen3D's
  present flip dev build (sha256 starts 9299f4ec). It reaches its 3D world on the published core: `flip: top=WORLD` at host frame 1669, twice, with equal pictures [M]. The screen is still flat at that
  frame, so `settle` 180 is needed [M]. The result file says "a real 3D scene of the same app", not a repeat of V3. Gen3D is only read, and nothing here imports its code (rules.md 8).
## 3. The measurements
Shared parts, fixed here (lane B builds them, the others use them as written):
- `tools/scenes.py`: `open_scene(spec, workdir, core, base=None) -> Emulator` and `walk(spec, frames) -> inputs`. `spec` is `testapp-2d`, `testapp-3d`, `tone` or a JSON path.
  - The JSON is read as it stands: `app`, `seed`, `start` = `[{frame, keys, length}]`, `ready_file`, `ready_text`, `ready_max`, `settle`, `walk` = `{frames, presses, shots}` (`shots` is not used here).
  - `open_scene` stops at the ready frame + `settle`. The B presses in `start` come after the ready frame, so they never run. Test-app scenes: control file through `tests/testapp_log.py:14`, 300
    warm-up frames; `tone` also needs `write_component(seed)` (`tests/python/dsp_component.py:12`).
  - `walk` repeats the 360 frames of the scene until `frames`, and nothing is held at the end. The test-app scenes use the same four presses.
  - `base`: a folder made once by a short boot and copied for each run, booted with `fresh_sd=True`. A new folder draws a new console id (`docs/USING.md:650`), a false difference.
- `tools/quiet_run.py --log F [--max-wait S] -- CMD`: section 4. It never takes a lock.
- Every script takes `--core` and `--out`, the scene scripts `--scene` (repeatable) and `--plant`. Each writes one JSON with every raw number and ends with one line `PASS`, `FAIL` or `LOADED`. `python3 -I`
  drops the script's folder from the path, so each script inserts `tools/`, `tests/` and `python/` itself, as `tools/speed_table.py:22` does.
- In the commands `C` = that machine's core file, `REAL` = the path above, `O` = `MAIN/runs/p19/<mac or pc>/<row>`. Write them out: zsh does not split a variable. The PC runs the same lines in MSYS2
  `bash -l` through the lane's `cenv.sh` (runners.md:131-144), `python` for `python3`.
### M1. Time of the four state calls (timing)
- **Input:** `testapp-3d` and `REAL`, a small and a large state. **Tool:** new `tools/state_times.py`, using `load_now` (`tools/speed_table.py:69`).
- **Command, both machines:** `nice -n 10 python3 -I tools/quiet_run.py --log O/load.tsv -- python3 -I tools/state_times.py --scene testapp-3d --scene REAL --rounds 10 --core C --out O`
- **One round:** the four calls, `run(30)` between any two, so no call profits from the flush of the one before. Odd rounds: raw save, file save, raw load, file load; even rounds: file first in both
  pairs. Then `run(60)`, timed, because `back()` pays for slow first frames too. 10 rounds in one instance; round 1, the cold one, is also shown alone. After 4 minutes a scene stops, never under 6 rounds.
- **Written down:** median, lowest, highest of each call; bytes and `k` from `host.log` (`raw state save k=... bytes=...`, `host/state.c:667`, and the `state save` and `state load` lines with their
  parts). `k` counts VBlanks only, so 0 does not prove that the guest stood still. State files are deleted after.
- **Pass:** the worst save median is at most 1 s (test app) and 2 s (`REAL`), no load median over 10 s, every `k` 0. First sample for `REAL`: 12,589,071 bytes, 1.49 s at load 27 [M], near the limit.
- **Else:** a slow save: rewind's spacing becomes 600 x (median / limit), rounded up to the next 600. A load median over 10 s: 21 moves behind 25. Any other `k`: the number rule of roadmap 3.3 gets its
  own test in 21. The file kind stays the default unless its save median is over 1.25 x the raw one; then 21's plan chooses again.
- **Planted fault:** `--plant slow --rounds 3 --scene testapp-3d`: every save sleeps 3 s and every load 11 s inside the timed part. Both limits must fail.
### M2. Does saving change the run?
- **Input:** 1,800 frames of `walk` in `testapp-3d`, `tone` (it is there for the sound) and `REAL`. Not the 2D scene: the CPU draws it, so a flush has less to do [I]. **Tool:** new `tools/save_effect.py`.
- **Command, Mac:** `nice -n 10 python3 -I tools/save_effect.py --scene testapp-3d --scene tone --scene REAL --core C --out O`. PC: `testapp-3d` only: the GPU driver is what differs there, the sound code is the same. Not a timing run.
- **Four runs per scene, each from a copy of the same base, in three batches of 600:** N1 and N2 save nothing; F makes a file state after 600 and 1,200; R a raw state there. N2 is the control.
- **Memory is hashed once, after frame 1,800, in all four.** Reading memory flushes the GPU cache (AZ src/core/memory.cpp:213-221) [C], so a hash in the middle would do to N1 what a save does.
- **Compared:** a picture every 100 frames (`run(shots=...)`); in `testapp-3d` every log row in all fields of `SAME`
  (`tests/python/test_determinism.py:16`), tick and clock included; the sound of each
  batch (`audio=True`; it counts only if not all zero, and `tone` must not be); a sha256 list of the SD folder at the end; all memory of `domains()` in blocks of 64 KB (one read is at most 0x4000000
  bytes, `_abi.py:97`), regions matched by base and size, never by name.
- **Pass:** N1 = N2, and F and R equal N1 in everything. Any region that differs is a fail; the report names it and the first differing block. **Else:** the promise of `back()` is "equal to a run with the
  same rewind setting". N1 differs from N2 in a scene: that scene says nothing about saving, and the others count.
- **`back()` in small, in F after the hash:** load the file state of 600 (the default kind of roadmap 3.3), set the input held at 600 (none in this walk, so all neutral; held input survives a load), run
  600, and compare pictures, log rows and SD list with F's own at 1,200 (taken before that save). A difference goes to 21's plan.
- **Planted fault:** `--plant poke --scene testapp-3d` writes `watch_word` (through `elf=`; the app writes it only with `watch=`) in F at 700. The hash at 1,800 must differ, in that block.
### M3. Cost of one raw picture per frame (timing)
- **Input:** `testapp-3d` and `REAL`, 600 frames each; a heavier picture may wait longer for the GPU [I]. **Tool:** new `tools/picture_cost.py`.
- A shot inside `run()` is always a PNG and at most 64 per batch (`emulator.py:808`, `_abi.py:71`) [C], so a raw picture per frame needs one call per frame. Three ways, in turn: (a) `run(600)`;
  (b) `run(1)` x 600; (c) `run(1)` + `screens()` + a copy, x 600.
- **Command, both machines:** `nice -n 10 python3 -I tools/quiet_run.py --log O/load.tsv -- python3 -I tools/picture_cost.py --scene testapp-3d --scene REAL --repeats 5 --core C --out O`
- **Written down:** frames a second of each way, lowest and median of 5; cost of a call (b - a) and of a picture (c - b) in ms.
- **Pass:** the lowest (c) is above 60 frames a second in both scenes on both machines. **Else:** video takes every second frame by default (phase 20). Only `REAL` fails: every frame stays the default and
  USING gives the number. The encoder's cost is phase 20's. **Planted fault:** `--plant slow` sleeps 20 ms per picture; (c) must fail.
### M4. Does our core boot an unencrypted `.cxi`? Yes, done
Result: `docs/research/cxi-boot.md` [M]: five equal pictures, 604 equal log rows, and the `.cia` is refused with a `BootError`. `mods=` stays in 23. Lane D adds what is missing, on the Mac, with the packs
in `MAIN/runs/p19/cxi/` and its `quick.py`: (1) the planted fault, the `.cxi` with `draw=2d`, must give different pictures; (2) `python3 -m libazahar run <the .cia> --frames 60` must exit 3. Windows: not tried.
### M5. Unwind entries: done
Result: `docs/research/unwind-tables.md`. Pass rule: every C function has an entry in `.debug_frame`, the C++ app too. **It failed for the C library**, and `.ARM.exidx` would not help. Roadmap 3.4 already
carries the change (prologue reading in 22).
### M6. Does a write to code memory take effect?
- **Input:** `testapp` with `bp=2` and `elf=`. A thread on core 1 calls `bp_core1` every 10 frames and the app logs its result (`testapp/source/hooks.c:93, 113-126, 190`) [C]. The instruction:
  `bp_core1+8`, `add r3, r3, #1` = `0xE2833001` at 0x101A58 [C]. The new one: `add r3, r3, #100` = `0xE2833064`.
- **Tool:** new `tests/p19_codewrite.py`. **Command, both machines, one boot:** `nice -n 10 python3 -I tests/p19_codewrite.py --core C --out O`. Both, because the translator has a separate back end for
  ARM64 and for x64 [I].
- **Steps:** run 300 frames, so the code is translated. (1) `emu.memory.write_u32`, read it back, run 60 frames. (2) Add and remove a breakpoint on `bp_target`, called only at frame 120, run 60
  frames. (3) Write the old instruction back, run 60, then the breakpoint step again, run 60.
- **How it is read:** the log's `value` grows by x + 1 at each call, x being the app's frame, about 10 x `calls`. The new instruction makes that x + 100. All 5-6 calls of a block must agree.
- **Pass:** step 2 takes effect and is undone the same way in step 3. **Else:** step 1 works for every call on both machines: the detour of roadmap 3.5 is dropped. Step 1 works for some calls, or on one
  machine: the detour stays. Neither works: the fix in the write export is a must-have of 25. **Planted fault:** `--plant same` writes the old instruction; it must say "no effect".
## 4. What makes the numbers true
- **One job per machine.** Mac: `sh tools/maclock.sh wait p19-<lane>`. The calling shell takes it and sets its `trap ... release` only after `wait` returned 0. PC: the folder `D:/lazpy/p8/pc.lock`, made
  with `mkdir`, and at least 5 GB RAM and 8 GB commit free. A lock binds only our lanes, so `quiet_run.py` also counts other emulators and notes them.
- **Quiet, Mac:** 1-minute load under 6 from start to end (the rule of real-scene-v3), on mains power. **Quiet, PC:** the CPU of programs that are not ours under 10%, for 30 s before the start and all
  through, no other emulator, no `C:\lazpy\ALONE`. The power plan is written down, not changed.
- **`quiet_run.py`** waits for quiet (`--max-wait`, default 3600 s), then samples every 10 s: load or CPU, the five busiest programs, power source. The result says `quiet` or `loaded`. It stops no
  program but its own child. **Planted fault:** `--max-load 0 --max-wait 0` must run at once and give `loaded`.
- **On a loaded machine** a pass of a one-sided limit counts (1 s, 2 s, 10 s, 60 frames a second), because load only makes our calls slower; it is written "at most" or "at least". A fail there is no
  result. The 1.25 x rule, b - a, c - b and a new spacing need a `quiet` run.
- **The Mac timing window: one block, about 10 minutes, never over 15.** M3 (about 3 minutes), then M1 (about 7), one lock, nothing between. Basis [I]: V3 ran this app at 536-571 frames a second; a state
  call of `REAL` takes about 1.5 s; loads at the slow end of our record (7 s) meet the 4-minute stop of a scene. All planted faults and a `--rounds 2` rehearsal run before the block, on a loaded Mac.
  From its start to its end nothing of ours runs on the Mac: no lane of 19, and **no phase 20 lane builds or boots an emulator there**. The main loop opens it when Guy says that the Mac is free.
## 5. Doc fixes (lane D)
1. `STATUS.md:238-239` says each Windows state load leaves about two handles open. Patch 0013 fixed it in 1.4.0 (`STATUS.md:131-134`) [C]. **Delete the two lines.**
2. `docs/USING.md:615-616`, "The bytes are the core's whole state (hundreds of MB on a real game), so keep few of them." **New text:** "The bytes are the core's whole state, compressed by the core: 3.9 and
   12.6 MB in the two real 3D scenes we measured. Saving and loading take time (0.3 to 7 s on record)." M1's times replace these.
3. `python/libazahar/_cli.py:712`, "the .3dsx / .cia / .elf file to run", and `python/libazahar/live.py:1284`, "the .3dsx / .cia / .elf file" [C]. **New text:** "the .3dsx, .elf or unencrypted .cxi file to
   run (a .cia cannot be run)", and the same without "to run". The help of `info` (`_cli.py:699`) is right and stays. Checks: `python3 -I tools/docs_check.py`, the fast tests of the CLI and live.
## 6. Lanes (sonnet agents, each in its own worktree; the main loop merges, runs `mkmap` and keeps `docs/storage/in-use.tsv`)
`runs/`, the core, the host and the test apps are `MAIN`'s, given by full path: a worktree has none of them.
| Lane | Builds and runs | May touch | Waits for | Machine | Hands back |
|---|---|---|---|---|---|
| D | section 5, then the two short checks of M4 | `STATUS.md`, `docs/USING.md`, `_cli.py`, `live.py`, `runs/p19/cxi/` | the unpacked zips (M4 part only) | Mac, 3 boots | `docs_check` and test lines, exit code, equal or not |
| B | `scenes.py`, `quiet_run.py`; one boot of each scene; the planted fault | those two files in `tools/` | the unpacked zips | Mac, 4 boots | stop frame of each scene, planted line |
| W | M6: script, planted fault, Mac run | `tests/p19_codewrite.py`, `runs/p19/mac/m6/` | the unpacked zips | Mac, 2 boots | answer per step, planted line, JSON path |
| P | the PC tree `D:/lazpy/p8/p19`: published zips, test apps, `REAL`'s files with a `scene.json` of PC paths; quickstart runs | that tree, `runs/p19/pc/` | nothing | PC, 1 boot | sums of the files, quickstart line |
| T1 | M1's script, planted fault, rehearsal | `tools/state_times.py`, `runs/p19/mac/m1/` | B merged | Mac, short | planted line, rehearsal times |
| T2 | M2's script, planted fault, the real Mac run | `tools/save_effect.py`, `runs/p19/mac/m2/` | B merged | Mac, about 20 boots | verdict per scene, planted line, JSON path |
| T3 | M3's script, planted fault, rehearsal | `tools/picture_cost.py`, `runs/p19/mac/m3/` | B merged | Mac, short | planted line, rehearsal numbers |
| R-pc | M6, M2, M3, M1 in this order | `runs/p19/pc/` | T1-T3, W merged; P done | PC, alone | a table per row, `quiet` or `loaded` |
| R-mac | the window of section 4: M3, M1 | `runs/p19/mac/` | D, B, T1-T3, W merged; the word that the Mac is free | Mac, alone | a table per row, `quiet` or `loaded` |

- D, B, W and P start at once, then T1-T3; a boot on the Mac takes the lock. R-pc and R-mac do not wait for each other. P copies no GBA game: the PC has the same file, found by sha256.
- Phase 20 also edits `USING.md`, `_cli.py` and `live.py`: **only its L5 and its docs step wait for D**; its other lanes run beside these, outside the window. `tests/p19_codewrite.py` is a one-off; 22 turns it
  into a test or deletes it. Every script is merged only with its planted fault seen RED.
## 7. Results, and the size of the tests
One file, `docs/research/phase-19-measurements.md`: per row the question, the answer in one line, the table, quiet or loaded, date, sums, log path; M4 and M5 link their files. The R lanes and T2, W write JSON
and a draft table in `runs/p19/`; the main loop moves the tables. Then section 1 of the roadmap:

| Finding | Change in section 1 |
|---|---|
| all pass | one line under "What phase 19 can change": "Measured, the order stands", with the link |
| M1: a load over 10 s | 21 moves behind 25. Only saves are slow: new spacing in 3.3, order stands |
| M2 not equal | wording in 3.3 and in 21's goal, order stands |
| M3 under 60 | the video default in 20, order stands |
| M6 neither way | the write fix joins 25's must-have list |
| a fault that Python or the host can fix / one that needs the core | a fix phase before 20 / 25 moves forward to where the fix is needed |

A fault with no quick cause becomes its own item and holds 20 only if 20 builds on that part.
**Size of the tests.** One input per code path. M1 has two scenes because state size sets the time. M2 has one scene for 3D, one for sound and the real one. M6 is one instruction and one boot. *Too
narrow?* One real scene, one Mac, one PC: enough to choose defaults, not to promise speeds. M6 patches core 1 only; the clearing runs on every core (patch 0020). *Overkill?* Cut: the two answered lanes and
two of M6's three boots. M2 stays on the PC as the only check on another GPU driver. *Too edge-heavy?* No broken files and no many-copies case.
## 8. Hours, risks, what needs Guy
- **Hours: 5-6 agent hours.** Basis, `docs/hours.tsv`: 101 build runs average 0.45 h, 27 measuring runs 0.34 h. Here 6 building lanes, 3 that set up or measure, plan, review and main loop.
- **Risks:** the Mac never gets quiet: the one-sided limits still count, the PC gives the rest. `REAL`'s save lands near 2 s: then only a `quiet` run decides. N1 and N2 of `REAL` differ: `testapp-3d` and
  `tone` carry M2. The PC cannot load `REAL`: its M1 and M3 rows say "test app only".
- **Needs Guy:** one quiet block of about 15 minutes on the Mac, on mains power, editor closed or idle (its code indexer took a full core today). Nothing else, and nothing to start.
- **He may want to flip:** a one-sided pass on a loaded Mac counts; Gen3D's present build stands in for the lost one; the file kind of state stays the default unless it is 1.25 x slower.
## 9. Review answers
| Finding | Answer |
|---|---|
| B1, S1-S11, N1-N7 | taken as written (S3 in F after the hash; S7 as scene `tone`; N2 through `elf=`; N7 to the main loop) |
| S12 | taken; the state sizes went into doc fix 2 without "more for a larger app". New: the help text of fix 3 now names `.cxi`, because M4 says yes |
| Size | taken: lanes X and S and two boots of M6 are gone |
