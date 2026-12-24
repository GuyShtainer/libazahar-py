# Phase 25 lane C: patch 0029, voice table and mute. Verdict: DONE (compile and patch checks only; nothing run)

## Commits (branch p25-c, worktree .claude/worktrees/p25-c, tree clean, not pushed)
- 5ff19af8 core patch 0029: voice mute and voice table (phase 25, lane C)
- d87ecdf7 core patch 0029: a load makes the DSP anew, so words 32 and 33 read 0 after it
Only file: core/patches/0029-lazpy-voices.patch.

## Exports to add to core/EXPORTS (part name for the join: voice)
- lazpy_voice_mask      int (uint32_t muted)
- lazpy_voice_table     int (uint32_t *out, uint32_t row_words, uint32_t rows)

## What the patch touches
- audio_core/hle/hle.cpp: muted voice mixed into a once-per-frame scratch QuadFrame32; Impl::LazpyVoiceRows;
  DspHle::LazpyVoiceRows; fault `mix` (a muted voice skips MixInto). Tick and the final mix unchanged.
- audio_core/hle/hle.h: public const DspHle::LazpyVoiceRows.
- audio_core/hle/source.h, source.cpp: const Source::LazpyRow.
- new citra_libretro/lazpy/voices.h (row struct with static_asserts, LazPy::voice_muted), voices.cpp (2 exports).
No serialize function changed, no CoreTiming event, no "Modified by" line added to Azahar files (0026 has them).

## Check lines, word for word
-fsyntax-only with the build's flags, on the edited tree:
    ok faults=0 audio_core/hle/hle.cpp
    ok faults=1 audio_core/hle/hle.cpp
    ok faults=0 audio_core/hle/source.cpp
    ok faults=1 audio_core/hle/source.cpp
    ok faults=0 citra_libretro/lazpy/voices.cpp
    ok faults=1 citra_libretro/lazpy/voices.cpp
    ok faults=0 core/core.cpp
    ok faults=1 core/core.cpp
(core.cpp includes hle.h, so it was compiled too.) With -w removed and -Wextra added, on hle.cpp, source.cpp and
voices.cpp: the only warning in the lazpy/hle/source files is an old one (unused `semaphore_value`, hle.cpp).
Patch alone, `patch -p1 --forward --batch --fuzz 0` on a fresh copy of A's source: 6 files patched, `rc=0`, result
equal to the edited tree (after the comment fix in the second commit: applied again, `rc=0`).
docs_check: all PASS, rc=0. status_check: `status_check: OK: 148 status files, 742 ledger rows each claimed once,
entry file and page current`, rc=0.

## Choices the brief did not settle (check these)
1. Words 2 (format) and 3 (mono/stereo) are the CURRENT buffer's (current_buffer_format, _mono_or_stereo), like
   looping, address and length, not Source::state.format (the setting for buffers still to be queued). Phase 26
   needs the format of the samples at word 20. Said in voices.h.
2. lazpy_voice_mask also returns -1 when the sound is not HLE (the brief says so only for the table): otherwise a
   mute would silently do nothing, and the plan lists "not the HLE sound" as the whole part's error.
3. A bad argument (-3) is answered before "not running" (-1).

## Unproven
- No core build, so no link: hle.cpp (audio_core) uses LazPy::voice_muted, defined in voices.cpp
  (citra_libretro_common, an OBJECT library), the same pattern as 0026's hooks. Only the libretro core is built.
- No run: the muting, the table's values and the ramp are for L4 (lane I).
- Fault `mix` not seen red (lane I, test_l4_ramp).

## Text for the docs / for others
- Words 32 (ADPCM yn1/yn2) and 33 (last buffer id) are not saved in a state (upstream's serialize lacks them), and
  a load destroys and recreates the DSP, so they read 0 after a load until the voice decodes or finishes a buffer.
  From reading core.cpp System::serialize and Shutdown, not run.
- The mute mask is a core global: a load or reset leaves it; the host re-sends it anyway.
- A muted voice is also left out of the aux sends, so what the app reads back from the intermediate mixes changes
  while a voice is muted.

## Scratch
runs/p25/c is empty (both source copies deleted). This report has no storage-map row: main session.
