# laz-2600 lane S (stems): report

## Commit (branch p26-s, not pushed)
be196eda feat: stems, one sound file per voice, from one in-memory state (laz-2600)
Files: python/libazahar/_stems.py, tests/python/test_p26_stems.py. No other tracked file touched.

## Test lines, word for word
`python3 -B -m pytest -q -p no:cacheprovider --durations=3 tests/python/test_p26_stems.py`
    .                                                                        [100%]
    1 passed in 0.15s
(first run of the same test under load: "1 passed in 18.02s")
docs_check: PASS numbers, forbidden, gated, quickstart, steps, links, first-paragraph, images (exit 0)
status_check: OK: 147 status files, 712 ledger rows each claimed once, entry file and page current

## Planted faults (runs/p26/s/faults.py, faults.log)
- no unmute after an error: RED
    >       check_back(emu, 0)
    E       assert 16777183 == 0
    1 failed in 1.07s
- one-frame voice missed (last_buffer_id left out): RED
    E         Right contains 1 more item:
    E         {5: PosixPath('.../good/voice-05.wav')}
    1 failed in 0.47s
- held input not set again: RED
    >       assert emu.held_at_start == [(held, held)] * 4
    E         At index 1 diff: (Held(buttons=2, ...), Held(buttons=2, ...)) != (Held(buttons=1024, ...), ...)
    1 failed in 0.25s
Undone after each; green again (the "1 passed in 0.15s" above).

## For main
- Signature: `stems(emu, folder, frames=600, *, inputs=(), voices=None) -> Stems`. `Stems` is a frozen dataclass in
  _stems.py; `files` is a dict {voice id: Path} (the plan gives no type); `mix`, `folder` are Paths.
- Calls used on phase 25: `emu.voices.table()` (only in `_table`, also from a cutter's at_cut), row fields only in `_seen`,
  `emu.voices.muted`, `.unmute()`, `.mute(*ids)` (not called with an empty list), `.solo(id)`. "Not the HLE sound" is
  whatever `table()` raises.
- Contradiction with the plan: U4 says "mask, state and input back" after a guest exit in a pass. A real
  `stopped_by == "guest_exited"` closes the Emulator, so nothing can be put back. The test therefore has three runs:
  success; third pass raising GuestError with the emulator open (all three come back); third pass exiting (GuestError is
  what is raised, not the restore's HostError). USING should say "after an exit the emulator is closed".
- Not in the plan's list: a set breakpoint or watchpoint is not a cutter, so it is not refused; it would end a pass early
  and the files are then compared over the shorter length.
- "Attached" is seen through `emu._cutters` as the brief says. Phase 22's GdbServer attaches its cutter only while
  serving, so an open server that is not serving is not seen.
- storage: rows for runs/p26/s/ and this report file are not added by me (docs/storage is not in my files).

## Unproven
- Everything on a real core: the table read after each frame, solo/mute on phase 25's real calls, `rest` on real sound,
  the state-load artefacts. Lane V (V5).
- No row covers: the refusals (frame open, callback, group, mic, attached, frames, voice id, mix.wav present); a
  freeze staying attached; numpy audio; passes of different lengths; an unwritable folder. The refusals except group and
  HLE were run once by a throwaway script (runs/p26/s/refusals.py): each raised its error, no pass ran, no folder
  made. No planted fault covers them.

## Text for the docs (USING "Voices and stems")
`emu.voices.stems(folder, frames=600, inputs=..., voices=...)` writes mix.wav and one voice-NN.wav per voice that
sounded. Every pass starts from the same in-memory state and held input. `rest` is the largest difference between the
mix and the sum of the stems (samples at the 16-bit limit left out, counted in `clipped`); with `voices=` leaving out a
voice that sounded, `rest` includes it. At the end your mute mask, state and held input return; the emulator stands at
the start frame plus the frames the state save drains. If the app exits in a pass, GuestError is raised, finished files
stay and the emulator is closed. Files the app writes on the SD card stay. A state holds no voice filter, interpolation
history or ADPCM decoder, so a voice can click at the start and mix.wav can differ from a recording of the same frames.
