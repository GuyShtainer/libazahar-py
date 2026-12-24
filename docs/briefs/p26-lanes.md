# laz-2600: the lanes of phase 26 (D, S, T, then C1, C2, C3, then V)
**Goal:** texture viewer, depth image and one sound file per voice in Python, and the new features of phases 20 to 26 in live sessions and on the command line.
Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Read `~/.claude/python-golden-rules.md` before Python, `~/.claude/c-golden-rules.md` before C.
**The plan is `docs/plans/phase-26.md` (rev 2); its text wins over this page.** Read only the parts your section names. Item: laz-2600. A lane is a sonnet agent, about 100 calls or fewer.

| Lane | Branch from | May start | Beside |
|---|---|---|---|
| D | `p20` (a9d95c22) | **now** | S, T, all of phase 25 |
| S | `p20` (a9d95c22) | **now** | D, T, all of phase 25 |
| T | `p25` | **now** | D, S; phase 25's core lanes (they do not touch `testapp/`) |
| C1 | `p26` with phases 20, 21, 22 and 23 joined | when they are joined | phase 25 |
| C2 part 1, then part 2 (two agents) | `p26` with C1, and with phase 25's lane G, P2 and P3 in | after those | main's step 9 |
| C3 | `p26` with C2, D, S and step 9 | after C2 and step 9 (so P3 is in) | nothing in the live files |
| V | `p26` with all lanes, and the joined lazpy.6 dev core | after C3, T and P3 | nothing else that boots an emulator |

**Main session.** Makes branch `p26` from the joined line of phases 20 to 23; one worktree per lane, `.claude/worktrees/p26-<lane>`; rows in `docs/storage/in-use.tsv`. T is merged into `p26`, not into `p25`: phase 25's gates keep the test app they were built with. Step 9 (`_controls.py`, `__init__.py`, `test_api.py`), docs, PC runs and the as-built review are main's. After each of C1, C2, C3: `test_live_recipe.py`, `test_live_cli.py`, `test_p16_live.py`, `test_run_replay_flags.py` once.

**All lanes**
- `MAIN` = the main checkout, read-only for you except `MAIN/runs/p26/<lane>/`. `AZ` = `MAIN/dl/azahar-src/build-src/azahar-unified-source-2126.2/src`: read it, never change it.
- Work in your worktree, by absolute paths. Touch only the files your section lists. Commit there per step, exact paths, identity and trailer by rule 4. No push, no agents, never a bare `git stash`. Never stop a process you did not start.
- Names, signatures, error texts, `set` keys and recipe line forms of the plan are final. If the code contradicts an anchor or makes one impossible, stop and report. Lines move while phases merge: find the function by its name.
- Standard library only, Python 3.9. No new dependency, no numpy path.
- **Guy's rule for tests: each one is necessary, the set is minimal, and it starts from the quickest state.** Build your rows of plan section 5, no others.
- Run only your own tests, in the foreground, `timeout: 600000`: `python3 -m pytest -q <files>`. Never the whole suite. Only lane V boots an emulator.
- Each planted fault: seen RED in the test it names, undone, green again. Quote both lines. If it SURVIVES, say so and strengthen the test, not the fault. A fault never stays in a commit.
- No local path and no other project's name in a tracked file or commit message. Before the last commit: `python3 -I tools/docs_check.py`, `python3 -I tools/status_check.py --strict-handoff`.
- Report: `/tmp/libazahar-py-p26-<lane>-report.md` (commits, test lines word for word, each fault RED or SURVIVED, what stays unproven, text for the docs). Hand back in about 15 lines.

## D: decoder, depth and sheet (about 80 calls)
**Waits for:** nothing. **Files:** `python/libazahar/_textures.py`, `python/libazahar/_sheet.py`, `tests/python/test_p26_textures.py`. **Read:** plan section 1 "Sheet", "Depth", "Texture formats", "Cost"; steps 1 and 2; rows U1 to U3; `docs/research/option-and-texture-facts.md:95-126`; `images.py:71-132`; on doubt the core: `AZ/video_core/texture/etc1.cpp:17-117`, `AZ/video_core/texture/texture_decode.cpp:74-212`, `AZ/video_core/utils.h:11-16`.
1. **`_textures.py`**, pure functions on `bytes`, nothing imported from `emulator.py`:
   - `size_of(width, height, stride, format, kind)` → bytes to read: `stride * height * bits / 8`. `stride` is in **pixels**, for textures and targets.
   - `decode(data, width, height, stride, format, kind)` → RGBA bytes, first row of memory on top. `format` is the number or phase 25's name. Kinds: 0 texture, 1 cube face, 2 shadow, 3 colour target, 4 depth target. Kind 2 gives grey. Unknown format, a size not a multiple of 8, or too few bytes: `ArgumentError`.
   - `depth_values(data, width, height, stride, format)` → `array('I')`, and `upright(width, height, items, item_bytes)`: `out(x, y) = memory(column 239 - y, row x)` for a target 240 wide.
   - Speed as in the plan: a table per 16-bit format (65,536 entries, built at first use), slices for the 8-bit and 32-bit formats, tiles by a fixed list of 64 indexes. No loop over single channels where a slice does it.
   - ETC1: flip 0 = halves left and right, 1 = top and bottom; the deltas are signed; the table of the first half is bits 37-39.
2. **`_sheet.py`**: small data classes `Picture`, `Sheet`, `DepthImage` as in plan section 1 (`Picture.save`, `DepthImage.save` write PNG files); `draw(rows, read, path, *, limit, alpha, dropped, budget=4_194_304)`, where `rows` are objects with phase 25's texture fields and `read(address, size)` gives bytes.
   - Field names (from phase 25's row): `kind, face, address, width, height, format, levels, stride, uses, flipped, viewport`. Read them in **one** function `_fields(row)`, so that main can rename in one place.
   - The font: 5x7, our own drawing, only the letters the labels need (digits, `A-Z`, `#`, `x`, `+`, `-`, space). Never copy a font from anywhere.
   - `skipped` reasons: the error text of the bad texture; `"over the limit"`; `"over the texel budget"`. After a texture over the budget the next smaller ones are still tried.
   - PNG through `images._write_png_rows(path: Path, width: int, rows: Sequence[bytes])` (RGBA rows, top to bottom). **Do not change `images.py`.**
   - An empty list: `StateError("no texture was used yet: run a frame first")`.
3. **Tests** U1 to U3. Work the expected texels out by hand from the plan's table and write the sum into a comment; do not take them from your own decoder.

**Faults:** ETC1 halves swapped → U1; I4 nibbles swapped → U1; D24 high byte first → U3; a skipped texture stops the sheet → U2.
**Report also:** the time of one 256x256 picture of random bytes in RGBA8, RGB565 and ETC1 (one line).

## S: stems (about 80 calls)
**Waits for:** nothing: phase 25's voices do not exist on `p20`, so build against a fake. **Files:** `python/libazahar/_stems.py`, `tests/python/test_p26_stems.py`. **Read:** plan section 1 "Stems", step 3, row U4; `_split.py:33-135` (`Part`, `Cutter`, `attach`, `detach`) and `_Loop.step`; `emulator.py` `run`, `set_input` :1089, `save_raw_state` :1223, `load_raw_state` :1233; `_wav.py:44`; `docs/plans/phase-25.md`, row "voices" and the voice row.
1. **The names you may use** (phase 25, final): `emu.voices.table()` → 24 rows; `emu.voices.mute(*ids)`, `.unmute(*ids)` (none = all), `.solo(id)`, `.muted` = the kept mask, bit n = voice n. Row fields: `enabled`, `sync_count`, `buffer_id`, `last_buffer_id`. Read a row in **one** function `_seen(row)`, and the table in one function `_table(emu)`, so that main can rename or go through the request layer in one place.
2. `stems(emu, folder, frames=600, *, inputs=(), voices=None)` → `Stems(folder, rate, frames, mix, files, rest, clipped)`. Checks first, in the order of the plan's error list; nothing is written before all pass. What is attached: look through `emu._cutters`; only a `_freeze.Freezer` may stay.
3. Order: keep `muted` and `emu._held` → `save_raw_state()` → **each pass**: `load_raw_state`, then the held input again, then `run(frames, inputs=inputs, audio=True)`. The first pass is the mix, with the caller's own mask lifted (`unmute()`), and a `Cutter` with `next_cut(frame) = frame + 1` that calls `_table` in `at_cut`; later passes use `solo(id)` and no cutter. `voices=` limits the stems, not the mix.
   Setting the input again: `emu._client.request("set_input", (held.as_record(RECORD_FRAME_IGNORED),), Wait(total=emu.timeout))`, then `emu._held = held`, as `Emulator.set_input` does. The public method cannot, because `None` there means "keep".
4. A voice sounds when `enabled`, or when `sync_count`, `buffer_id` or `last_buffer_id` differs from the row before; the first comparison is with the table read right after the first load.
5. `finally`: mask back (`unmute()`, then `mute(*ids)`), state loaded, held input set. If that itself fails while another error is on its way, the first error wins.
6. `rest` and `clipped` as in the plan, with `array('h')`; a numpy array from `run` is taken by `.tobytes()`. Different lengths between passes: compare the shorter, and say so in the docstring.
7. **Test U4** with a fake `Emulator` in the test file: sound = sum of known voices minus the muted ones; each `run` notes the held input at its start and leaves the last of `inputs` held. The one-frame voice shows as the real row does: `enabled` 0, `buffer_id` 0, `last_buffer_id` set, sync count unchanged.

**Faults:** no unmute after an error; the one-frame voice missed (leave out `last_buffer_id`); the held input not set again. All three → U4.
**Do not touch:** `emulator.py`, `fakeemu.py`, `_split.py`, `__init__.py`.

## T: test app (about 50 calls)
**Waits for:** nothing. **Files:** `testapp/` only: `source/textures.c`, `source/textures.h` (new), `source/control.c/.h`, `source/scene3d.c/.h`, `source/main.c`, `tests/host_test.c`, `README.md`. **Read:** plan section 4 and row V1; `source/cube.c` (the model for all of it), `source/scene3d.c:81` and `scene3d_draw`, `source/draw2d.h`.
1. **Key `view=1`** like `cube` in `control.c`: field in `laz_control` with its comment, one `key_is` line, last in the table of `control_hooks`, the comment above it in `control.h`. The list of all hooks is then 83 characters: `LAZ_HOOKS_MAX` (`main.c:29`, 96) holds it. The default log line must not change.
2. `scene3d_init(int stereo, int cube, int view)`; only `main.c:359` calls it. `textures_init()` after `cube_init`, `textures_exit()` in `scene3d_exit`.
3. **14 textures** of 32x16 with `C3D_TexInit`, one per format 0 to 13 in id order, `GPU_NEAREST`, clamped to the edge. Bytes: a xorshift32 with a fixed seed that is started **once** and runs on across all 14. For ETC1 and ETC1A4 each colour word with the differential bit (33) set is checked: if base plus signed delta leaves 0..31 in any channel, clear bit 33. `GSPGPU_FlushDataCache` after filling. The generator and the ETC1 check are pure C in `textures.c` behind no libctru type, or in a small header, so that the host test can compile them.
4. **Quads** through the shader of `cube.c` (`vshader_cube`; its input is position and three texture coordinates, the third is unused here). Coordinates as in `cube.c`, y from the screen's bottom. A grid of 36 x 20 with quads of 32 x 16: x = 280, 316, 352; y = 40, 60, 80, 100, 120; format n at column `n % 3`, row `n / 3`. Each texel covers one pixel. No depth test for these: `C3D_DepthTest(false, GPU_ALWAYS, GPU_WRITE_COLOR)`.
5. **Two depth quads**, 32x32, plain colour, x = 280 and 316, y = 150, z = 0.25 and 0.75 (the triangle uses 0.5; near and far of the projection are 0 and 1), `C3D_DepthTest(true, GPU_GEQUAL, GPU_WRITE_ALL)`. Say in the README which one is meant to be nearer; row V1 checks it.
6. Draw all 16 in `scene3d_draw` right after `cube_draw`, **before** `C2D_Prepare()`, which sets citro2d's own state again. End with `C3D_TexBind(0, NULL)`. Check on paper that nothing overlaps the triangle (centre 200,120, radius 70), the cube quad (x 40 to 104, y 88 to 152), the counter and the markers.
7. README: the key, a table of the 16 places in **screen** coordinates (y from the top: `240 - y - height`), the generator and its seed.

**Check:** the app's host tests with the new key, the hook list, and one check that the 14 fillings differ and no ETC1 word breaks the rule; `make testapp` with devkitARM's PATH from `docs/map/runners.md:8-12`. **Fault:** key ignored → host test red.
**Stays unproven until V:** everything on the screen. Say so.

## C1: `set` values, `run` flags, start flags (about 100 calls)
**Waits for:** phases 20 to 23 joined. **Files:** `python/libazahar/_settings.py` (new), `_cli.py`, `live.py`, `_live_holder.py`, `_live_proto.py`, `tests/python/test_p26_settings.py`, `tests/python/test_p26_live_verbs.py` (new); in `test_p16_live.py` only the number in `test_protocol_is_eight` and its name. **Read:** plan section 2 "Keys of `set`", "Protocol 9", "Help texts"; steps 5 and 6; rows U5, U7, U8; `_split.py` `Cutter`, `changed`, `_Loop.step`; `_freeze.py`; `_live_proto.py:1-40`; `live.py` `start`, `need_protocol`, `_need_flag_protocol`; `_cli.py` `split_at`, `_run_once`, `build_parser`; `_live_holder.py` `_boot`.
1. **`_settings.py`**: `parse(pair)` → `Setting(key, name, value)`; `check(settings, emu_or_none)`; `apply(emu, setting)`; `text(setting)` (gives the same pair back). Cut a pair at its **last** `=`; `cheat:#N` = index; freeze HEX = 1 to 64 bytes in memory order; a line break is refused. Every error names the pair.
2. One table `CALLS` maps each key to its call. The calls go through the request functions of phase 25's `_controls.py`, not through the public setters, which are refused in a callback. If lane G is not merged yet, write the table against the names in `docs/plans/phase-25.md` section 1, test with the fake, and list in the report what C2 must check. After a call: `_split.changed(emu, kind, args)` as phase 25's P2 does. `freeze` uses `_freeze.freeze` / `unfreeze` with `bytes`; they are not refused.
3. **The cutter** for `--set FRAME:KEY=VALUE`: `order = 25`; `before_part(frame, is_open)`: nothing while a frame is open, else apply all values due at `frame + 1`, in the order given; `next_cut(frame)` = `max(frame + 1, D - 1)` for the next due frame D, `NEVER` when none is left. After it applied a freeze, `next_cut` gives `frame + 1` once: a newly attached `Freezer` takes part only from the next part on. FRAME counts from 1, at most the run's frames.
4. **`run` flags:** `--set` (repeatable), `--record FILE`, `--username`, `--birthday MM-DD`, `--patch FILE`, `--mods DIR`; `save_dir` in `--json`. Copy the wording of the plan's help texts. `--record` starts before the run and stops after it, also after an error.
5. **Protocol:** `LIVE_PROTOCOL = 9` and its line in the list of `_live_proto.py`. Start flags `--username`, `--birthday`, `--patch`, `--mods` in `live.py` `start` and `_boot`; the patch file is copied into the session as the microphone file is, the folder goes in with a digest over its file names, sizes and contents. `_need_flag_protocol` for each. (`--rewind` is C2's.)
6. **Tests:** U5 (one good pair per key at frame 5, one of them also at frame 1, the cheat `a=b: c`, one bad value per kind, a bad second pair applies nothing), U7 for the start flags, U8.

**Faults:** applied one frame late → U5; pairs checked one by one → U5; protocol left at 8 → U8.
**Do not touch:** `_live_recipe.py` (C2).

## C2: verbs, recipe, rewind (two agents, about 90 calls each)
**Waits for:** C1, and phase 25's lane G, P2 and **P3**. **Files:** C1's files, `python/libazahar/_live_recipe.py`, `tests/python/test_live_recipe.py`; `fakeemu.py` for the calls a verb needs. **Read:** plan section 2 "Keys of `set`", "Recipe", "`back` to frame F"; steps 7a, 7b; rows U6, U7; `_live_holder.py` `Recipe`, `_new_segment`, `_dispatch`, `_run_steps`, `_after_run`, `_flush_pending`, `_refuse_while_stopped`, `_note_change`, `_camera` (the model of a control), `_load_state`, `_reset`, `_status`; all of `_live_recipe.py`.

**Part 1 (step 7a)**
1. Verb `set`: parse and check all pairs, `_refuse_while_stopped`, `_flush_pending`, apply one by one, each followed by `_note_change("set-at", text)`; `textures` writes no line. A refusal in the middle: the reply names the pair and lists those applied. `session.set({...})` in `live.py`.
2. Verbs `record` (start, `--stop`; the session's end stops it) and `backtrace` (allowed while stopped; model `_threads`). `status` gets the values of now, `cycles`, `save_dir`; a field the core cannot give is `null`, as the tag's is.
3. `_live_recipe.py`: `set-at` in `_AT`; header lines `username`, `birthday`, `patch`, `mods` (the last two with `sha256=`), written in `_new_segment` beside `mic`; their flags and `--set` in `_argv`; caveats after the model of `_hash_caveat` and `_file_caveat`.
4. **One pure function** `kept_values(lines, frame)` in `_live_recipe.py`: header lines plus `set-at` lines up to `frame` → the settings in force (`power` never, `lid` only when asked, `freeze ...=off` and `cheat` resolved). `_new_segment` calls it on the segment that ends and writes the result as `set-at: 1` lines, without the lid after a load.
5. Tests U6 (a), (b) and U7 for these verbs. **Fault:** `_new_segment` forgets the kept values → U6 (a).

**Part 2 (step 7b)**. Read also `_rewind.py` `Rewind`, `back`, `_save`, `_replay_to`.
1. `start --rewind[=EVERY,KEEP,MB]` → `rewind=Rewind(...)`; protocol 9 flag.
2. **Drained frames.** With `--rewind` the holder attaches a cutter that notes `part.first` and `part.frames` in `part_done`. After the run: every frame number between or before the parts that no part has was drained. `_after_run` then writes one drain line per gap and moves the records and the `do` comment's last frame behind it by the gap's length. Give the line a form that `_DRAIN` matches, or widen `_DRAIN` and `_DRAIN_NOTE` so that both say "a save-state or a rewind point". Use `result.frames`, not the frames asked for: an `until` ends early.
3. **Verb `back`**, the five points of the plan, in this order: check (recording on? below the segment's first frame `recipe.base + 1`?) → `emu.back(frames)` → recipe → holder → freezes. If `emu.back` raises, change nothing and answer with its text. If it raises after a load ("ended early"), the guest stands somewhere else: open a new segment as `_load_state` does and say so.
   - Recipe: a function in `_live_recipe.py` that takes lines, base and F and gives the cut lines. Not `_trim`: that one keeps every `do` and drain line. Write the file whole (temporary file, then replace), and set `Recipe.last` from the last record left.
   - Holder: as `_load_state`: `stopped = None`, `have_frame = True`, `stale = True`, `host_off`, `sd_off`; `pictures` from the `camera` header and `camera-at` lines up to F (the rewinder shows them again by itself); the tag is read live. `held` = the last record up to F. Per `do` keep its last frame and its trailing items: when F is that frame, they go into `pending` again.
   - Freezes: `kept_values` at F against those attached now: remove and add the difference. Lid, battery, slider, steps, mute and cheats: nothing to do, P3 did it.
4. Tests U6 (c), (d), (e) and U7 for `back` and `--rewind`. In (c) check `self.held` against what the fake's guest holds. **Faults:** `back` leaves later lines → (c); `back` leaves the freeze → (c).

If a part passes 100 calls, commit what is green, stop and report.

## C3: viewer verbs (about 60 calls)
**Waits for:** C2, main's step 9, D and S merged, phase 25's G and P3. **Files:** C2's files. **Read:** plan section 1 (table and the lines on empty lists), section 2 table rows "textures ..." and "Protocol 9"; step 8; `_live_holder.py` `_shot` (where files go).
1. `textures NAME [FILE]`, `depth NAME [FILE]`, `stems NAME DIR [--frames N]`; methods `session.textures()`, `.depth()`, `.stems()`. Replies: path, `drawn` (number, size, format, address, uses, box), `skipped` with reasons, `dropped`; for depth size, bits, smallest and largest value; for stems files, `rest`, `clipped`, rate.
2. All three: `_refuse_while_stopped`. `textures` while the watch is off: exit 2, "switch it on first: live set NAME textures=on, then run a frame". `textures` right after a load: the plan's text.
3. `stems` in a session: `_flush_pending` first; it drains frames as `save-state` does, so write the same drain line and refresh the marks as `_save_state` does. With `--rewind` on it is refused, with the reason.
4. Help: "save the frame's textures"; no verb or flag promises all textures of an app.
   Notes from C2 (`docs/reviews/p26-c2b-report.md`): with `--rewind` the emulator holds two cutters (`_Parts` in `_live_holder.py` and the Rewinder), which is why `stems` is refused there; without it, only a freeze may stay attached. The drain line of `stems` needs its words in `_DRAIN` and `_SPAN` of `_live_recipe.py`, or `live recipe` and `back` read past it. `textures`, `depth` and `stems` on an older session exit 2 with the restart text: add their three rows to `test_u8_a_new_verb_on_an_older_session`. Add `textures`, `depth`, `stems` to the protocol 9 text of `_live_proto.py`. Also add the missing command line `live status NAME` if `live list` cannot show the values of now; if it can, say so in the report and add nothing.
5. Tests U7, one case per verb. **Fault:** `textures` answers while not watched → U7.

## V: live rows (about 90 calls)
**Waits for:** C3, T, phase 25's P3, the lazpy.6 dev core by `LAZ_CORE`. **Files:** `tests/python/test_p26_live.py`; small fixes in `_textures.py`, `_sheet.py`, `_stems.py`, `_settings.py`. A fault in any other file is reported, not fixed. **Read:** plan section 1 "Azahar's own texture options", section 5 "Live"; `docs/map/rules.md` rule 5; `tests/python/test_audio_live.py` (tone analysis).
1. All runs under `sh tools/maclock.sh wait p26-v`, one emulator at a time, `MAIN/runs/p26/v/`. One module fixture per row boots once and does the whole input; then one small function per part, which only reads: `test_v1_formats`, `_sheet`, `_depth`, `_target`; `test_v2_replaced`; `test_v3_files`, `_film`, `_log`; `test_v4_replay`; `test_v5_stems`, `_after`.
2. **V1:** `control.txt` with `draw=3d`, `view=1`; `options={"citra_dump_textures": "enabled"}`; `emu.gpu.watch()`. Run 10 frames at a time until 14 files lie in the dump folder, at most 120 frames. Match a file to a row by size and by the format number in its name. The PNG reader of the plan (types 0, 2, 3, 4, 6; 1 to 8 bits; `PLTE`, `tRNS`; five filters) is one function in this file: test it by the 14 files, no typed test of its own. Azahar's files have the first row of memory on top, as `picture()` does. The depth target: the one whose longer side is 400.
3. **V2:** a new working folder. Before the boot write `sys/Azahar/load/textures/<title id>/pack.json` with the three keys and one PNG named like V1's RGB565 file, 32x16, one opaque colour. V2 takes the name from V1's fixture. Run until the quad changes, at most 120 frames.
4. **V3, V4:** exactly the plan's frame counts: `do` 60, 30, 30, 20, `back 30`, `do` 40. The lid is closed at frame 121 and `back` lands on 110. The log is written every frame (`sys=1`): battery and slider must show from the first frame after their `set`, so a line one frame late is red. V4 runs the printed command as it is, in a new folder. A `drain` line in V3's recipe: plan risk 5.
5. **V5:** save the state at app frame 90; `stems` over 75 frames. `_after`: ten frames with sound after the stems equal ten frames after a plain load of the state.
6. Boots: 5. No other boot, no screenshot kept, no limit raised to make a row pass.

**Faults,** one run of the row each: target turned the other way → `test_v1_target`; `set-at` one frame late → `test_v3_log` or `test_v4_replay`; `back` leaves the lid's line → `test_v4_replay`; the mix pass without the load → `test_v5_stems`.

### V, added 2026-12-24 after C3 (this wins where it differs)
**Start:** worktree `.claude/worktrees/p26-v`, branch `p26-v`, from `p26` efe85f26. Main's folder is `MAIN` = the repo's main checkout; write nothing there except under `MAIN/runs/p26/v/`.
Build once in the worktree: `make` (host ABI 12) and the two test apps `testapp` and `testapp-tone` (`docs/map/runners.md`); do not use older builds of them. Every live run sets
`LAZ_CORE=MAIN/runs/p25/devcore-mac/build-core/azahar_lazpy_libretro.dylib` (lazpy.6; check once that its sha256 starts with ca228622d8e6). Never touch that file. Copy the shape of `MAIN/runs/p25/i/live.sh` for the lock and the log.
**From C3's report** (`docs/reviews/p26-c3-report.md`, "Notes for lane V"): after `set NAME textures=on` one frame must run before `textures` or `depth`.
**Three things the fake emulator could not show.** Check them inside the five boots, with no new boot:
1. V3: `live textures` before the watch is on gives exit 2 with the "switch it on first" text (the real core's own words must match what the holder looks for).
2. V3: cheats and the four start flags are not needed. `status` after `back` shows battery and slider as set, and the lid open.
3. V3: real rewind points drain frames. If the recipe has `drain` lines, V4 may differ from there on: report the exact frames and what differs. Do not loosen the row.
**If `back` stays red after one fix round,** stop and report; plan risk 4 names the other way, and main decides.
**No emulator needed, one small test each** in `tests/python/test_p26_live.py` or the file that fits: `run --record` writes the film, and `run --json` names `save_dir`. If a test for one exists already, skip it and say so.
**A missing input** is reported as in `tests/python/test_p25_live.py`, but with the fixture name `source_app` and the reason
`the source-built test app: run make testapp testapp-tone (needs devkitARM)`: GitHub's runners allow that skip and fail on another name.
**Run on failure only once more.** A row that fails twice the same way is a finding with its log path, not a reason for a third try.
Do not push, do not commit outside branch `p26-v`, do not start agents. Report: `/tmp/libazahar-py-p26-v-report.md`.

## G: guide texts of phase 26 (about 50 calls, sonnet, words only)
**Start:** worktree `.claude/worktrees/p26-g`, branch `p26-g`, from `p26` efe85f26. The main checkout is read-only for you. No emulator, no build: lane V runs the core at the same time.
**Files, and no others:** `docs/USING.md`, `STATUS.md`, `README.md` (one line), `testapp/README*` only where a control of this phase is missing. Never `docs/map/`, `docs/status/`, `docs/progress.html`, `docs/storage/`: main writes those.
**Sources, in this order:** the code on your branch (it wins), then "Text for the docs" / "Text for the user guide" in `docs/reviews/p26-c1-report.md`, `p26-c2-report.md`, `p26-c2b-report.md`, `p26-c3-report.md`, then `docs/plans/phase-26.md` sections 1, 2 and 6. Read `docs/map/rules.md` first. The later sections 12n to 12p of USING show the tone and the length wanted.
1. **New sections** after 12p, numbered on from it: "Texture viewer", "Depth image", "Voices and stems", "Azahar's texture dump and custom textures". Each: what it is for in one sentence, one short Python example, the matching live command, what it refuses and with which error, its limits (texel budget, reasons in `skipped`, what the numbers in the labels mean). 12p already covers the raw calls: point to it, do not repeat it.
   - The first of them carries this line word for word: "The pictures belong to the app's author. Save them from your own app."
   - Custom textures: name the option, the folder and the three keys of `pack.json`. No packs, no links to any.
   - `stems` refuses: a session or emulator with rewind on, a running recording, armed breakpoints or watchpoints (added after C3's report), and what else `_stems.py` `_check` lists. It drains a few frames, as a file state does.
2. **2a:** `run --set` with its keys, the start flags, `--record`, `save_dir` in `--json`. **2b:** `set` and its keys, `record`, `backtrace`, `back` with `start --rewind[=EVERY,KEEP,MB]`, `textures`, `depth`, `stems`, `status`; protocol 9; an older session refuses each new command and flag with exit 2 and the restart text. **10a:** `set-at` and drain lines, what a load and a reset keep (the lid differs). **20:** every new public name, checked against `python/libazahar/__init__.py`.
3. **Truth:** `STATUS.md` says what is proven today: Mac, fake emulator for the live commands; nothing of this phase on a real core yet, Windows and Linux not run. Mark these lines so that main finds them again when lane V's result is in: end each with `(p26: core run pending)`. Claim nothing more in USING.
4. Check every command and signature you write against `--help` or the code, not against a report. A report that contradicts the code is a finding.
**Gate:** `python3 -I tools/docs_check.py` exit 0; `python3 -m pytest -q -p no:cacheprovider tests/python/test_api.py` green. No other test.
**Report:** `/tmp/libazahar-py-p26-g-report.md`: commit, gate lines, sections written, each place where a report and the code differ, claims with no committed test. Commit on `p26-g` only; no push, no agents. Reply in about 15 lines.
