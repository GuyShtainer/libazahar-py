# Phase 26 as-built review (branch p26, `git diff p25...p26` without the core patches)

**Verdict: ship with changes.** B1 first; S1 to S4 are small fixes in the same files. The formats, the stems restore,
the settings and the protocol refusals hold up.

"Reproduced" means with a short snippet against the worktree and the fake emulator, or with a made-up memory. Nothing
was run on a real core, no build, not the test suite. Paths are under `python/libazahar/`.

## BLOCKER

### B1. `live set freeze:` on an unmapped address ends the session
- Where: `_live_holder.py:1188` (`_set`), raised by `_freeze.py:87-94`, turned into the end by `_live_holder.py:633-636`.
- Input: `live set a battery=1 freeze:0x00000000=00`
- Result (reproduced): exit 13, `GuestMemoryError`, end reason `crashed`; the next `status` or `do` is exit 14. The
  emulator is alive. `battery=1` was already applied.
- Why it matters: one mistyped address, or a pointer that is not mapped yet, costs the whole session and its place in
  the game. `peek` on the same address answers exit 2 and the session lives (`:879`). USING does not mention it.
- Smallest fix: catch `GuestMemoryError` in `_set` as `_peek` does (exit 2, session lives). Better: also read the range
  in `_settings.check`, so that nothing is applied first, as USING 2b promises ("all pairs are checked before the first
  is applied").

## SHOULD

### S1. A freeze kept over a `reset` or `load-state` can make the printed replay fail
- Where: `_settings.py:247-253` (`SetCutter.before_part`) against `_freeze.py:33-42` (`Freezer.before_part`).
- Input: `set a freeze:0x10000000=01`, `reset a`, `do`, `recipe a`. The command has `--set 1:freeze:0x10000000=01` and no
  caveat (reproduced end to end).
- In the session the Freezer skips an unmapped word and tries again before the next frame. In the replay the pair is
  applied through `freeze()`, which raises `GuestMemoryError` (reproduced with a memory that is mapped from frame 2 on).
- Not shown: that a real app's page is unmapped at frame 1 after a reset. It is likely for heap addresses.
- Smallest fix: for a pair carried to frame 1, register the word without the first write and let the Freezer retry. Or
  print a caveat.

### S2. A film that fails during a `do` ends the session
- Where: `_live_holder.py:771-787` (`_run_steps`) catches only `GuestError` and `HostTimeout`; the recorder raises
  `HostError` out of `emu.run` (`_record.py:431`).
- Input: `record a f.mp4`, then ffmpeg dies or the disk fills in the next `do`.
- Result (reproduced by making the run raise the recorder's own `HostError`, not with a real full disk): exit 13, end
  reason `crashed`, next call 14. USING 2b says "a film that cannot be written is exit 13 and the session lives".
- The frames that ran before the error are missing from the recipe too (only the two caught classes count them).
- Smallest fix: when a film is on and `not emu.closed`, count the frames that ran, drop the film, answer 13, go on.

### S3. `stems` with no drained frames leaves no trace in the recipe
- Where: `_live_holder.py:1300-1306`: the comment is written only for `drained > 0`.
- Input: `do`, `stems a DIR`, `do`, `recipe a` with a drain of 0 frames. The recipe names no `stems` and has no caveat for
  it (reproduced).
- But the passes ran the app, and what they wrote to the SD card stays. An app that reads its card or appends to a log can
  differ from the replay, and nothing says so.
- Smallest fix: always write one comment, and a caveat such as "stems ran here: what its passes wrote to the SD card stays".

### S4. A full disk leaves a cut-off file that looks finished
- Where: `_wav.py:51-55` (`write_wav`) and `images.py:124-132` (`_write_png_rows`): both write in place.
- Input: a file size limit of 4096 bytes. `mix.wav` and `t.png` stay behind with 4096 bytes each (both reproduced).
- The next `stems` into that folder is refused because it holds a `mix.wav`. A `textures`/`depth` onto an existing PNG
  loses the old picture. USING 12s says "the files already finished stay", which reads as if the others do not.
- Smallest fix: write to a temporary name in the same folder and `os.replace`, or unlink on `OSError`.

## NIT

- N1. `_live_recipe.py:162-163`: a value that starts with `-` (`--username=-Ash`, `--keyboard-text=-x`) is printed as two
  words, and the printed command exits 2, "expected one argument" (reproduced). Print `--username=VALUE`.
- N2. `live.py:373` and `_live_recipe.py:267`: only `\n` and `\r` are refused in a name, but the recipe is read with
  `splitlines()`. A name with U+2028, U+0085 or `\x0b` gives `live recipe` exit 13, `ValueError: invalid literal for
  int()` (reproduced). Read with `split("\n")`.
- N3. `_live_holder.py:627-629`: a guest error inside a stems pass ends the session with 11 (reproduced with a patched
  fake), although `_stems` has put the state back. USING 2b speaks only of refusals. One sentence there is enough.
- N4. `_settings.py:153-156`: `mute` is an unmute and then a mute, two requests. A failure between them leaves all voices
  on (read, not run).
- N5. `live.py`, `LiveSession.set({"mute": (0, 3)})`: the tuple becomes the text `(0, 3)` and is refused (read, not run).
  Join tuples with commas, or say in USING that `mute` takes text.

## Tests (question 7)

Missing, one short fake-emulator row each, and each would have failed today:
- `live set freeze:` on an unmapped address: exit 2, session alive (B1).
- a freeze carried over a reset, replayed on a memory that maps later (S1). `test_u6a_*` carries battery and lid only.
- the recorder's `HostError` in a `do`: exit 13, session alive, frames counted (S2).
- `stems` with a drain of 0. `test_u7_stems` sets `LAZ_FAKE_DRAIN=2`, which hides S3.

Could pass with the feature broken:
- `test_p26_live.py:316` `test_v3_film` asks only for `pictures >= 1`. Compare with the frames run.
- `test_p26_live.py:185` `test_v1_sheet` checks addresses and a size above 0, not pixels. Acceptable, because the format
  rows compare every texel; the sheet's own row order is then proven only by the unit tests.

Could go: the U8 rows (`test_p26_live_verbs.py:53` and `:183`, 4 flags and 7 verbs) all reach one check, `need_protocol`.
One flag and one verb prove the path; the others only prove that each name is wired. Cheap, so this is a choice.

## Checked and found right

- Recipe: `set` at frame F and `back` to F agree; the release of a `do` that ends exactly at F waits again; `back` does not
  cross a segment; a `back` that ends early starts a segment that says it cannot be replayed; kept battery and the lid
  follow USING; the `--mods` and `--patch` digests are compared.
- Session: a bad PNG path for `textures`/`depth` is exit 2 and the session lives (reproduced); a stems folder that cannot
  be made is exit 13 and lives (read); `stop` and the session's end finish a running film first and report a failure.
- Old and new: a new verb or flag on an older session, and an older client on a new session, give exit 2 and the restart
  text of USING 2b.
- An older core: `run --set` and `live set` name the pairs already applied, as USING 2a says.
- Textures: sizes, mips and formats out of range end in `ArgumentError` and the sheet skips them; the texel budget bounds
  memory; reads past mapped memory are errors, not made-up pixels.
- Stems: state, voice mask and input are put back, also after an error, and the first error is the one raised; every
  refusal comes before the first file.
- Texts: the key table, defaults (backtrace 64, rewind 600/20/1024, stems 600, limit 256, budget 4,194,304), exit codes
  and error texts of 2a, 2b, 10a, 12q to 12t match the code, except for S2 to S4 and N3. `--help` of the new verbs and
  flags matches too. `STATUS.md` and `README.md` were read only for their phase 26 lines: no wrong claim found.

Not checked: the test app's texture scene (C sources), the legal conditions line by line, anything on a real core.
