# Phase 12: host wave (right eye, microphone; HOME parked)

Status: rev 1, written after the opus plan review (`/tmp/libazahar-py-phase-12-review.md`: APPROVE WITH CHANGES,
1 blocker, 10 majors, 15 minors, every fix taken as written; one optional part not taken, see the table). Per the
one-loop rule, rev 1 is the green light. Item: laz-1200 (`hours: phase-12`). Steps: laz-1113, laz-1114 (in
`docs/status/lazpy/4-not-started/`). laz-1108 is parked to phase 13 by desk check (D2).

## Rev 1 changes

| Finding | What changed | Where |
|---|---|---|
| B1 touch is broken in the core under side-by-side | touch refused under stereo at every factor; the input.c touch work dropped from L1; S2 point 5 is now a confirmation run; touch is out of the factor rule; core fix filed for phase 13 | D3, S2, L1, 11 |
| M1 render_3d refusal was a deny-list | allow-list: absent/`off` or `side-by-side-full`, anything else `AZH_E_ARG`; RED `anaglyph` accepted | D3, L1 |
| M2 factor 1 breaks the raw API | one mode only, factor 2; not exact means 1113 parks | D1, D3, S2, 10 |
| M3 the 3d scene drew no right eye | L0 adds a `GFX_TOP, GFX_RIGHT` target in the 3d scene | L0, S2 |
| M4 wrong libctru mic calls | exact calls written in L0 | L0 |
| M5 the wall-time pacing RED could not turn red | pacing REDs are pure unit tests; pacing stated dormant until phase 13 | D4, L2 |
| M6 load-skipped leak gates | deterministic mic-bytes leak test, never load-gated; skipped tests listed by name; `set_mic` RSS loop on the PC | D4, 6, L2, D2b, exit 3 |
| M7 skipping on a missing row hides regressions | `hooks=` in the start line; skip only on its absence; a failure under `LAZ_REQUIRE_EMULATOR=1` | L0, D1 |
| M8 L0 will shift the golden's `s=` | L0 re-records the golden with the phase 11 host, and only `s=` may differ | L0, exit 4 |
| M9 D2 ran tests not yet merged | D2 is host-level only; new D2b after wave 3 | 6, 8 |
| M10 S1 was decided by the code | 1108 parked now; S1, L5 and the `home` hook dropped; HOME filed as a real phase 13 core step | D2, 11 |
| m1 stale anchors | corrected and re-read (section 13) | everywhere |
| m2 ownership gaps | `api.c`, `test_main.c/h`, `HOST-API.md`, `results.py`, test-app `record.c/h`, `control.h` named | 4, D5 |
| m3 L0 used a script S2 writes later | L0 writes `tests/stereo_check.py` | L0 |
| m4 2-frame HOME press | moot (HOME parked) | D2 |
| m5 WAV reader | `struct` RIFF parser, EXTENSIBLE-PCM accepted, 8 MiB cap, `array` blocks, no `audioop`, two more REDs | D4, L3b |
| m6 core mic behaviours | AdjustSampleRate restart, chunk truncation and wrap, raw-state loads, idempotent close, S3 pass needs the slope | D4, S3, L2 |
| m7 `set_mic` without `mic=` | `ArgumentError` | D4, L3b |
| m8 the raw right eye in the top slot | `right_eye()` returns a copy; RAW with RIGHT plus TOP/BOTTOM refused | D3, L1, L3a |
| m9 the cost measure | on the stereo 3d scene, ABAB x3 under one lock, load recorded, repeated on the PC; RSS per instance | S2, D2 |
| m10 item parents | parent set to laz-1200 in each item's move commit | 8 |
| m11 anchors predate two running lanes | main loop re-verifies anchors before each brief | 6 |
| m12 counts when an item parks | E2E count and the bumps follow the shipped items | 1, 7, D5 |
| m13 `run(screens=)` | dropped; stereo adds `right` to every batch shot (`Shot.right`) | 3, L3a |
| m14 bottom reference ambiguous | factor-1 non-stereo bottom of the CPU-drawn 2D app; GPU content not compared | L1 |
| m15 cost | re-estimated | 12 |
| not taken | m8's optional eye flag in `map.dims`: the copy and the refusal close the hazard, and a map field costs a layout row | - |

Facts read in the core (patched tree `dl/azahar-src/build-src/azahar-unified-source-2126.2/src/`, written `src/`):
- **HOME needs a core patch.** The core notifies HOME only when a Home Menu applet is registered
  (`src/core/hle/service/apt/applet_manager.cpp:1742-1748`, deliberately). A directly booted app never has one.
- **The right eye is in the frame.** With `citra_render_3d=side-by-side-full` the frame stays 400f x 480f
  (`src/citra_libretro/emu_window/libretro_window.cpp:245-297`). The layout is built at half width
  (`src/core/frontend/emu_window.cpp:214-229`) and doubled (`:296-298`). The eyes are drawn side by side
  (`src/video_core/renderer_vulkan/renderer_vulkan.cpp:928-934`, bottom `:987-993`), with nearest sampling
  (`src/citra_libretro/core_settings.cpp:1296`; `renderer_vulkan.cpp:189`, `:314-316`).
- **Touch under side-by-side is broken in the core.** The libretro tracker's `IsWithinTouchscreen`
  (`src/citra_libretro/input/mouse_tracker.cpp:74-81`) halves SideBySideFull like SideBySide, and outside that range
  the old position stays pressed (`:178-187`).
- **The mic gets at most 128 samples per frame.** It opens at 48000 Hz (`src/audio_core/libretro_input.cpp:96`) and
  reads 128 per `retro_run` (`:72`, `:232-233`) after 10 warm-up frames (`:179`, `:221-224`). Real time needs about
  802, so the guest hears a WAV about 6.3 times slower, in order.

## 0. Reading list (builders read only their lane's rows)

- The two item files with their "Lessons and notes", and this plan's lane section.
- `docs/plans/phase-11.md` section 5 (common rules, load policy, deploy steps), reused except where section 6 changes it.
- `docs/map/rules.md`, `docs/map/runners.md`: private words, storage rows, worktree links, Mac and PC locks.
- `host/azhost.h`, `docs/HOST-API.md` (host lanes); `docs/USING.md` 2a, 2b, 9, 12b, 20 (Python lanes);
  `docs/briefs/p11-d4-final.md` (deploy steps D2, D2b, D3).

## 1. Exit gate

Phase 12 closes when all of these hold, on the Mac and on the Windows PC:
1. Each of 1113 and 1114 has either shipped (Python, CLI, live flag, USING section and section 20 row, as section 3
   lists) or been parked by its spike's drop rule. A parked item has the spike's numbers in its Evidence, the reason
   in its notes and its phase 13 candidate filed. 1108's desk-check citation is in its notes.
2. Each lane's planted faults turn its tests red, and the fixed code turns them green.
3. The full suite passes with `LAZ_REQUIRE_EMULATOR=1` on the Mac and on the PC, run from main after D3. Every gate
   report lists skipped tests by name. No test is skipped for load at close: each load-skipped test is run alone at
   load < 10 or on the PC, and its pass is recorded.
4. Default runs do not change. `tests/python/test_p11_golden.py` matches the golden as re-recorded by L0 (phase 11
   host, phase 12 app; only `s=` may differ from today's JSON, with the reason committed).
5. The E2E proof (section 7) passes on both machines, in `runs/p12-e2e/<mac|pc>/`.
6. The core stays at the phase 11 revision: no file under `core/patches/` changes.
7. If anything ships: host ABI 9 and live protocol 5, and an old Python refuses the new host and the reverse
   (`HostError("ABI mismatch: ...")`, `python/libazahar/_abi.py:176-178`; `_live_proto.py:17`). If both items park,
   neither number moves.
8. The PC live install runs the phase 12 DLL and code (D3), and the requester was told before the restage.
9. One opus as-built review has run, and its blockers are fixed.

## 2. Design decisions

### D1. Scope

| Item | Feature | Spike | If it passes | If it fails |
|---|---|---|---|---|
| laz-1108 | HOME | none: parked by desk check (D2) | - | phase 13 core step |
| laz-1113 | right eye at factor 2 | S2 | L1, L3a | parked; candidate: core option for `mono_render_option` or a renderer fix |
| laz-1114 | mic from a WAV | S3 | L2, L3b | parked; candidate: the read-size patch |

L0 (test-app hooks `stereo`, `mic`) comes first. The spikes are throwaway: a scratch worktree, temporary host hacks,
nothing merged. Their reports decide D3 and D4, which the main loop freezes before the wave 2 briefs.

### D2. HOME: parked to phase 13 now

- The host never presses L3, id 14 (`host/input.c:220` answers 0 for ids 14 and 15; `:148` asserts bit 14 clear).
  The core maps HOME to L3 (`src/citra_libretro/citra_libretro.cpp:210-211`).
- The APT event sends `HomeButtonSingle` only `if (GetAppletSlot(AppletSlot::HomeMenu)->registered)`
  (`applet_manager.cpp:1748`). Jumping home goes through `EnsureHomeMenuLoaded` (`:1609-1627`), which needs the
  NAND Home Menu title.
- The main loop writes this citation into 1108's notes and files HOME as a phase 13 core step:
  - an option-gated patch that sends `HomeButtonSingle` to the app when no Home Menu is registered;
  - it must also refuse the jump home cleanly, because an app that allows HOME will try to jump and fail at
    `EnsureHomeMenuLoaded`.
- Guy gets one question only if he would rather drop HOME. No `home` hook goes into the test app now; phase 13 adds
  it with the patch.

### D3. Right eye: side-by-side-full at factor 2, one mode

- `Emulator(stereo=True)` adds `citra_render_3d=side-by-side-full` and `citra_resolution_factor=2`, the only stereo
  mode. The frame is 800x960: left eye in the left half, right eye in the right half, the bottom screen in both.
- The host reads `citra_render_3d` at boot (pattern `host/api.c:523-527`) using an allow-list. Absent or `off` gives
  `default`; `side-by-side-full` gives `sbs_full`; anything else is `AZH_E_ARG` naming the two allowed values. The
  core also takes `side-by-side`, `anaglyph`, `interlaced`, `reverse-interlaced` and `cardboard`
  (`core_settings.cpp:543-566`, parsed `:1113-1127`, `:1133-1134`, unknown values fall back to Off). Those keep
  400f x 480f and change only the pixels.
- `host/crop.c:9-30` (`azh_crop_rects`, `host/azh_pure.h:17-20`) gains the mode and a right rect. Predicted for
  factor 2 (layout 400x960, scale 1, centered, `src/core/frontend/framebuffer_layout.cpp:57-59`, `:150-190`):
  top (0,240,400,240), bottom (40,480,320,240), right (400,240,400,240). **Unmeasured**: L1 uses S2's numbers.
  - The 2D app's framebuffers are CPU-written, so the eyes should equal a factor-1 shot. S2 checks this. If it is not
    exact, 1113 parks; it never ships half-size eyes.
  - GPU-drawn 3D is rendered at 2x and decimated 2:1, so it is not compared against a 1x render.
- Screens: `AZH_SCREEN_RIGHT = 4`, `AZH_SCREEN_ALL = 7` (`host/azhost.h:23`). Both screen checks change:
  `host/api.c:544-545` and `azh_shot` at `:608`. The layout table gains `const.AZH_SCREEN_RIGHT` and
  `const.AZH_SCREEN_ALL` (`api.c:174-176`). PNGs are `<prefix>_right.png`, and in batches `shot_<frame>_right.png`
  (`host/run.c:232`). RIGHT without stereo is `AZH_E_ARG`.
- Raw: a RIGHT-only raw shot copies the right eye into the map's top slot (the `run.c:204-213` copy, with the top
  rect replaced), so the map and `AZH_WATCH_AREA_OFF` (`host/azh_internal.h:29-36`) stay put.
  - RAW with RIGHT plus TOP or BOTTOM is `AZH_E_ARG`.
  - The 400x480-only check at `run.c:194` becomes "the crop's top rect is 400x240", and the `AZH_FMT_RAW` comment
    at `azhost.h:24` changes to match.
  - Under stereo, `screens()` returns the left eye at native size as its top. `right_eye()` returns a copy, so an
    earlier `screens()` view is not silently changed.
- Touch under stereo is refused at every factor. Python raises an `ArgumentError` that cites
  `mouse_tracker.cpp:74-81`. The host does no touch-mode work, and `input.c` is not touched. The fix (SideBySideFull
  takes the full-width branch) is a phase 13 core candidate.
- Cost: factor 2 reads back 4x the pixels. S2 and D2 record the wall time per frame and the RSS per instance, and
  USING gives both numbers plus the pool cap (rules.md rules 5 and 7).

### D4. Microphone: the host serves the interface and paces by frame count

- Today the host refuses `GET_MICROPHONE_INTERFACE` (`host/env.c:232`). It will answer only when `azh_mic_feed(path)`
  ran before `azh_boot`; with no feed nothing changes. Python adds `citra_input_type=frontend` (values in
  `core_settings.cpp` around 278-281, mapped at `:1015-1023`; the profile has `none`, `host/options-default.txt:10`).
- The WAV reader is pure stdlib, built on `struct`, so it behaves the same on Python 3.10 (PC) and 3.12+.
  - It parses the RIFF and fmt chunks. It accepts PCM (format 1) and EXTENSIBLE (0xFFFE) with the PCM subformat.
  - It accepts 8-bit (unsigned) and 16-bit, mono or stereo (averaged), at 8000-192000 Hz.
  - It refuses 24/32-bit and float with a clear message, and never uses `audioop` (removed in 3.13).
  - It resamples linearly in `array` blocks to 48000 Hz mono s16le `<workdir>/mic.raw`. The cap is
    `AZH_MIC_MAX_BYTES` = 8 MiB (87 s of audio), refused above that in both Python and the host. The file is opened
    `O_BINARY` (`tools/check-obinary.sh`).
- `host/mic.c` holds the pure pacing plus the callbacks.
  - `open_mic` returns one static handle and records the rate (48000, `libretro_input.cpp:96`). A second concurrent
    `open_mic` is logged (`CreateMic` replaces the object, `src/core/hle/service/mic/mic_u.cpp:372-385`), and
    `close_mic` is idempotent.
  - `set_mic_state(true)` zeroes the cursor and the due count.
  - On each `retro_run` while sampling: `due(n) = n * 13443408000 / 16756991`. That is 48000 x 4481136 / 268111856
    reduced, 802.257 per frame (`src/core/core_timing.h:38`, `:43`), exact in int64 to n = 1e8.
  - `read_mic(num)` returns `min(num, due - delivered)` samples, then zeros once the file ends.
- **The pacing is dormant under the current core.** The 128-sample read means `due - delivered` only grows (about
  674 per frame), so `read_mic` always returns 128. Its integration test belongs to the phase 13 read-size patch. In
  phase 12 the pacing is proved only by unit tests with an injected frame count.
- The cursor restarts at every `set_mic_state(true)` (`libretro_input.cpp:170`). The guest's `AdjustSampleRate`
  calls stop then start (`:199-209`), so a mid-session rate change restarts the file; USING says so. It also
  restarts at boot (with or without a state), `reset()`, `load_state` and raw-state loads (`azh_state_mem_load`,
  `azhost.h:126`); the core re-creates the mic on any load (`mic_u.cpp:415-421`).
- The core resamples each popped chunk on its own and truncates (`libretro_input.cpp:257-275`), losing about 0.3 of
  a sample per chunk. So slope checks compare steps within a chunk, using differences mod 32768 (S3, L2).
- `emu.set_mic(path)` swaps the feed and zeroes the cursor. `set_mic(None)` gives silence. `set_mic` on an instance
  booted without `mic=` is an `ArgumentError` ("boot with mic= to swap feeds"): the interface was refused at
  `CreateMic`.
- `azh_mic_info(&delivered, &due, &state, &bytes)` feeds the status lines and the leak test; `bytes` is the live
  buffer size. USING: "the guest hears the file about 6.3 times slower than real time; samples arrive in order and
  repeat run to run".

### D5. ABI 9, protocol 5, joins

- ABI 9 (`host/azhost.h:10`) brings `AZH_SCREEN_RIGHT`/`ALL`, the crop mode, `azh_mic_feed` and `azh_mic_info`. L1
  owns the ABI line. L2 adds its declarations next to `azh_mem_probe` (`:141`) and its exports next to
  `_azh_mem_probe` (`host/libazhost.exports:22`).
- Live protocol 5 (`_live_proto.py:17`) brings `live start --stereo`, `--mic FILE`, the `right` PNG in shot replies,
  and the recipe keys `# stereo: on` and `# mic: FILE sha256=...`. A runtime mic swap stays in the batch API.
- If an item parks, its ABI rows, flag and key are dropped. If both park, there is no bump.
- The main loop joins these one-line conflicts at merge:
  - `azhost.h`, `libazhost.exports`, `azh_internal.h`, `azhost_main.c`, `host/api.c`, `tests/host/test_main.c`
    and `test_main.h` (hand registration, `:34-45`) and `docs/HOST-API.md` (L1 and L2);
  - the `Emulator.__init__` kwargs (`emulator.py:242-246`: `stereo=` from L3a, `mic=` from L3b) and the `run`
    flags after `--motion` (`_cli.py:503`).
- The main loop writes the ABI 9 export checks (`tests/host/test_abi9.c`) after both L1 and L2 merge.

## 3. Command line and API

| Item | Python | CLI | Live | USING |
|---|---|---|---|---|
| 1113 | `Emulator(stereo=True)`; `emu.shot(prefix)` returns `(top, bottom, right)`; `emu.right_eye()` returns a `(240, 400, 4)` copy; batch shots gain `Shot.right` (an `Optional[Path] = None` field added at the end); touch raises `ArgumentError` | `python -m libazahar run APP --stereo` (each `--shot` also writes `_right.png`); `azhost run ... --opt citra_render_3d=side-by-side-full --opt citra_resolution_factor=2` | `live start --stereo`; shot replies gain key `right` | 9, part "Right eye" |
| 1114 | `Emulator(mic="voice.wav")`; `emu.set_mic(path_or_None)`; `emu.mic_info()` returns `MicInfo(delivered, due, state, bytes)` | `run --mic FILE`; `azhost run ... --mic RAW` (48 kHz mono s16le) | `live start --mic FILE`; `mic=` in `live status` | new 12c "Microphone" |

mGBA and libmgba-py have no equivalents (`docs/research/feature-gap.md` rows Microphone :81, Right-eye image :102).

## 4. Files

- L0: `testapp/source/control.c`, `control.h`, `main.c`, `scene3d.c`, `record.c`, `record.h`;
  `tests/testapp_log.py`, `tests/stereo_check.py` (new); `tests/data/p11-golden.json` (re-recorded).
- L1: `host/crop.c`, `azh_pure.h:17-20`, `frame.c`, `run.c`, `api.c` (screens `:544-545`, `:608`, layout rows
  `:174-176`), `tests/host/test_rawcopy.c`.
- L2: `host/mic.c` (new), `env.c:232`, `api.c` (feed, info, boot, reset and load hooks), `Makefile:56`, `:125`,
  `tests/host/test_mic.c` (new).
- L3a and L3b share `python/libazahar/_abi.py`, `_host.py`, `_worker.py`, `emulator.py`, `_cli.py`. L3a owns
  `results.py` (`Shot`, `:13-20`); L3b owns `_wav.py`.
- L4: `live.py`, `_live_holder.py`, `_live_recipe.py`, `_live_proto.py`. E: `tests/p11_e2e.py`.
- Shared joins: D5. Each lane writes its own `tests/python/test_p12_*.py` and its own USING section.

## 5. Spikes (wave 1, after L0 and D1; scratch worktrees; nothing merged; Mac)

Each spike is one sonnet agent (about 60 calls) in `.claude/worktrees/p12-s<n>`. It has storage rows for the
worktree, `runs/p12/s<n>/` and the report `/tmp/libazahar-py-p12-s<n>-report.md`, which states the verdict against
the drop rule first. Emulator runs take `sh tools/maclock.sh wait p12-s<n> 3600`. The worktree is deleted at hand-back.

**S2 right eye.** Hack: a full-frame PNG dump (`LAZ_FULL_FRAME=1`) in `frame.c`. Runs: app `stereo=1` in the 2D
and 3d modes, factor 2, `citra_render_3d=side-by-side-full`, `citra_factor_3d` 0 and 100. Measure:
1. The frame size (`frame size` log, `host/frame.c:49-50`).
2. The left-top, right-top and bottom rects, from the corner markers with `tests/stereo_check.py`.
3. The right rect has the right-eye colour, in 2D and in 3d.
4. In 2D, the left rect, the right rect (colour aside) and the bottom equal the factor-1 non-stereo shots pixel for
   pixel.
5. Confirmation of B1: touch at x = 0, 139, 140, 200 and 319 through a hacked mapping. The guest must report the
   stale position for x >= 140.
6. Cost on the stereo 3d scene: factor 1 non-stereo against factor 2 stereo, interleaved ABAB three times each under
   one lock, with the load recorded. Also the RSS per instance at factor 2.

**Drop rule:** if 3 fails (the right rect never shows the right-eye colour) or 4 fails (not exact), 1113 parks with
the measured difference as its reason. The candidate is a core option for `mono_render_option`
(`src/common/settings.h:618`, not a libretro option) or a renderer fix. If 5 does not show the predicted stale
touch, the result goes into the report and touch stays refused. Cost never drops the item; the numbers go to USING.

**S3 microphone.** Hack: `env.c` answers the interface with a stub serving a ramp (sample i = i mod 32768) and logs
each callback's thread against the run thread. `citra_input_type=frontend`; app `mic=1`. Measure:
1. When and on which thread the core asks, and whether `open_mic`, `set_mic_state` and `read_mic` arrive as
   `libretro_input.cpp:80-111`, `:155-180` and `:212-234` say.
2. Samples per frame in the guest buffer (expect about 87 at 32728 Hz).
3. The slope: within a chunk, steps of about 1.47 (48000 / 32728.5) mod 32768.
4. Two identical runs give identical `mic` rows.
5. A state saved while sampling and loaded, both by file and by raw state: the mic reopens and samples restart.
6. The warm-up frames.

**Drop rule:** 1114 parks if the interface is never asked for, if `read_mic` is never called, if 3 fails (wrong or
corrupted samples), or if 4 fails (a test tool must repeat). Each reason goes into the item's notes. If samples
arrive slowed but in order, 1114 ships with the rate documented, and the read-size patch is filed for phase 13. A
callback off the run thread does not drop the item; `host/mic.c` then guards its state with a mutex (thread rule
`host/run.c:17-20`).

## 6. Lanes

Common rules: phase 11 section 5 (sonnet builders, briefs from `docs/briefs/TEMPLATE.md`, worktree links to MAIN's
`vendor/`, `dl/`, `build-core/`, storage rows, planted faults first, about 100 calls, fakes first, emulator gates
last under `maclock.sh wait`), with these changes:
- Leak checks for new code are deterministic and never load-gated.
- Every gate report lists skipped tests by name.
- The main loop re-verifies each lane's anchors against main before writing its brief, after the two running phase
  11 lanes merge.
- Lanes never build the Windows DLL and commit only on their own branch. The main loop merges and adds the
  `__init__.py` exports, the USING section 20 rows and the item moves.

| Lane | Items | Calls | Wave | Waits for | Machine | Agent h |
|---|---|---|---|---|---|---|
| L0 `p12-app` | hooks `stereo`, `mic`; `hooks=`; golden re-record | 90 | 0 | phase 11 closed | Mac (devkitARM, emulator) | 1.0 |
| S2, S3 | spikes | 60 each | 1 (parallel) | L0, D1 | Mac (lock queue) | 1.0 + 1.0 |
| L1 `p12-stereo-host` | 1113 C side, ABI 9 | 90 | 2 | S2 go, D3 frozen | Mac | 1.25 |
| L2 `p12-mic-host` | 1114 C side | 100 | 2 (parallel with L1) | S3 go, D4 frozen | Mac | 1.5 |
| L3a `p12-stereo-py` | 1113 Python, CLI, `Shot.right` | 90 | 3 | L1, D2 | Mac | 1.0 |
| L3b `p12-mic-py` | 1114 Python, CLI, WAV reader | 100 | 3 (parallel with L3a) | L2, D2 | Mac | 1.5 |
| L4 `p12-live` | live flags, recipe keys, protocol 5 | 80 | 4 | L3a, L3b, D2b | Mac | 1.0 |
| E `p12-e2e` | E2E checks | 50 | 4 (parallel with L4) | L3a, L3b, D2b | Mac, PC in D3 | 0.5 |
| R | as-built review | - | 5 | all | Mac, read-only (opus) | 1.0 |
| F `p12-fix` | R's blockers | 80 | 6 | R | Mac | 1.0 |

Parallel waves share no hunk. Wave 1: S2 and S3, serialized by the Mac lock. Wave 2: L1 and L2, with joins per D5.
Wave 3: L3a and L3b. Wave 4: L4 and E. If an item parks, its lanes drop.

### Deploy steps (main loop, from merged main)

- **D1, after L0.** Run `make testapp` and copy `build/testapp.3dsx` and its ELF into the spike worktrees and the PC
  lane folder. A test that needs a hook skips only when the app's start line lacks that name in `hooks=`, and that
  skip is a failure under `LAZ_REQUIRE_EMULATOR=1`. CI's released app has no `hooks=`, so CI skips.
- **D2, after L1 and L2.** On the PC, following `docs/briefs/p11-d4-final.md` steps 1-3:
  - build the DLL with llvm-mingw, then `make check && make && make test-version && make test-host` (`test_mic`
    included, `0 failed`);
  - `check_layout` reports ABI 9 with its new rows; copy the DLL into a NEW folder `D:\lazpy\live\host\<sha>\` and
    record its sha256;
  - host-level emulator checks: `azhost run --mic RAW` and `--opt citra_render_3d=side-by-side-full --opt
    citra_resolution_factor=2` with shots;
  - S2's cost and RSS pair repeated on the PC.
- **D2b, after wave 3.** On the PC: the L3a and L3b emulator tests with `LAZ_REQUIRE_EMULATOR=1`, plus the Python
  `set_mic` x100 RSS loop (the PC has no load average, `tests/python/test_raw_state_live.py:74`).
- **D3, after F.** Everything in D2 and D2b, the FULL PC suite, `tests/p11_e2e.py --phase 12 --out
  runs/p12-e2e/pc`, and on the Mac the full suite and E2E at load < 10. Load-skipped tests run alone (exit gate 3).
  Tell the requester about protocol 5 first, then restage the PC live install (`tools/win/stage_live.py`, the
  `p10-pc-stage` sub-folder) and send the DLL hash, the ABI and the protocol.

### L0 `p12-app`: test-app hooks and the golden

Anchors: `testapp/source/control.c:79-86` (key pattern), `control.h`; `main.c:185-204` (`draw_frame_2d`, `GFX_LEFT`
only), `:218-233` (`run_hooks`), `:285-292` (exit); `scene3d.c:66-67` (screen targets); `record.c:44` (start line);
`tests/python/test_p11_golden.py:30-35`; libctru `services/mic.h:13`, `:19`, `:30`, `:39`, `:45`, `apt.h`.

Commits:
1. Key `stereo`: `gfxSet3D(true)`. `draw_frame_2d` also draws to `GFX_TOP, GFX_RIGHT` with the same markers on a
   right-eye background colour. The 3d scene adds `C2D_CreateScreenTarget(GFX_TOP, GFX_RIGHT)`, cleared to the
   right-eye colour.
2. Key `mic`:
   - init: `buf = memalign(0x1000, 0x30000)`, `micInit(buf, 0x30000)`, then `MICU_StartSampling(MICU_ENCODING_PCM16_SIGNED,
     MICU_SAMPLE_RATE_32730, 0, micGetSampleDataSize(), true)`;
   - every 10 frames, log `mic f= off= first= last= n=` with `off` from `micGetLastSampleOffset()`;
   - at exit, `MICU_StopSampling()`, `micExit()`, `free(buf)`.
3. The start line gains `hooks=<comma list>`, the keys enabled this run (`hooks=` empty when none).
4. `tests/testapp_log.py` parsers, and `tests/stereo_check.py` (eye colours and corner markers on a PNG) with fast
   tests on canned lines and canned PNGs.
5. Golden re-record: phase 11 host plus the new app, hooks off. Compare field by field with today's JSON: only `s=`
   may differ. Commit the new JSON with that reason, and update the comment at `test_p11_golden.py:30-35`.

REDs:
- the right eye drawn in the left colour (the canned-PNG test of `stereo_check.py` fails);
- the `mic` row prints the offset as `n` (the parser's range check fails);
- a `hooks=` list that omits `mic` (the skip rule's unit test fails);
- a planted change outside `s=` (the field-by-field compare fails).

Gate: `make testapp` builds; the re-recorded golden passes; one boot per key logs its rows (`mic` shows `n=0` under
`citra_input_type=none`).

### L1 `p12-stereo-host`: crop mode, right eye, ABI 9

Anchors: `host/crop.c:9-30`; `azh_pure.h:17-20`; `frame.c:44-60`, `:151-161`; `run.c:194-213`, `:232`;
`api.c:174-176`, `:523-527`, `:544-545`, `:608`; `azhost.h:10`, `:23-24`; `azhost_main.c:335`, `:353`;
`tests/host/test_rawcopy.c`.

Commits:
1. Pure crop with the mode and the right rect from S2's numbers, with host tests.
2. Allow-list mode read at boot; `AZH_SCREEN_RIGHT`/`ALL` in both checks and in the layout rows; the right PNG; the
   raw right eye into the top slot; RAW with RIGHT plus TOP or BOTTOM refused.
3. ABI 9 and HOST-API.md.

REDs:
- the crop ignores the mode (the stereo top shot carries the right colour);
- the right rect is off by one pixel (corner test);
- `anaglyph` accepted (allow-list test);
- `azh_shot` (`:608`) still refuses 4;
- RAW with RIGHT plus TOP accepted.

Gate:
- With `stereo=1`, the top shot has only the left colour and the right shot only the right colour, with markers at
  the rect corners.
- The bottom shot equals the factor-1 non-stereo bottom of the CPU-drawn 2D app. GPU content is not compared.
- A default run matches the golden. RIGHT without stereo is `AZH_E_ARG`.

### L2 `p12-mic-host`: the interface, pacing and the feed

Anchors: `host/env.c:216-234`; thread rule `run.c:17-20`; frame tick `run.c:157`; `api.c` (open, boot, reset,
`azh_state_mem_load`); `Makefile:56`, `:125`; `tests/host/test_main.c:34-45`; `vendor/libretro.h:2533`,
`:8899-8901`, `:8918-9047`; core `src/audio_core/libretro_input.cpp:46-111`, `:155-234`;
`src/citra_libretro/citra_libretro.cpp:252-256`.

Commits:
1. Pure `host/mic.c`: buffer, cursor, reduced int64 `due(n)`, read with silence padding, reset on state true,
   idempotent close, a logged second open. It goes in `TEST_SRC` and `WIN_TEST_SRC`, with `tests/host/test_mic.c`
   using an injected frame count.
2. The callbacks, and the env answer only when fed before boot. The frame tick, and resets on boot, reset, file
   loads and raw-state loads.
3. `azh_mic_feed`/`azh_mic_info` (with `bytes`) in ABI 9; `azhost run --mic RAW`; HOST-API.md.

REDs (unit tests unless marked):
- `read(2000)` after n frames returns other than `due(n) - delivered`;
- a planted wall-clock pacer fails a test that advances frames but not time;
- `due` computed as `n * 48000 * 4481136` overflows at n = 1e8;
- the cursor is not reset on `set_mic_state(true)`;
- the old buffer leaks on feed replace (live `bytes` is not 0 after 100 feed/replace/close cycles);
- a 8 MiB + 1 feed is accepted;
- the interface is answered without a feed (golden, emulator).

Gate: a ramp feed with app `mic=1` gives about 87 samples per frame with within-chunk steps of about 1.47 mod 32768.
Two runs are identical. A file load and a raw-state load restart at sample 0. A default run matches the golden.
`make check` is clean.

### L3a `p12-stereo-py` and L3b `p12-mic-py`

**L3a.**
- Anchors: `emulator.py:32` (`MOTION_OPTION` pattern), `:242-246`, `:349-366`, `:443-448` (`run`), `:688-713`;
  `results.py:13-20`; `_abi.py:38-40`, `:53`; `_worker.py:165-168`; `_cli.py:484-515`.
- Work: `stereo=` (both options; a clash with `options=` is an `ArgumentError`); the 3-path `shot`; `right_eye()`
  returning a copy; `Shot.right` filled on every batch shot under stereo; touch refused under stereo; `run --stereo`;
  USING 9.
- REDs: `shot` returns 2 paths under stereo; `right_eye()` returns a view (an earlier `screens()` array changes);
  touch is accepted under stereo.

**L3b.**
- Anchors: `_wav.py` (writer only: `wav_bytes :27`, `write_wav :35`), `emulator.py:242-246`, `_host.py:14-33`,
  `_worker.py:165-168`, `_cli.py:503`.
- Work: the `struct` reader `read_wav_48k_mono`, tested on generated WAVs (8/16-bit, mono/stereo,
  22050/44100/48000 Hz, EXTENSIBLE-PCM, over-cap); `mic=`; `set_mic` (`ArgumentError` without `mic=`, `None` gives
  silence); `mic_info`; ops `mic_feed`/`mic_info`; `run --mic`; USING 12c.
- REDs: stereo read from the left channel only; the resample drops the last sample; 8-bit read as signed; 24-bit
  accepted; 8 MiB + 1 accepted; `set_mic` without `mic=` accepted.

Gates (both): the fast suite is green on fakes. The emulator tests pass under the Mac lock: the right-eye colour
check, and a ramp WAV whose guest rows show the slope. The RSS loop is deferred to D2b only.

### L4 `p12-live` and E `p12-e2e`

**L4.**
- Anchors: `live.py:1063-1065`; `_live_holder.py:502`, `:520`; `_live_recipe.py:75-100` (`--motion` at `:90`);
  `_live_proto.py:17`.
- Work: `--stereo`; `--mic FILE`, copied into the session like `--cheats`; key `right` in shot replies; `mic=` in
  status; the recipe keys and their replay; protocol 5.
- REDs: replay drops `--mic`; a protocol 4 holder is not told to restart.
- Gate: the live recipe with both flags replays to the same right-shot hash and the same guest `mic` rows.

**E (`tests/p11_e2e.py`).**
- Add check 9 "right eye" (colours, corners, bottom equal to factor 1) and check 10 "mic" (ramp slope, two runs
  equal). A parked item drops its check.
- `--phase 12` (default out `runs/p12-e2e/<machine>`), `--only N,...`, and a docstring and `--help` that stop saying
  "eight".
- RED: a check 10 that compares one run with itself must fail on a planted second-run difference.

## 7. End-to-end proof

`python3 -I tests/p11_e2e.py --phase 12 --out runs/p12-e2e/<mac|pc>` prints `E2E: k/N PASS`. N is phase 11's eight
checks plus one per shipped item. Check 9 boots `stereo=True` and compares its three shots against S2's references.
Check 10 boots `mic=` with a generated ramp WAV twice, and compares the rows and the slope. The output folder gets
its storage row in the commit that creates it.

## 8. Staging

0. Phase 11 closes (laz-1100). The main loop opens laz-1200, writes 1108's desk-check note and files the HOME step
   for phase 13. It moves 1113 and 1114 to `1-in-progress/` as their spikes start, setting `parent: laz-1200` in the
   same commit.
1. L0, then D1.
2. S2 and S3. The main loop freezes D3 and D4, writes the verdicts into Evidence, and parks failures with reasons.
3. L1 and L2, merge, D2 on the PC.
4. L3a and L3b, merge, D2b on the PC.
5. L4 and E, merge.
6. R (opus), then F, then D3, then close and record `tests/data/p12-golden.json`.

## 9. Risks

| Risk | Caught by |
|---|---|
| R1. The rect prediction is wrong | S2 measures it; L1 uses measured rects only; the corner gate |
| R2. Stereo silently changes shots | the allow-list, the crop mode, the golden gate |
| R3. Mic callbacks off the run thread | S3 point 1; a mutex in `mic.c` |
| R4. The mic stream does not repeat | pacing by frames only; the two-run gates in L2 and E |
| R5. A leak hides behind a load skip | deterministic `bytes` test; skips listed; D2b RSS loop on the PC |
| R6. Factor 2 cost and RSS | S2 and D2 numbers in USING with the pool cap |
| R7. Windows paths and `O_BINARY` | `check-obinary.sh`; D2 and D2b |
| R8. Protocol 5 restarts the requester's sessions | told before D3's restage |

## 10. Decisions (rev 0's open questions, closed by the main loop on the review's advice)

- Q1: phase 13 raises the core's mic read to at least 1024 only if 1114 ships, in our own core, in the same revision
  as the `mouse_tracker` touch fix. That patch brings the first integration test of the pacing.
- Q2: HOME is parked now by desk check (D2) and filed as a phase 13 core step. Guy is asked only if he would rather
  drop it.
- Q3: `stereo=True` means side-by-side-full at factor 2, with no fallback. If factor 2 is not exact, 1113 parks.
- Q4: `screens()` gets no third array, and `right_eye()` returns a copy.

## 11. Left ready for phase 13 (core wave: 1111, 1112, 1115)

- These candidates go into one core revision with 1111, 1112 and 1115, so the rebuild, state check and release audit
  are paid once:
  - the HOME step (option-gated `HomeButtonSingle` with no Home Menu, and a clean refusal of the jump home);
  - the `mouse_tracker.cpp` SideBySideFull full-width fix (the touch refusal can then lift);
  - the mic read size of at least 1024, only if 1114 shipped;
  - a `mono_render_option` option or a renderer fix, only if S2 parks 1113.
- Phase 13 starts at ABI 10 and protocol 6, or at 9 and 5 if both items parked.
- `tests/data/p12-golden.json` is recorded at close. Phase 13's patches must match it.
- `tests/p11_e2e.py` takes `--phase` and `--only`. The start line's `hooks=` serves phase 13's new hooks (`home`
  among them).

## 12. Hours

The agent lanes total about 11.75 h: L0 1.0, S2 1.0, S3 1.0, L1 1.25, L2 1.5, L3a 1.0, L3b 1.5, L4 1.0, E 0.5,
R 1.0, F 1.0. Rev 0 had 13.5 h. Dropping S1, L5 and the hook saved about 1.5 h, and dropping touch saved a little in
L1, against small additions in L0 and L3b. The main loop adds about 4.5 h, including D2b and the golden review.
That is about 16 h in all. Phase 11 booked 12.1 h against 25.5 planned, so this is more likely high than low. If
1113 parks, take off about 3.25 h of lanes; if 1114 parks, about 3.5 h.

## 13. Where the claims were checked (re-read 2026-12-15 for rev 1)

- Host: `azhost.h:10` (ABI), `:23-24`, `:126`; `api.c:172-177`, `:604-610`; `frame.c:44-60`; `azh_pure.h:15-20`;
  `azh_internal.h:29-36`; `libazhost.exports:22`.
- Tests: `tests/host/test_main.c:30-46`; `tests/python/test_p11_golden.py:30-35`;
  `tests/python/test_raw_state_live.py:72-76`.
- Python: `results.py:13-20`; `emulator.py:443-448`, `:688`, `:708`, `:733`, `:763`; `_wav.py`.
- Test app: `main.c:185`, `:206`, `:218`, `:292`; `scene3d.c:66-67`; `record.c:44`; libctru `mic.h:13`, `:19`,
  `:30`, `:39`, `:45`.
- Core: `mouse_tracker.cpp:64-82`, `:176-188`; `core_settings.cpp:543-566`, `:1113-1134`; `libretro_input.cpp:72`,
  `:170`, `:199-209`, `:221-224`, `:232-233`, `:257-275`; `mic_u.cpp:50-62`, `:372-386`.
- The rest are rev 0's anchors, unchanged.
- Corrected stale anchors in the item files: 1108's `input.c:174` (now `:148`, `:220`), 1114's `env.c:229` (now
  `:232`), and 1113's stock-tree `core_settings` lines.
- Not verified, so a spike measures it: the factor-2 rects and their exactness (S2), the stale-touch prediction
  (S2 point 5), the mic callback thread (S3), and the right eye for a 2D app under `gfxSet3D` (S2).
- The input-type option lines (`core_settings.cpp` around 278-281) come from a grep, not a full read.
