# laz-2600: review of the phase 26 plan (rev 1)

Fresh adversarial review, 2026-12-24, opus. Read only: everything below comes from reading code. Nothing was built or run, so each "goes red" or "fails" is a conclusion, not a measurement.
Paths without a prefix are in the main checkout. `AZ` = `dl/azahar-src/build-src/azahar-unified-source-2126.2/src`. `P` = `docs/plans/phase-26.md`. `B` = `docs/briefs/p25-lanes.md`. Python files are those of worktree `p21`, host files those of `p25`.

**Verdict: go with changes.** Lane T can start now; lane D after findings 13 and 15, lane S after findings 1, 5 and 14. The live lanes (C1 to C3) need findings 2, 3, 6 and 8 in the plan first.

## Question 1: must phase 25 add something to the core or host?

**No export is missing, so no second core rebuild is needed for one.** Checked for:

- one texture of each of the 14 formats, a cube face, a shadow texture, a colour target and a depth target: address, width, height, format and kind from the row, plus the physical read, are enough. The read flushes the GPU's copy first. A depth row appears when the draw uses a depth buffer (`AZ/video_core/renderer_vulkan/vk_rasterizer.cpp:552-555`);
- one stem: voice mask, voice table, in-memory state;
- every key of `set` (P:91): lid, battery, charging, adapter, POWER, slider, steps, mute and cheats each have an ABI 12 call; freeze is Python; `textures` is the watch.

**Three details in the core briefs should be settled before lanes C and D of phase 25 start.** Both wait for lane A, which is at work. If they are missed, phase 26 can still work around them, (c) only in part.

| | Gap | Exact change |
|---|---|---|
| a | **The unit of `stride`** (texture row word 7) is stated nowhere. In the core one struct holds bytes per tile row (`TextureInfo::stride`), another holds pixels (`SurfaceParams::stride`). A decoder that guesses wrong shears every picture | Brief D: "word 7 = pixels, for textures and targets" (or bytes, but one of them, in the header). Or drop `stride` from `decode()` (P:103): these textures have no padding, so the width gives it |
| b | **A second `tex_watch(1)`.** The host sends it again after every load and reset (`host/controls.c:474-476`). Brief D says the lists are "allocated by `tex_watch(1)`", not what a second call does: a leak, or the list of the time before the load | Brief D, item 3: "`tex_watch(1)` while on empties both lists and allocates nothing" |
| c | **A sound that starts and ends inside one video frame.** At the end of its buffer the voice sets `enabled = false`, `last_buffer_id = current`, `current_buffer_id = 0` (`AZ/audio_core/hle/source.cpp:398-402`). At the frame end the row shows "off, buffer 0", and the sync count need not have moved. The rule at P:34 misses this voice | Brief C: free voice word 33 = `last_buffer_id` (`AZ/audio_core/hle/source.h:155`). P:34: "... or its sync count, buffer id **or last buffer id** changed". Without word 33, compare words 19 to 21 (sample number, address, length) too; that still misses the same buffer played twice |

## Findings

### BLOCKER

**1. Stems: the second pass starts with the first pass's held buttons.** P:33, P:105. `run(inputs=)` folds its steps into `emu._held` (`python/libazahar/emulator.py`), and `load_raw_state` does not put that back. If `inputs` ends with a button down, the mix and the first stem run with different input: `rest` is large and the files are wrong.
Change P:33: "One in-memory state **and the held input**, then every pass starts by loading the state **and setting that input again**". P:35: the input returns at the end too, also after an error. U4: its `inputs` end with a button held, and the fake checks the held input at the start of each pass.

**2. `back` after `reset` gives a command that does not repeat the session.** P:75, P:93. The sequence:

    do "wait 100"; reset --shot; back 30; do "wait 10"; recipe

A reset breaks the input journal but keeps the frames before it reachable (`_rewind.py:246-249`). `back` lands before the new segment's first frame, while the printed command boots from the reset's SD copy.
Change P:93: "`back` refuses to go below the first frame of the current segment, and names the oldest frame it can reach." Add this case to U6.

**3. `back` trims too little and restores too little.** P:93.
- *Recipe.* `_trim` (`_live_recipe.py`) keeps every `# do` and every `drain` line, and `_frames_run` takes the largest. Shortening only "the last `do` line" leaves the frame count too high after two `do` calls. Change: "`back` to frame F removes every `do`, `drain`, `set-at` and other `*-at` line that starts after F, shortens the one `do` that spans F, and resets `Recipe.last`."
- *Holder.* Rewind restores the guest, not the holder. `back` must also reset what `_load_state` resets (held input, pending input, the stopped and stale marks, kept pictures, NFC, the SD marks), plus the kept values that go into the next segment's header.
- *Freezes.* Rewind undoes a freeze's writes, not the freeze. After `back` past it, the word stays frozen while its `set-at` line is gone. Change: "`back` removes freezes made after F and puts back those removed after F."
- *Dependency.* Lid, battery, slider and the rest go back only through phase 25's step P3 (`docs/plans/phase-25.md:122`), which this plan does not name. Add P3 to the start condition of C2 (P:121) and V (P:123).

U6 as written (one `back` past the second `set`) stays green with all four gaps. It needs two `do` lines after F and one freeze after F.

**4. Row V2 cannot pass as written, and the USING advice is wrong.** P:65, P:155. `PrepareDumping` opens `dump/textures/<id>/pack.json` for writing without making the folder (`AZ/video_core/custom_textures/custom_tex_manager.cpp:175-205`); the folder appears later, with the first texture. In a fresh working folder there is no `pack.json` to copy. Without one in the load folder the old hash is used, and the dumped file name does not match.
Change P:155 and P:65: the test and the reader write their own `pack.json`, whose `options` hold all three keys: `skip_mipmap`, `flip_png_files`, `use_new_hash: true`. Also: custom textures load on a second thread, so the row runs frames until the quad changes, with a cap; and the replacement picture is opaque.

### SHOULD

**5. A stem is not exactly the sound of the uninterrupted run.** P:36-38. A state does not hold a voice's filters, its interpolation history or its ADPCM decoder state (`AZ/audio_core/hle/source.h:175-196` leaves out `filters`, `interp_state`, `adpcm_state`). After the load a filtered voice plays unfiltered until the app sends the filter again, and a voice may click at its start. Mix and stems share this, so `rest` cannot show it.
Change: say so at P:38 and in USING, and say that `mix.wav` can differ from a recording of the same frames.

**6. `--rewind` does change the recipe.** P:93 says it writes nothing. Saving a rewind point can drain frames (`_rewind.py`, `_save`: it compares `info.frame_total` with the frame). A point inside a `do` then runs frames the recipe never notes, and every later line is off by that number. V4 would go red now and then.
Change: "after each `do`, if `frame_total` grew by more than the frames asked for, the holder writes a `drain` line". One case in U6.

**7. V1's PNG reader needs more than "all five filters".** P:160. Azahar writes through lodepng with automatic colour choice on (`lodepng.cpp:6513, :6868`), so a file can be grey, grey with alpha, palette, RGB or RGBA, at 1, 2, 4 or 8 bits.
Change: "colour types 0, 2, 3, 4 and 6, bit depths 1 to 8, PLTE and tRNS, five filters".
Same row, two more lines: the test waits for the 14 files with a cap (second thread), and `target` compares RGB only, because `shot()` has alpha 255.

**8. Four start flags are missing from the printed command.** P:73, P:80. `--username`, `--birthday`, `--patch` and `--mods` have no recipe header line, and `_argv` does not print them.
Change step 7: header lines and flags for all four; patch and mods with their digest, and a caveat line when the file is no longer there. One case in U6.

**9. The generator can make V1 lose files.** P:130. `DumpTexture` skips a texture whose data hash it has already written. Two formats of equal byte size, filled from the same generator start, give one file.
Change: "the generator runs on across all 14 textures, so no two hold the same bytes".

**10. "The scene writes no depth of its own" is false.** P:131. `C2D_Prepare` turns the depth test on with all writes enabled, so markers and counter write depth on both screens. V1 sees two depth targets, and "the one with the most uses" (P:31) may tie or pick the bottom screen.
Change P:131: drop the sentence. P:31: add a tie rule, the first in the list. V1 passes the top screen's target (400 long) by name. The new quads also set their own depth test and restore citro2d's.

**11. V3's faults can stay green.** P:156, step 10. There is no `do` between `set lid=closed` and `back`, so a closed lid can never reach the log, whether `back` works or not. And "`set-at` one frame late" shows only if that exact frame is logged, but `sys=2` does not log every frame.
Change: `set lid=closed`, `do` of 20 frames, `back 30`, `do`; fixed frame numbers; `sys=1`, or a `set` placed on a logged frame.

**12. Apply `set` values before a part, not at a cut.** P:107. The call itself is allowed: the request layer is not refused inside a cutter (`audio_count` and the freezer do the same), only the public setters are. But `at_cut` never runs before frame 1, so `--set 1:lid=closed` would come late.
Change step 5: "apply in `before_part`, for all values due at the next frame; `next_cut` = the next due frame minus 1; order after rewind's (20), so a rewind point comes before the change; call `_split.changed` after applying". A value applied after frame N-1 is first seen by frame N, the same as `camera-at`. U5: add `FRAME = 1`.

**13. Lane D cannot start "from main".** P:117. `images.py` on `p20` differs from main and already has `_write_png_rows(path, width, rows)`, which is the "second entry" of step 2 (P:104).
Change: lane D starts on `p20`, and step 2 uses that function.

**14. Lane S needs phase 25's names first.** P:118. `p20` has no `emu.voices`. The lane can start only with a fake whose names match the later `_controls.py`.
Change: its brief fixes them: `voices.table()`, `solo`, `mute`, `muted` and the field names of a row, copied from phase 25's plan.

### NIT

**15.** P:58 leaves out what the ETC1 decoder needs besides bit numbers: the modifier table, the places of the base and delta colours, that deltas are signed, and what flip means (0 = halves left and right, 1 = top and bottom). Point lane D to `docs/research/option-and-texture-facts.md`.
**16.** P:36: the reason given for the bound on `rest` is inexact. The difference comes from the last conversion to whole numbers (`mixers.cpp:119, :137`). The bound itself holds. A clip inside one intermediate mix can hide below the 16-bit limit.
**17.** P:91: say how a cheat name with `=`, `:`, `,` or a space is written, and the byte order and size in `freeze:TARGET=HEX`.
**18.** P:158: 75 frames are enough for V5; the change at 150 needs only a few frames after it.
**19.** P:29: after a load or reset the lists are empty until a frame has run. `textures` and `save_textures` should say "run a frame first", not return an empty sheet.

## The other questions in short

**2. Formats and turn.** The table (P:45-56), the tile order, the ETC1 bit numbers, the alpha of ETC1A4, D16, D24, D24S8 and the byte order of shadow textures all match the source. The turn at P:31 is right: citro2d's screen target is set up without a flip. D16 for the live scene is confirmed: citro2d asks for depth format 0. Azahar's own PNG has memory row 0 on top, the same as `picture()` of a texture.

**3. Stems.** Each load gives the same start: the core builds a new sound unit on load and nothing carries over. The host sends the mute mask again. An attached freeze writes before each part in every pass, so it changes nothing between passes. Drained frames are covered at P:35. Open: findings 1 and 5.

**4. Live protocol.** Finding 2 names the sequence; 3, 6 and 8 give three more ways to a wrong command. A `set` made exactly at F agrees on both sides: rewind drops it, and `_trim` drops its line.

**5. Cutter.** Allowed, and it agrees with `camera-at` if done as in finding 12.

**6. Rules and faults**

| Row | Planted fault | Result |
|---|---|---|
| V1 | target turned the other way | red |
| V2 | none planted | cannot pass today (finding 4) |
| V3, V4 | `set-at` one frame late | can stay green (finding 11) |
| V3 | `back` leaves later lines | can stay green (findings 3 and 11) |
| V5 | mix pass without the load | red: the first samples after a load differ from an uninterrupted run |
| U4 | no unmute after an error; one-frame voice missed | red, but the fake must show such a voice as the real row does: off, buffer 0 (question 1c) |
| U6 | new segment forgets the kept values | red |

**7. Size**
- *Cut:* lane M (P:113, P:124, P:161; 4 boots). Its numbers only decide a limit (risk 5). Let `save_textures` stop at a texel budget and list the rest in `skipped`; one more line in U2 proves it.
- *Cut:* U8's second direction down to one `do`: `status` and `stop` take the same path.
- *Question:* the verbs `voices` and `disasm`. A session gains little from either; both stay in Python.
- *Missing:* held input in the stems (U4), a `set` at frame 1 (U5), `back` after `reset`, two `do` lines and a freeze past F, a drained rewind point, and the start flags (U6).
- *Keep:* V1 and V2 as two boots, because the options are read at boot. All other rows start from a saved state or need their own boot.

**8. Lanes.** No two lanes that run at the same time touch one file; C1, C2 and C3 share files but run in sequence. T can start now on `p25`: what it needs is merged there. D can start now, but on `p20` (finding 13). S can start now on `p20` with fixed names and a fake (finding 14). C2 and V wait for phase 25's P3 as well (finding 3).
