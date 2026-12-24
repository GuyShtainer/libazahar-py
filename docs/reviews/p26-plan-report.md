# Phase 26 plan: report (laz-2600, planner, 2026-12-24)

Plan: docs/plans/phase-26.md (rev 1). Nothing built, booted or committed.

## 1. What phase 25 must still add or keep
**The core and the host need nothing new.** The entry points of ABI 12 are enough for every viewer.

Lane G (`_controls.py`, not started) and step P2 need these four points in their briefs:
1. **Every column reaches Python.** `Texture`: kind, face, addr, width, height, format, levels, stride, uses. `Target`: kind, addr, width, height, format, uses, flipped, viewport. The viewer needs `stride`, `kind` (shadow) and `face`; an unknown format stays readable as "0x..".
2. **A request layer without the callback refusal.** P2 refuses the public setters inside a callback. `run --set FRAME:...` and the stems must set a control or read the voice table between two parts of a run, from an internal cutter. So the refusal belongs in the thin public method in `emulator.py`, not in the function of `_controls.py` that sends the request.
3. **`emu.gpu.read` gets no small cap of its own.** The largest texture is 1024x1024 RGBA8, 4 MiB. The host call has no cap; the guest reads' cap (64 MiB) would also be fine.
4. **`voices.muted` returns the caller's mask as kept,** so that stems can put it back.

Keep as planned (the core lanes B to E are being built):
- the voice mask stays after an in-memory load, and a muted voice is still mixed into a scratch buffer: the stems stand on both;
- words 0, 1 and 22 of the voice row (enabled, sync count, buffer id): they find the voices that sounded;
- `read_phys` flushes the GPU's copy first; kinds 0 to 4 and their format numbers; the last list stays after a frame without drawing;
- `testapp-tone` with `voices=2`, `testapp` with `cube=1` and `sys=N` (both merged on branch p25).

ADPCM words 24 to 32 have no user in phase 26. That is no reason to touch the patch now.

## 2. What I checked and how
- Read: the brief, roadmap, phase 25 plan and lane briefs, phase 20 to 23 plans, the legal note, the option and texture research, live code, recipe, command line, splitter, rewind, the test apps on p25, and p25-f's host calls.
- Texture and depth formats, ETC1, tile order, shadow depth, target ids: read in the Azahar source, file and line in the plan.
- Azahar's texture dump: read `custom_tex_manager.cpp` :241-290 and `UploadSurface`. It decodes with its own decoder, so its PNG files can judge ours.
- Mixer rounding: read `mixers.cpp` and `source.cpp:28-56`; the bound for `rest` comes from there.
- **Measured:** a scratch decoder in plain Python on random bytes, 256x256, best of 3, Mac at load 38 to 51. RGBA8 5.7 / 4.9 ms, RGB565 45 to 78 / 61 to 124 ms, ETC1 149 / 269 ms (Python 3.14 / 3.9). Its output was not compared with anything: it is a time, not a proof of the decoder.
- `python3 -I tools/docs_check.py`: 5 PASS. `python3 -I tools/map_check.py`: OK. The plan is under 200 lines.

## 3. What I could not check
- How many textures a real scene binds per frame: needs the new core. Lane M counts it; it decides `limit=256`.
- That Azahar's dump and custom textures work in this build. Rows V1 and V2 show it; risk 3 has the fallback.
- The turn of a 240 wide target (`column 239 - y, row x`): concluded; V1 `target` proves it.
- That the scene's depth target is D16 (citro2d's screen target): from memory, marked [I].
- Whether a new working folder may already hold `sys/Azahar/load/` before the first boot (V2): I saw `mkdir(exist_ok=True)` and no "must be empty" rule in Python, and did not read the host for it.
- Decode times on the PC.

## 4. Open points
- `memory.py` `_WINDOWS` probes linear memory only at 0x14000000, so `domains()` and `search()` probably miss the 0x30000000 linear heap. Not part of this phase; worth its own small item.
- The roadmap's "each new live verb has one test" is met on the fake emulator. Live, `set`, `textures`, `depth`, `record` and `back` run; `backtrace`, `disasm`, `stems` and `voices` do not (reason in section 5 of the plan).
- The roadmap's hours (11 to 15) look high: 4 to 6, basis in section 6.

## 5. For the main session
- Lanes D (decoder, sheet), S (stems) and T (test app) can start after the review, before the new core.
- Row for this file in docs/storage/in-use.tsv; hours row; the plan's line in docs/map/plans.md if you keep one per phase.
- Lane briefs come with the revision.
