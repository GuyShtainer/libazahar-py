# Review of the phase 19 plan (Rev 0), 2026-12-24

One fresh adversarial review of `docs/plans/phase-19.md` (laz-1900). Read-only: nothing built, no emulator run by the reviewer.
[C] = checked by the reviewer in code, files or recorded output. [I] = inferred. Line numbers without a file name are the plan's.
The private side test was reviewed apart; its details are kept outside the repo.

## Verdict: go with changes
One blocker: M2's control run is itself flushed by the measuring, so M2 as written cannot answer its question. The rest are SHOULD and NIT.
M4 and lane S were answered while this review ran, so two lanes can go.

## BLOCKER
**B1. M2 hashes memory in the middle of the run, and that read flushes the GPU cache in the control too (lines 53-58).** [C]
- `emu.memory` reads go through `lazpy_read_memory` -> `ReadBlock` (patch 0001). For every page the GPU has cached, `ReadBlock` first calls
  `RasterizerFlushVirtualRegion(..., Flush)` (AZ src/core/memory.cpp:213-221); that covers both linear windows and VRAM (:338-340).
- So N1 and N2, hashed at 600 and 1,200, get nearly the flush that M2 wants to detect. If the flush changes the run, all four runs change alike and M2 passes.
- What a save does beyond that is `gpu->ClearAll(true)`, which also drops the cached surfaces (AZ src/core/core.cpp:968-969), and the drain.
- The exception at lines 57-58 (`vram` and `linear` may differ) has no ground: each read flushes first, so the hashes are of up-to-date memory in every run.
  It would only hide a real difference, in the two regions where one is most likely.
- **Change:** hash memory once, at 1,800, in N1, N2, F and R. The middle of the run is covered by the pictures, the sound and the app's log (S1).
  Delete "One case to read with care" and write "any region that differs is a fail; name the region and the first differing address". The R replay
  (line 61) needs a hash at 1,200: take it in a separate run, or compare pictures and log only.
- **Planted fault then:** the poke at 700 must show in the hash at 1,800 (line 36 says 1,200). See N2 for the address.

## SHOULD
**S1. M2 leaves out the SD folder and the app's own log (line 55).** [C] The test app logs every frame with `f v s t k tx ty td cx cy`, `s` being the system
tick and `t` the clock (`tests/python/test_determinism.py`, SAME). That is the sharpest detector of a time shift by the drain, and it costs nothing.
**Change:** compare all log rows, and a sha256 list of the SD tree at the end of each run.

**S2. M2's region hashes need two rules (lines 55-56).** [C] One read is at most 0x4000000 bytes (`_abi.py:97`, `memory.py:220`), and `linear` has two windows,
so names get `.2` by count (`memory.py:277`). **Change:** hash in chunks under the cap; match regions by base and size, never by name.

**S3. "`back()` in small" tests the wrong kind of state (line 61).** [C] The default of roadmap 3.3 is the file state with its SD folder; the plan replays from a raw one, which
leaves the SD log ahead of the guest. Held input also survives a load (`test_held_input_across_load_state`). **Change:** do it in F with the file state of 600, set the input that was
held at 600 before the first frame, and compare pictures, log and SD at 1,200.

**S4. M1 times the second call after the first has paid (lines 41, 47).** `save_state` runs right after `save_raw_state` with no frame between, so the drain and the flush are already done; the loads
are back to back too. [C: the order; I: the size of the effect] The 1.25 x rule then compares unlike things. **Change:** swap the order in every round and run 30 frames between any two timed calls.

**S5. M1's planted fault may stay green (line 36).** [C: arithmetic] A 2 s sleep in one of 20 calls does not move a median. In every call it still does not reach the 10 s load limit.
**Change:** `--plant slow` sleeps in every round, 3 s in the saves and 11 s in the loads, with `--rounds 3`.

**S6. "A pass on a loaded machine is a pass" holds only for one-sided limits (lines 104-105).** It is safe for the save limit, the load limit and 60 fps. It is not safe for the 1.25 x
rule (47), b - a and c - b (67), or a new spacing (46). **Change:** say that those need a `quiet` run. This matters today: load was 36 at 20:00. [C]

**S7. The sound part will need the tone app from the start (lines 59-60).** [C] The real scene's seed has a `3ds/dspfirm.cdc` of 0 bytes, so that scene is probably silent. [I]
**Change:** make `testapp-tone.3dsx` with `write_component` a fixed third M2 scene for sound (N1, N2, F, R), not a fallback found at the end of the queue.

**S8. Lane order: needless waits, and one gap (lines 114-131).**
- R-mac starts after "all lanes above", which includes R-pc; line 129 says the two run side by side. **Change:** "D, B, T1-T3, W merged".
- M2 is no timing run (line 51): start it on the Mac when T2 is merged. The PC's test-app rows need not wait for S either.
- Phase 20's lanes may start once D is merged, so they can load the Mac in the timing window. **Change:** "no phase 20 lane builds or boots on the Mac from the start of R-mac's timing part to its end".

**S9. Which core and which host on the Mac (lines 18, 129).** [C] `MAIN/build/libazhost.dylib` (40983903cbb9) is not the published one (20596f0bf419), while the PC uses the
published zips. No lane unpacks the Mac core, and two copies already exist (`runs/p19/cxi/core`, `runs/p19/scene/core`). **Change:** one folder, `runs/p19/mac/v1.6.0/`, with the
published core and host, made by the main loop; every Mac run passes `--core` and sets `LAZ_HOST` (`_paths.py:27`).

**S10. The lock name is shared (line 96).** [C] `maclock.sh release` checks only the name, so with `p19-mac` for all, one lane's `trap` can free another lane's lock.
**Change:** `p19-<lane>`; set the `trap` only after `wait` returned 0; the calling shell takes the lock, `quiet_run.py` never does.

**S11. `quiet_run.py`'s planted fault waits an hour first (line 103).** `--max-load 0` can never become quiet, so it uses up the 60 minutes. **Change:** add `--max-wait S` and run the fault with 0.

**S12. M4 and lane S are done; cut them (lines 70-81, 122, 124).** [C]
- `docs/research/cxi-boot.md`: the `.cxi` boots, five pictures and 604 log rows are equal, the `.cia` gives a `BootError`. Missing against the plan: the planted `draw=2d` fault, a non-zero
  exit code of the CLI for the `.cia`, and Windows. **Change:** drop lane X and `tests/p19_cxi.py`; add the first two to lane D as one short run.
- `runs/p19/scene/`: the present build reaches `flip: top=WORLD` at frame 1,669, and a second run gave the same 22 pictures. **Change:** drop lane S, replace [I] at line 26 with this,
  and fix line 25: the keys are those in `scene.json` (A, START, START, A x 3, then B), not "START, then A".
- First number for M1, one sample at load 27: this scene's state is 12.6 MB and serializing took 1.49 s, near the 2 s limit. Line 110's "3.9 MB for the real 3D scene we measured, more for
  a larger app" should give both sizes.

## NIT
- **N1 (43).** The host logs `k` and the bytes of a raw save (`raw state save k=... bytes=...`, `host/state.c:667`); read those. `k` counts VBlanks only, so `k = 0` does not show that the guest stood still. [C]
- **N2 (36).** M2's poke names no address; the app may overwrite it, or free memory may never be read. Use `watch_word` through `elf=`: the app writes it only with `watch=`. [C]
- **N3 (34-35).** `Q` is notation: zsh does not split `$Q`, so write a function or the full line. On the PC the lines run in MSYS2 `bash -l` (runners.md), where `nice` exists; PowerShell has none. [C: runners.md; I: `nice` there]
- **N4 (100).** The PC limit of 25% CPU includes our own run: 4 of 16 threads. Say so, or subtract our processes, or a good run may read `loaded`. [I]
- **N5 (32, 33).** `python3 -I` leaves the script's folder off `sys.path`; each script must insert `tools/`, `tests/` and `python/`, as `speed_table.py` does. [C]
- **N6 (38-46).** `walk` in `scene.json` is 360 frames; `walk(spec, 1800)` must repeat it and end with nothing held. [C: length]
- **N7 (section 6).** No lane owns the rows in `docs/storage/in-use.tsv` for `runs/p19/` and the PC tree (rules.md 10). Give it to the main loop.

## Checked and right
- M6: `bp_core1+8` is `0xE2833001` and `0xE2833064` is `add r3, r3, #100`. Adding and removing a breakpoint each end in a cache clear on every core (patch 0020), and the write export
  clears nothing (patch 0001), so steps 1 and 2 separate the two cases. [C]
- The limits of M1 and M3 are those of roadmap-2.md:155 and :157. [C]
- Section 2: only `python/libazahar/memory.py` and tests differ from v1.6.0; the core, test app and Gen3D sums match. [C]
- Section 5: all three statements are wrong as the plan says, at the lines it gives; no test pins the old help text. [C]
- M5: `docs/research/unwind-tables.md` says what line 83 says. [C]
- File overlaps between lanes: none. D against phase 20 is handled at line 131. [C]

## Size
- Cut: lanes X and S (S12); M6 from 3 boots to 1 per machine, since equal boots repeat [I]. Keep M2 on the PC: it is the only check on another GPU driver.
- Missing: S1 (log and SD) and S3 (the default kind of state).
