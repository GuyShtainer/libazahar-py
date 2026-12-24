# Phase 26 plan: graphics and sound viewers, new features in live sessions

| Rev | Date | By | What |
|---|---|---|---|
| 1 | 2026-12-24 | planner (opus) | first plan |
| 2 | 2026-12-24 | planner (opus) | the one revision, after `docs/reviews/p26-review.md` (4 blockers, 10 should, 5 small, all taken). Held input in the stems; `back` in a session worked out; V2's own `pack.json`; frames that a rewind point drains; four start flags in the recipe. Cut: the count lane (a texel budget instead) and the session verbs for the voice table and `disasm` |

Item laz-2600. Source: `docs/plans/roadmap-2.md` (phase 26), `docs/plans/phase-25.md` (what the core gives), `docs/research/option-and-texture-facts.md`, `docs/research/legal-phase-23-26.md` sections 4 and 6. Lane briefs: `docs/briefs/p26-lanes.md`.
**[C]** = read in the source, **[M]** = measured, **[I]** = concluded, not run. `AZ` = `dl/azahar-src/build-src/azahar-unified-source-2126.2/src`.

**All of it is Python, plus one key in the test app.** No core patch, no host C, no ABI change. Standard library only. The live protocol goes from 8 to 9.

**Exit gate:** every row of section 5 passes on both machines, the full suite is green on both, and `docs/USING.md` has one section per viewer. A part whose core row was dropped in phase 25 loses only its own `set` key or viewer.
**Out:** a window; a list of draw calls; which rectangle drew which texture; editing textures in place; smaller mip levels (level 0 only); a command that saves all textures of an app (legal note); a sound file from a voice's buffer (stems give the sound, and no test app plays ADPCM); GDB in a session (section 2).

## 1. Python calls

| Call | Result | Errors |
|---|---|---|
| `emu.gpu.picture(row)`, `row` a `Texture` or `Target` of phase 25 | `Picture(width, height, rgba)`: bytes, first row on top; `.save(path)` writes a PNG | `StateError` not watched, software renderer or stopped in a frame (all from phase 25); `ArgumentError` unknown format, or memory that cannot be read |
| `emu.gpu.save_textures(path, *, limit=256, alpha=False)` | `Sheet(path, drawn, skipped, dropped)`: `drawn` = `(number, Texture, box)`, `skipped` = `(Texture, reason)`, `dropped` = the core's count | as above, but one bad texture is skipped with its reason and the sheet is still written; `StateError` when the list is empty |
| `emu.gpu.depth_image(target=None, *, turn=None)` | `DepthImage(width, height, bits, values)`: `values` an `array('I')`, raw numbers; `.save(path)` a grey PNG | `StateError`: "no depth target was used in the last frame that drew" |
| `emu.voices.stems(folder, frames=600, *, inputs=(), voices=None)` | `Stems(folder, rate, frames, mix, files, rest, clipped)`: `mix.wav` and one `voice-NN.wav` per voice that sounded | below |

`emu.voices.table()`, `emu.gpu.textures()`, `.targets()`, `.watch()` and `.read()` come from phase 25 unchanged. A row's `stride` counts **pixels**, for textures and targets.

**The pictures are of memory at the end of the frame.** An app may have overwritten a texture or cleared a target after using it. USING says so in the first lines of each viewer. **After a load or a reset the lists are empty** until a frame has run. An empty list raises `StateError`: "no texture was used yet: run a frame first". No empty sheet is written. The address rule the roadmap asked to measure is not needed: `emu.gpu.read` takes the physical address of the row.

**Sheet.** Textures in order of first use, at true size, rows up to 2048 pixels wide. A side over 512 is shown at 1/2, 1/4 or 1/8, and the label says so. Label: `#3 128x64 ETC1 18012340 x4` (number, size, format, address, uses), a cube face adds `+X`. Letters come from a small built-in 5x7 font of our own. `alpha=False` draws every texel opaque, because many textures hide colour behind alpha 0; `picture()` always keeps the real alpha.
**The sheet stops at a texel budget:** `limit` textures, and 4,194,304 texels decoded in all (sixty-four of 256x256). A texture that would pass the budget is not decoded and goes to `skipped` with "over the texel budget"; smaller ones after it are still drawn. At the slowest measured rate (below) that is about 17 s.

**Depth.** Without `target` it takes the depth target with the most uses, the first in the list when two are equal. citro2d writes depth on both screens, so an app often has two. Value 0 is black; the smallest to the largest other value go from dark grey to white. Larger is nearer in citro3d's usual setup, and an app may do the reverse, so the text says "larger is brighter", never "nearer is brighter". `turn=None` turns a target 240 pixels wide upright like `shot()`: `out(x, y) = memory(column 239 - y, row x)` [I; row V1 `target` proves it]. `picture()` of a target turns by the same rule. Bit "flipped" is reported, not applied.

**Stems.** One in-memory state **and the held input**, then every pass starts by loading that state **and setting that input again**: first the full mix, during which the voice table is read after every frame to learn which voices sound, then one pass per voice with `solo`. (`run(inputs=)` leaves its last buttons held, and a load does not change that [C `emulator.py` `run`, `load_raw_state`].)
- A voice counts as sounding when it was enabled at a frame end, or its **sync count, buffer id or last buffer id changed** (a sound shorter than a frame ends as "off, buffer 0" with its id in the last buffer id [C `AZ/audio_core/hle/source.cpp:398-402`]).
- At the end, also after an error, the caller's mute mask, the state and the held input return. The emulator then stands at the start frame plus the frames that `save_raw_state()` drains.
- `rest` = the largest difference between the mix and the sum of the stems, where nothing is at the 16-bit limit; `clipped` = samples left out for that. The last conversion to whole numbers rounds each intermediate mix [C `AZ/audio_core/hle/mixers.cpp:119, :137`], so `rest` is at most the number of voices times the mixes in use. A larger value means a voice is missing or the app reacted to the sound. A clip inside one intermediate mix can hide below the limit and also raises `rest`.
- `StateError`: not the HLE sound; stopped in a frame; in a callback or a wireless group; with `mic=` (its place in the file is not in the state); while a recording, rewind, hook or GDB server is attached (a freeze may stay). `ArgumentError`: `frames` not 1..36000, bad voice id, `folder` already holds a `mix.wav`. A guest exit in a pass raises `GuestError`; finished files stay.
- USING: files the app writes on the SD card stay; with an aux effect the first 5 ms of a stem can hold an echo of the other voices [I]. **A state does not hold a voice's filter, its interpolation history or its ADPCM decoder** [C `AZ/audio_core/hle/source.h:175-196`]: a voice can click at the start, and a filtered one plays unfiltered until the app sends the filter again. Mix and stems share this, so `rest` cannot show it, and `mix.wav` can differ from a recording of the same frames.

### Texture formats
Tiles of 8x8 texels, row by row; inside a tile the index interleaves `x0 y0 x1 y1 x2 y2` [C `AZ/video_core/utils.h:11-16`]. Ids: `AZ/video_core/pica/regs_texturing.h:86-99`; decode: `AZ/video_core/texture/texture_decode.cpp:74-212`, `AZ/common/color.h:65-157`. All [C]. Small channels widen by repeating their high bits.

| Id | Name | Bits | Bytes in memory |
|---|---|---|---|
| 0 | RGBA8 | 32 | A, B, G, R |
| 1 | RGB8 | 24 | B, G, R |
| 2 | RGB5A1 | 16 | little-endian word: R 15-11, G 10-6, B 5-1, A 0 |
| 3 | RGB565 | 16 | little-endian word: R 15-11, G 10-5, B 4-0 |
| 4 | RGBA4 | 16 | little-endian word: R 15-12, G 11-8, B 7-4, A 3-0 |
| 5 | IA8 | 16 | alpha, intensity |
| 6 | RG8 | 16 | G, R; B is 0, alpha 255 |
| 7 / 8 | I8 / A8 | 8 | intensity (alpha 255) / alpha (colour 0) |
| 9 | IA4 | 8 | high nibble intensity, low nibble alpha |
| 10 / 11 | I4 / A4 | 4 | two texels per byte, the even index in the low nibble |
| 12 | ETC1 | 4 | per tile four 4x4 blocks (left, right, then below), each a little-endian 64-bit word |
| 13 | ETC1A4 | 8 | the same, each block with 8 bytes of alpha before it: a nibble per texel, index `4x + y` |

- **ETC1 word** [C `AZ/video_core/texture/etc1.cpp:17-117`]: bits 0-15 size, 16-31 sign, both by index `4x + y`; 32 flip (0 = halves left and right, 1 = top and bottom); 33 differential; 34-36 table of the second half, 37-39 of the first. Differential: base colours of 5 bits at R 59-63, G 51-55, B 43-47, plus **signed** 3-bit deltas at 56-58, 48-50, 40-42 for the second half. Else two colours of 4 bits: R 60-63 and 56-59, G 52-55 and 48-51, B 44-47 and 40-43. Size tables: (2,8) (5,17) (9,29) (13,42) (18,60) (24,80) (33,106) (47,183). Also in `docs/research/option-and-texture-facts.md:95-126`.
- **Colour targets** use ids 0 to 4 as above [C `regs_framebuffer.h:176-182`]. **Depth targets** [C `:184-188`, `color.h:166-188`]: 0 = D16, little-endian; 2 = D24, three bytes, low first; 3 = D24S8, the same and then a stencil byte (dropped). **Shadow textures** (kind 2): three depth bytes, high first, then stencil [C `AZ/video_core/renderer_software/sw_framebuffer.cpp:20-24`], shown as grey.

### Cost without numpy [M]
Plain Python with tables and slices, one 256x256 picture of random bytes (the worst case for the tables), Mac under heavy load (38 to 51): RGBA8 5 to 6 ms, RGB565 45 to 124 ms, ETC1 149 (Python 3.14) and 269 ms (3.9). So a hundred 128x128 textures take between 0.1 and 7 s, and the PNG of a 1024x1024 sheet 0.4 s. **Decision: one code path, no numpy**, on every machine the same.

### Azahar's own texture options
They go through `options=`, which exists: `citra_dump_textures`, `citra_custom_textures` [C `AZ/citra_libretro/core_settings.cpp:438-466`]. Folders in the working folder: `sys/Azahar/dump/textures/<title id>/` and `sys/Azahar/load/textures/<title id>/`. File name `tex1_{W}x{H}_{hash}_{format id}_mip{level}.png`, first row of memory on top, one file per content: two textures with the same bytes give one. Only sizes that are powers of two; a second thread writes, so a file may come a moment late.
**Whoever loads pictures writes a `pack.json` into the load folder**, because a fresh dump folder gets none [C `AZ/video_core/custom_textures/custom_tex_manager.cpp:175-205`: opened for writing before the folder exists]. Without it the core uses the old hash, and the dumped names do not match. All three keys must be there [C `:318-345`]: `{"options": {"skip_mipmap": true, "flip_png_files": true, "use_new_hash": true}}`. Rows V1 and V2 prove both options with textures we drew. If a row shows that one does not work in this build, USING lists it as not working, and nothing else changes.

## 2. Live sessions and the command line

A verb only where a session gains something. **One verb `set` for all small controls**, instead of nine verbs: one parser, one recipe line, one `run` flag.

| Phase | Feature | Session (protocol 9) | `run` | Why, or why not |
|---|---|---|---|---|
| 20 | `record()` | `record NAME FILE [--screens S] [--every N] [--no-audio]`, `record NAME --stop` | `--record FILE` | a film over many `do` calls |
| 20 | freeze | `set NAME freeze:TARGET=HEX`, `=off` | `--set` | hold a value while playing |
| 20 | `username=`, `birthday=` | `start --username --birthday MM-DD` | same | boot values |
| 20 | `on_frame`, `on_stop`, `on_log`, `on_save_written`, `stop_run` | no | no | code; `do` has `until`, `status` and the log |
| 20 | `press`, `release`, `keys` | no | no | the steps of `do` hold and release already |
| 20 | thumbnail of a state | no | no | `shot` in the same call |
| 21 | rewind | `start --rewind[=EVERY,KEEP,MB]`, `back NAME FRAMES` | no | undo while exploring; a `run` ends anyway |
| 21 | `recorded_inputs()` | no | no | `live recipe` is that |
| 22 | `backtrace()` | `backtrace NAME [--tid T] [--limit N]` | no | the first question at a stop |
| 22 | `disasm()` | no | no | a script's work; the backtrace names the place |
| 22 | `gdb_server()` | no | no | `serve()` keeps the caller's thread until the debugger leaves, so the session would answer nobody. The way: `save-state`, then a script that loads the state and serves |
| 23 | `patch=`, `mods=` | `start --patch FILE --mods DIR` | same | boot values. The patch file is copied into the session, the folder is named with a digest |
| 23 | `save_dir` | field in `status` | field in `--json` | one path |
| 25 | lid, battery, POWER, slider, steps, mute, cheats | `set NAME KEY=VALUE ...`; now-values in `status` | `--set FRAME:KEY=VALUE` | below |
| 25 | voice table | no | no | `stems` says which voices sound; the table stays in Python |
| 25, 26 | textures, targets, sheet, depth, stems | `textures NAME [FILE]`, `depth NAME [FILE]`, `stems NAME DIR [--frames N]` | no | look while exploring; from a shell: `start`, `do`, `textures`, `stop` |
| 25 | `cycles` | field in `status` | no | one number |
| 25 | `gpu.read()` | no | no | bytes at a physical address are a script's work; `peek` reads guest addresses |

**Keys of `set`:** `lid=open|closed`, `battery=0..5`, `charging=on|off`, `adapter=on|off`, `power=press`, `slider=0..1`, `steps=TOTAL[/PER_HOUR]`, `mute=0,3|none`, `cheat:NAME=on|off`, `freeze:TARGET=HEX|off`, `textures=on|off` (the watch). All pairs are checked before the first is applied. When the emulator refuses one, the reply names it and those already applied. In Python: `session.set({"lid": "closed", "battery": 1})`, and one method per verb.
- **Splitting:** a pair is one shell word, cut at its **last** `=`, so a cheat name may hold `=`, `:`, `,` or spaces (quote the word in the shell); `--set` first cuts the frame off at the first `:`. `cheat:#N` means the cheat with index N, for two of the same name. A name with a line break is refused.
- **`freeze` HEX** is 1 to 64 whole bytes **in the order they lie in memory**, the form `peek` prints, no `0x`: the 32-bit value 1000 is `e8030000`. TARGET is what `peek` takes.

**Recipe.**
- Every `set` pair except `textures` writes `# set-at: FRAME KEY=VALUE` (FRAME = the first that sees it, as `camera-at`), and the printed command gets `--set FRAME:KEY=VALUE`.
- `--username`, `--birthday`, `--patch` and `--mods` get a header line and their flag in the printed command. Patch and mods carry a digest, with a caveat line when the file is gone or changed (as `_hash_caveat` does for the app).
- A new segment (load, reset) starts with the kept values: battery, charging, adapter, slider, steps, mute, cheats, freezes at frame 1; the lid is never kept: after a load it is the state's, after a reset it is open. One pure function computes them **from the recipe's own lines** (header and `set-at` up to a frame); `back` uses it too, so nothing is kept twice.
- `stems` drains frames like `save-state` and writes the same `drain` comment. `record` and the viewers do not touch the guest and write nothing.
- **A rewind point can drain frames in the middle of a `do`** [C `_rewind.py` `_save`]. The holder keeps the `Part`s of each run through a small cutter; a gap before or between parts is drained frames. It writes a `drain` line for the gap and moves the later records of that `do` by its length, so frame numbers stay true. Such a recipe carries the caveat that exists.

**`back` to frame F** (F = now minus FRAMES):
1. It refuses to go below the first frame of the current segment, and names the oldest frame it can reach (the later of that and the rewinder's own). Straight after a load or reset nothing is reachable: "no frame of this segment to go back to".
2. *Recipe:* removes every `do`, `drain`, `set-at` and other `*-at` line that starts after F, and every input record after F; shortens the one `do` that spans F; resets `Recipe.last`.
3. *Holder:* resets what `_load_state` resets (pending and held input, the stopped and stale marks, log and SD marks) and the pictures shown. Held input is that of the last record up to F. If F is the last frame of a `do`, its trailing release waits as pending again, as it did then.
4. *Controls:* lid, battery, slider, steps, mute and cheats go back through **phase 25's step P3**. Freezes are the holder's work, because rewind undoes their writes, not the freeze: those made after F are removed, those removed after F are put back.
5. It is refused while a film is being recorded ("stop the recording first"), runs no extra frame, and answers with the frame, the segment and `stale`.

**Protocol 9** only adds. An old client on a new session: every old request and reply keeps its fields. A new verb on a session of protocol 8: today's text, "... needs live protocol 9: restart the session: it runs older code", exit code 2, as every earlier protocol does; a new start flag there the same (corrected 2026-12-24, lanes C1 and C2). The viewers and `set` are refused while stopped in a frame; `backtrace` and `back` are not. Files go where `shot` puts its own, unless `FILE` names a place.

**Help texts** follow the legal note: "Applies the patch to a copy. Use it on an app you built or are allowed to change."; "replaced files"; "save the frame's textures".

## 3. Steps

| Step | Lane | Work, with anchors | Test | Planted fault → red |
|---|---|---|---|---|
| 1 | D | new `python/libazahar/_textures.py`: `decode(data, width, height, stride, format, kind)` → RGBA bytes (`stride` in pixels), `depth_values(...)`, `size_of(...)`; pure functions on bytes | U1, U3 | ETC1 halves swapped; I4 nibbles swapped; D24 high byte first |
| 2 | D | new `_sheet.py`: font, layout, labels, reduction, budget; PNG by `images.py` `_write_png_rows(path, width, rows)`, which `p20` has: `images.py` does not change | U2 | a skipped texture stops the sheet |
| 3 | S | new `_stems.py` on `emu.run(audio=True, inputs=)`, `save_raw_state`, `load_raw_state`, `set_input`, `voices`; the table is read by an own `_split.Cutter`, also through the request layer; WAV by `_wav.py` `write_wav` | U4 | no unmute after an error; a voice of one frame missed; held input not set again |
| 4 | T | `testapp`: key `view=1` (section 4) | its host tests | key ignored |
| 5 | C1 | new `_settings.py`: parse, check, apply, text form, plus a `Cutter` for `--set`: it applies **in `before_part`** all values due at the next frame; `next_cut` = the next due frame minus 1, but always after the current one; order 25, after rewind's 20, so a rewind point comes before the change; `_split.changed` after applying. After a freeze it asks for a cut one frame on, because a new `Freezer` joins at the next part. It calls the request layer of phase 25's `_controls.py`: the public setters are refused in a callback. `_cli.py` `build_parser`, `_run_once`: `--set`, `--record`, `--username`, `--birthday`, `--patch`, `--mods` | U5 | applied one frame late; checked one by one |
| 6 | C1 | `_live_proto.py` `LIVE_PROTOCOL = 9` and its list; `live.py` `start` and `_need_flag_protocol`; start flags `--username`, `--birthday`, `--patch`, `--mods`; `_live_holder.py` `_boot` | U7, U8 | protocol left at 8 |
| 7a | C2 | `live.py` (one method and one `verb(...)` each) and `_live_holder.py` `_dispatch`: `set`, `record`, `backtrace`, status fields; `_live_recipe.py`: `set-at` in `_AT`, header lines and `_argv` for `set` and the four start flags, the kept-values function; `_new_segment` | U6 a, b; U7 | the new segment forgets the kept values |
| 7b | C2 | `start --rewind`, `back` (the five points above), the cutter for drained frames | U6 c, d, e; U7 | `back` leaves later lines; `back` leaves the freeze |
| 8 | C3 | the verbs `textures`, `depth`, `stems` in the same files | U7 | `textures` answers while not watched |
| 9 | main | `_controls.py`: `Gpu.picture`, `.save_textures`, `.depth_image`, `Voices.stems` as thin calls into steps 1 to 3; `__init__.py`, `test_api.py` | U2, U4 | |
| 10 | V | `tests/python/test_p26_live.py`, rows V1 to V5; small fixes in the new files of steps 1 to 5 | V1-V5 | V1: turn the target the other way; V3/V4: `set-at` one frame late, `back` leaves the lid's line; V5: the mix pass without the load |

| Lane | Files it may touch | Starts |
|---|---|---|
| D decoder, sheet | `_textures.py`, `_sheet.py`, `test_p26_textures.py` | **now**, on `p20` |
| S stems | `_stems.py`, `test_p26_stems.py` | **now**, on `p20`, against a fake with phase 25's names |
| T test app | `testapp/` | **now**, on `p25` |
| C1 settings, flags | `_settings.py`, `_cli.py`, `live.py`, `_live_holder.py`, `_live_proto.py`, `test_p26_settings.py`, `test_p26_live_verbs.py`, the one number in `test_p16_live.py` | when 20 to 23 are joined (typed inputs for the controls of 25) |
| C2 verbs, recipe, in two parts | C1's files and `_live_recipe.py`, `test_live_recipe.py` | after C1 **and phase 25's P3** |
| C3 viewer verbs | C2's files | after C2, step 9, phase 25's lane G and P3 |
| V live rows | `test_p26_live.py` | after C3, T and P3, on the lazpy.6 dev core |

All lanes sonnet, about 100 calls or fewer; C2 is two agents, 7a then 7b. C1, C2 and C3 run in sequence because they share three files. **Main session:** step 9, merges, docs, maps, PC runs, and the as-built review (opus, once, after V).
**Order:** D, S, T now → C1 → phase 25's lane G, P2 and P3 → C2 (7a, 7b); step 9 beside it → C3 → V → gates → review.

## 4. Test app
Existing `testapp`, one new key `view=1` (with `draw=3d`), own files `textures.c/.h`, hooked into `scene3d.c` where `cube_init` and `cube_draw` are; without the key nothing changes, and the default log lines stay.
- **14 textures of 32x16**, one per format (not square, so swapped sides show), nearest filter, each on its own 32x16 quad that no other drawing touches. Their bytes come from a small fixed number generator that **runs on across all 14**, so no two hold the same bytes (Azahar's dump writes equal bytes once). Any bytes are a valid picture, so the app needs no encoder and no art. In ETC1 blocks whose second colour would leave 0..31, the differential bit is cleared, because hardware does not define that case.
- **Two plain quads at two depths**, at fixed places, with their own depth test and depth write. All new quads are drawn beside `cube_draw`, **before** `C2D_Prepare()`, which sets citro2d's own state again every frame [C `scene3d.c` `scene3d_draw`], so nothing needs to be restored. citro2d's markers and counter write depth too, on both screens.
- `README.md` gets the key, the places and the generator. Phase 25's `testapp-tone` with `voices=2` serves the stems as it is.

## 5. Test plan
Each boot saves one in-memory state when the app is ready; parts that need the same start load it.

**Without an emulator** (seconds)

| Row | Behaviour | Input | Tool and pass |
|---|---|---|---|
| U1 | each format gives the right colours in the right places | 16x8 texels per format, worked out by hand from the table above; ETC1: one block of each mode, one with flip; one shadow texture | pytest: four named texels per format |
| U2 | the sheet holds each texture, and a bad one does not stop it | three rows on a fake `read`: a good one, an unknown format, an unreadable address; then `limit=1`; then a budget smaller than the first of two | pytest, sheet read back with `images._decode_png`: texels in their boxes, reasons in `skipped`, the second still drawn |
| U3 | depth numbers and the upright turn | D16, D24, D24S8 with one marked texel; a target 240 wide | pytest: value and place |
| U4 | stems: which voices, sums, clean-up, same input in every pass | fake emulator whose sound is a sum of known voices; `inputs` that end with a button held; one voice sounds inside one frame and shows as the real row does: off, buffer id 0, last buffer id set; a second run whose third pass ends in a guest exit | pytest: files, `rest` 0; held input at the start of each pass; mask, state and input back in both |
| U5 | each `set` key does its call at its frame; one bad pair applies nothing | one good pair per key at frame 5, one of them also at **frame 1**; a cheat named `a=b: c`; one bad value per kind | pytest with `fakeemu.py`: calls and frames |
| U6 | the recipe repeats and forgets the right things | (a) two `set`, a load; (b) the four start flags, then the patch file changed; (c) `do`, `set`, `do`, `do`, a freeze, `back` into the first of the two later `do`; (d) `do 100`, `reset`, `back 30`, `do 10`; (e) a rewind point that drains 2 frames inside a `do` with a later press | pytest: the exact printed command; (b) the caveat; (c) freeze gone, held input right; (d) refused with the text, then the reset's own command |
| U7 | each new verb and start flag | one fake session, one call each | pytest, one case per verb: reply fields; `Emulator` arguments |
| U8 | both directions of protocol 9 | a protocol 8 session file and a new verb; a client set to 8 on a new session: one `do` | pytest: restart text and exit code 2; the `do` works |

**Live**, `test_p26_live.py`, one boot per row

| Row | Input | Pass |
|---|---|---|
| V1 | `testapp` `draw=3d`, `view=1`, `citra_dump_textures=enabled`, watch on; frames run until the 14 files are there, at most 120 | `formats`: `picture()` of the 14 rows equals Azahar's own 14 PNG files, texel for texel; `sheet`: all 14 drawn, none skipped; `depth`, with the top screen's target (400 long) named: the near quad's values are all larger than the far quad's, and both differ from the background; `target`: the top colour target's picture equals `shot()` inside the 16 quads, red, green and blue only |
| V2 | the same app; load folder with our own `pack.json` (three keys, section 1) and one name from V1, holding an opaque one-colour picture we made; `citra_custom_textures=enabled` | within 120 frames that quad of `shot()` has the new colour; its neighbour has the old one |
| V3 | a live session, `draw=3d`, `view=1`, `sys=1`, `--rewind`: `do` 60; `set textures=on battery=1 slider=0.5`; `record`; `do` 30; `textures`, `depth`; `do` 30; `record --stop`; `set lid=closed`; `do` 20; `back 30`; `do` 40 | files are there and readable; the film has the frames of both calls; the app's log shows battery and slider **from the first frame after their `set`** and never a closed lid |
| V4 | the command that `live recipe` prints for V3 | same app log and same last picture as V3 |
| V5 | `testapp-tone`, `voices=2`, state at app frame 90, `stems` over 75 frames (the volume change at 150 is inside) | files for voices 0 and 1 only; `rest` at most 2; 880 Hz only in voice 1; ten more frames then sound like ten frames after a plain load of the start state |

V1's reader for Azahar's PNG files lives in the test file: colour types 0, 2, 3, 4 and 6, bit depths 1 to 8, `PLTE` and `tRNS`, all five filters, because Azahar's writer picks the smallest type by itself [C `lodepng.cpp:6513, :6868`]. `images._decode_png` reads only our own layout. Needed because Azahar's decoder is the one judge that does not share our mistakes. **Boots: 5 per machine**, about 900 frames. V1 and V2 are two, because the options are read at boot.

**Size.** *Too narrow?* Verbs `backtrace` and `stems` run only on the fake emulator: the calls below them have live rows in phase 22 and V5, and the holder only passes them on. Patch and mods in a session are proven as arguments only, for the same reason. Cube faces and shadow textures are not drawn anew: phase 25's L5 lists and reads the cube, and shadow has a typed input. D24 and D24S8 are typed only; the live scene is D16 [C: citro2d asks for depth format 0]. *Overkill?* No format has a second input, no verb a second live call. The `target` part costs no boot and is the only proof of the turn. *Too edge-heavy?* The rare cases that stay each run their own code: an unreadable texture, the budget, a voice of one frame, an exit inside a pass, a `set` at frame 1, `back` past a freeze and after a reset, a drained rewind point. All are in the unit rows, which take seconds.

## 6. Docs, gates, hours
- **USING:** new "Texture viewer", "Depth image", "Voices and stems", "Azahar's texture dump and custom textures"; 2a (`--set` and the boot flags), 2b (verbs, `set` keys, protocol 9), 10a (`set-at`), 20. The first viewer section carries: "The pictures belong to the app's author. Save them from your own app." The custom textures section names option, folder and the three keys of `pack.json`, and no packs or links. Sample pictures only from `view=1`. Also `STATUS.md`, `README.md` (one line each), `docs/map/`, both test app READMEs, `docs/storage/in-use.tsv`.
- **Gates, Mac:** `make check && make && make test-version`; the test app's host tests; under `sh tools/maclock.sh wait p26`: `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python`. **PC**, shared lock: `-m "not slow"`, `test_p26_live.py`, then the full suite with `tools/skips_check.py`. Records: `docs_check.py`, `mkmap.py`, `mkprogress.py`, `status_check.py --strict-handoff`, `map_check.py`.
- **Hours: 4 to 6**, the roadmap said 11 to 15. Basis, `docs/hours.tsv`: phase 20, close in kind, stands at 2.8 h with 1.5 h of building; lanes of phases 21, 22 and 25 took 0.03 to 0.10 h each. Here: plan and revision 0.6, review and as-built 0.5, eight lane runs 1.3, gates 0.7, main 1.5 to 2.5. A fix round after the first PC run is the likely extra hour.

## 7. Risks
1. **The core is not there yet.** D, S, T and C1 do not need it; C2, C3 and V wait for P3. If phase 25 drops steps, cheats or cycles, that key or field goes out of step 5 or 7a, with its line in U5.
2. **Memory at the end of the frame** may no longer be what was drawn. Documented; the viewer cannot see it.
3. **Azahar's dump may not work in this build** [I]. Then V1 loses its judge: replace it with `shot()` of the 14 quads against our decode (formats without alpha compare directly, the others through the app's own blend), and say so in USING.
4. **`back` in a session** ties rewind to the recipe. If U6 or V4 stays red after one fix round, `back` starts a new segment from a state file saved at F instead of trimming, and V4 replays that segment.
5. **A rewind point may drain frames in V3**, and a replay is not exact from there on. If the recipe of V3 has a `drain` line, V4 compares the log up to it and skips the last picture, and the report says so. Line numbers in `live.py`, `_live_holder.py` and `_cli.py` move while phases 20 to 23 merge: the briefs name functions first.

## 8. What Guy may want to change
1. **One verb `set`** for lid, battery, POWER, slider, steps, mute, cheats and freeze, instead of one verb each.
2. **No GDB in a live session**; a state file carries the moment to a script. The voice table and `disasm` are Python only too.
3. **Viewers are session verbs only**; `run` gets no `--textures` flag.
4. **The sheet draws every texel opaque** by default; `alpha=True` keeps transparency.
5. **Stems and rewind exclude each other**, because loading the state would throw the rewind points away.
6. **No numpy path**, though it would be faster where numpy is installed.
