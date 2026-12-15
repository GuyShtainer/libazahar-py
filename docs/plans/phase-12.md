# Phase 12: host wave (HOME, right eye, microphone)

Status: draft rev 0, before the one opus review (`docs/reviews/phase-12-plan-review.md`, to come). Item:
`docs/status/lazpy/1-in-progress/1200-phase-12-host-wave.md`. Steps: laz-1108, laz-1113, laz-1114
(`docs/status/lazpy/4-not-started/`).

Phase 12 builds the three phase 11 deferrals that need no core rebuild (`docs/plans/phase-11.md` D1 table and
section 10). Each one starts with a cheap spike, because none of the three routes has been run yet. The core stays at
its phase 11 revision. laz-1111, 1112 and 1115 are phase 13 (core wave); section 11 says what this phase leaves ready
for it.

Reading the core source already answers part of each spike. Core lines are in the patched tree
`dl/azahar-src/build-src/azahar-unified-source-2126.2/src/` (written `src/`) unless marked "stock" (`unpacked/`):
- **HOME is probably dead without a core patch**: the core notifies HOME only when a Home Menu applet is registered
  (`src/core/hle/service/apt/applet_manager.cpp:1742-1756`, deliberately); a directly booted app never has one.
- **The right eye is in the frame, at half size by default**: with `citra_render_3d=side-by-side-full` the frame
  stays 400f x 480f (`ComputeLayoutGeometry` ignores `render_3d`, `src/citra_libretro/emu_window/libretro_window.cpp:245-297`);
  the layout is built at half width (`src/core/frontend/emu_window.cpp:214-229`) and doubled (`:296-298`); the eyes
  are drawn side by side (`src/video_core/renderer_vulkan/renderer_vulkan.cpp:928-934`, bottom `:987-993`) with
  nearest sampling (`src/citra_libretro/core_settings.cpp:1296`; sampler `renderer_vulkan.cpp:189`, `:314-316`).
- **The microphone gets at most 128 samples per frame**: opened at 48000 Hz (`src/audio_core/libretro_input.cpp:96`),
  read 128 per `retro_run` (`:72`, `:228-229`) after 10 warm-up frames (`:179`, `:212-215`). Real time needs about
  802, so a WAV reaches the guest about 6.3 times slower, still in order.

## 0. Reading list (builders read only their lane's rows)

- The three item files with their "Lessons and notes": why each was deferred.
- `docs/plans/phase-11.md` section 5 (common rules, load policy, deploy steps): reused here as written.
- `docs/map/rules.md`, `docs/map/runners.md`: private words, storage rows, worktree links, Mac and PC locks.
- `host/azhost.h`, `docs/HOST-API.md` (host lanes); `docs/USING.md` 2a, 2b, 4, 9, 12b, 20 (Python lanes);
  `docs/briefs/p11-d4-final.md` (deploy steps D2, D3).

## 1. Exit gate

Phase 12 closes when all of these hold, on the Mac and on the Windows PC:

1. Each item has either shipped (Python API, CLI, live flag, USING section and section 20 row, as section 3 lists)
   or been parked by its spike's drop rule, with the spike's numbers in its item's Evidence and the reason in its
   "Lessons and notes". A parked item's follow-up exists as a phase 13 candidate (section 11).
2. Each lane's planted faults turn its tests red, and the fixed code turns them green.
3. The full suite passes with `LAZ_REQUIRE_EMULATOR=1` on the Mac and on the PC, run from main after deploy D3.
4. Default runs do not change: `tests/python/test_p11_golden.py` still matches `tests/data/p11-golden.json` with the
   new host and the new test app (every new test-app hook is opt-in, and the host refuses the mic interface unless a
   feed is set before boot).
5. The E2E proof (section 7) passes on both machines, with outputs in `runs/p12-e2e/<mac|pc>/`.
6. The core stays at the phase 11 revision: no file under `core/patches/` changes.
7. Host ABI is 9, and the live protocol is 5. An old Python refuses the new host, and a new Python refuses an old
   host, with the existing errors (`HostError("ABI mismatch: ...")`, `python/libazahar/_abi.py:176-178`; `_live_proto.py`).
8. The PC live install runs the ABI 9 DLL and the phase 12 code (deploy D3), and the requester was told.
9. One opus as-built review has run, and its blockers are fixed.

## 2. Design decisions

### D1. What is in, and the spike in front of each item

| Item | Feature | Spike | Prior from reading the code | If the spike passes | If it fails (drop rule, section 5) |
|---|---|---|---|---|---|
| laz-1108 | HOME button | S1 | fails: HOME is gated on a registered Home Menu | lane L5 `p12-home` | parked to phase 13 as a core-patch candidate |
| laz-1113 | right-eye image | S2 | passes; the open question is the scale (half, or full at factor 2) | lanes L1, L3a | parked; the candidate is a core option that exposes `mono_render_option` |
| laz-1114 | mic from a WAV | S3 | passes, slowed about 6.3x by the 128-sample read | lanes L2, L3b | parked; the candidate is a core patch to the read size |

The test-app hooks (lane L0) come first because every spike needs them. Spikes are throwaway: they run in a scratch
worktree with temporary host hacks, nothing they write is merged, and their report becomes the decision. After the
spikes, the main loop freezes D2-D4 (picks the branch each spike chose) before wave 2's briefs are written.

### D2. HOME: what the code says, and the route if S1 contradicts it

- Today the host never presses L3 (id 14): `host/input.c:220` answers 0 for ids 14 and 15, and `:148` asserts that
  bit 14 is clear. The core maps HOME to L3 (`src/citra_libretro/citra_libretro.cpp:210-211`). The screen-swap check
  reads the same L3 (`:259-290`). Swap mode comes from the option file (`host/options-default.txt:23`, `Toggle`).
- The APT button event polls HOME every 16666 us of emulated time (`applet_manager.cpp:28`, `:1737-1764`). It sends
  `HomeButtonSingle` only `if (GetAppletSlot(AppletSlot::HomeMenu)->registered)` (`:1748`). Even when a game asks
  to jump home, `EnsureHomeMenuLoaded` (`:1609-1627`) launches the Home Menu title from NAND, which we never ship.
- Route, used only if S1 sees the press reach the app:
  - A host button bit `AZH_BTN_HOME = 1 << 12`. Bit 12 is not a libctru PAD key. The mask grows from `0xCFFF` to
    `0xDFFF` (`host/azhost.h:54`, `_abi.py:77`).
  - The query answers id 14 from that bit. Python then sets `citra_swap_screen_mode=Hold` with a press of 2 frames.
    That is the shortest press the 16666 us poll is sure to see, because one frame lasts 16713 us.
  - In Hold mode a frame where HOME is held shows the screens swapped (`citra_libretro.cpp:276-282`). A shot on such
    a frame raises `HostError("screens are swapped while HOME is held")`. Batch shots on those frames are skipped
    and listed in the result.

### D3. Right eye: side-by-side-full plus a crop that knows the layout

- `Emulator(stereo=True)` adds `citra_render_3d=side-by-side-full` (plus `citra_resolution_factor=2` if S2 picks
  factor 2): left eye in the frame's left half, right eye in its right half, the bottom screen in both halves.
- The host reads `citra_render_3d` at boot (pattern `host/api.c:523-527`) into a layout mode, `default` or
  `sbs_full`, and refuses `side-by-side` and `cardboard` (`AZH_E_ARG`): they keep the frame size and change only its
  contents, so today's crop would cut the wrong pixels silently.
- `host/crop.c:9-30` (`azh_crop_rects`, `azh_pure.h:19-20`) gains the mode and a right rect. Predicted from
  `src/core/frontend/framebuffer_layout.cpp:57-59`, `:150-190` (centered on both axes, `:186-187`), **unmeasured**;
  the lane uses S2's numbers:
  - factor 1 (frame 400x480, layout 200x480, scale 0.5): top (0,120,200,120), bottom (20,240,160,120), right
    (200,120,200,120), a nearest 2:1 subsample;
  - factor 2 (frame 800x960, layout 400x960, scale 1): top (0,240,400,240), bottom (40,480,320,240), right
    (400,240,400,240), native size decimated 2:1 from a 2x render: CPU-written 2D should be exact, GPU 3D will not
    match a 1x render.
- `AZH_SCREEN_RIGHT = 4`, `AZH_SCREEN_ALL = 7` (`host/azhost.h:23`, check `host/api.c:544-545`); PNG
  `<prefix>_right.png`, batch `shot_<frame>_right.png` (`host/run.c:232`); RIGHT without stereo is `AZH_E_ARG`.
- A raw right eye goes into the map's top slot through a RIGHT-only raw shot (the `run.c:204-213` copy with the top
  rect replaced), so the map and `AZH_WATCH_AREA_OFF` (`host/azh_internal.h:29-36`) do not move. The 400x480-only
  check at `run.c:194` becomes "the crop's top rect is 400x240".
- Touch: at factor 2 `host/input.c:15` (`FRAME_W/H`, `BOT_X/Y`) and `azh__touch_pointer` (`:107-118`) follow the
  mode, and S2 checks (x, y) arrives as (x, y). At factor 1 touch would lose half its positions, so Python refuses
  touch under stereo with an `ArgumentError` naming why.
- Cost: factor 2 reads back 4x the pixels; S2 records wall time per frame for both, and USING states the number
  (rules.md rule 7).

### D4. Microphone: the host serves the interface and paces samples by frame count

- The host refuses `GET_MICROPHONE_INTERFACE` today (`host/env.c:232`) and answers it only when `azh_mic_feed(path)`
  ran before `azh_boot`. Python adds `citra_input_type=frontend` (values in `src/citra_libretro/core_settings.cpp`
  around 278-281, mapped at `:1015-1023`; the profile has `none`, `host/options-default.txt:10`). No feed, no change.
- Python converts the WAV with stdlib `wave` (8/16-bit PCM, mono or stereo averaged, 8000-192000 Hz, linear
  resample) to 48000 Hz mono s16le `<workdir>/mic.raw`. The host loads it whole, at most `AZH_MIC_MAX_BYTES` = 64 MiB
  (about 11.6 min), opened `O_BINARY` (`tools/check-obinary.sh`).
- `host/mic.c`, pure pacing plus callbacks: `open_mic` returns one static handle and records the rate (48000,
  `libretro_input.cpp:96`); `set_mic_state(true)` zeroes the cursor and the due count. Each `retro_run` while
  sampling, `due(n) = n * 13443408000 / 16756991` (48000 x 4481136 / 268111856 reduced, 802.257 per frame;
  `src/core/core_timing.h:38`, `:43`), exact in int64 up to n = 1e8. `read_mic(num)` returns
  `min(num, due - delivered)` samples, zeros after the end of the file. Frames only, never wall time, so it stays
  right if a later core reads more than 128 (section 11).
- The cursor restarts at every guest `StartSampling` (`set_mic_state(true)`, `libretro_input.cpp:168`), boot,
  `reset()` and state load (the load re-creates the mic, `src/core/hle/service/mic/mic_u.cpp:415-421`).
  `emu.set_mic(path_or_None)` swaps the feed and zeroes the cursor.
- `azh_mic_info(&delivered, &due, &state)` feeds status lines. Under the 128 cap the lag grows about 674 samples per
  frame; USING says "the guest hears the file about 6.3 times slower than real time; samples arrive in order and
  repeat run to run".

### D5. ABI 9, protocol 5, lane boundaries

- ABI 9 (`host/azhost.h:9`) brings: `AZH_SCREEN_RIGHT`, the crop mode, `azh_mic_feed` and `azh_mic_info`, plus
  `AZH_BTN_HOME` only if L5 runs. L1 owns the ABI line. L2 adds its declarations next to `azh_mem_probe`
  (`:141`) and its exports (`host/libazhost.exports`, next to `_azh_mem_probe`, line 22). The main loop joins the
  one-line conflicts at merge, as phase 11 joined op tables. There is no deploy between L1 and L2, so both land in 9.
- Live protocol 5 (`python/libazahar/_live_proto.py:17`) brings: `live start --stereo`, `--mic FILE`, the right PNG
  in every shot reply, and the recipe header keys `# stereo: on` and `# mic: FILE sha256=...`. A runtime mic swap
  stays in the batch API only: a recipe replay through `run` cannot change the feed mid-run.
- The new kwargs go at the end of the `Emulator.__init__` keyword list (`emulator.py:242-246`): `stereo=` from L3a,
  `mic=` from L3b. The new `run` flags go after `--motion` (`_cli.py:503`). The main loop joins those lines.

## 3. Command line and API

| Item | Python | CLI | Live | USING |
|---|---|---|---|---|
| 1113 | `Emulator(stereo=True)`; `emu.shot(prefix)` returns `(top, bottom, right)` when stereo; `emu.right_eye()` returns a `(240, 400, 4)` array (raw shot into the top slot); `run(shots=..., screens="all")` | `python -m libazahar run APP --stereo` (each `--shot` also writes `_right.png`); `azhost run ... --opt citra_render_3d=side-by-side-full` | `live start --stereo`; shot replies gain key `right` | 9, new part "Right eye" |
| 1114 | `Emulator(mic="voice.wav")`; `emu.set_mic(path_or_None)`; `emu.mic_info()` returns `MicInfo(delivered, due, state)` | `run --mic FILE`; `azhost run ... --mic RAW` (raw 48 kHz mono s16) | `live start --mic FILE`; `mic=` in `live status` | new 12c "Microphone" |
| 1108 (only if S1 passes) | `Buttons.HOME`; `press(Buttons.HOME)` holds 2 frames | `HOME` in input scripts | key `HOME` in steps (`press HOME`) | 4, new row |

Names: mGBA and libmgba-py have no right-eye or microphone API (`docs/research/feature-gap.md` rows Microphone :81 and
Right-eye image :102). The names follow ours: `screens`, `Motion`.

## 4. Files

The lane sections (6) list every anchor. The ownership is:
- L0: `testapp/source/control.c`, `main.c`, `tests/testapp_log.py`.
- L1: `host/crop.c`, `azh_pure.h:17-20`, `frame.c`, `run.c`, `input.c:15`, `:107-118`, `api.c:544-545`,
  `tests/host/test_rawcopy.c`, `test_touch.c`, `test_abi9.c` (new).
- L2: `host/mic.c` (new), `env.c:232`, `api.c` (feed, info), `Makefile:56`, `:125`, `tests/host/test_mic.c` (new).
- L1 and L2 share `host/azhost.h`, `libazhost.exports`, `azh_internal.h`, `azhost_main.c` (one-line joins, D5).
- L3a and L3b share `python/libazahar/_abi.py`, `_host.py`, `_worker.py`, `emulator.py`, `_cli.py`. L3b alone
  owns `_wav.py`.
- L4: `live.py`, `_live_holder.py`, `_live_recipe.py`, `_live_proto.py`. E: `tests/p11_e2e.py`.
- L5: `host/input.c:148`, `:220`, `azhost.h:54`, `_abi.py:77`, `inputs.py:20-36`.
- Each lane writes its own `tests/python/test_p12_*.py`, its USING section and its HOST-API.md rows.

## 5. Spikes (wave 1, after L0 and D1; scratch worktrees; nothing merged; Mac)

Each spike is one sonnet agent (40-60 calls) in its own worktree `.claude/worktrees/p12-s<n>`, with storage rows for
the worktree, `runs/p12/s<n>/` and its report `/tmp/libazahar-py-p12-s<n>-report.md` (verdict against the drop rule
first). Emulator runs take `sh tools/maclock.sh wait p12-s<n> 3600`. The worktree is deleted at hand-back.

**S1 HOME** (about 40 calls). Hack: `azh__held_query` (`host/input.c:210`) answers id 14 on frames 60-61 when an
environment variable says so; run with `--opt citra_swap_screen_mode=Hold`; app `home=1`. Measure: (1) a `home f=`
row within 10 frames of the press; (2) shots on frames 59-63, how many are swapped; (3) APT warnings in host.log.
**Drop rule:** no `home f=` row in two runs parks 1108, reason "core gates HOME on a registered Home Menu
(`applet_manager.cpp:1748`); a directly booted app never has one", written in the item's notes; the main loop files
the phase 13 candidate (section 11); the `home` hook stays in the test app. If the row appears, L5 runs and S1's
swapped-frame count sets D2's shot rule.

**S2 right eye** (about 60 calls). Hack: a full-frame PNG dump (`LAZ_FULL_FRAME=1`) in `frame.c`. Runs: app
`stereo=1` in 2D and `3d` modes, factors 1 and 2, `citra_render_3d=side-by-side-full`, `citra_factor_3d` 0 and
100. Measure: (1) the frame size (`frame size` log, `host/frame.c:49-50`); (2) the left-top, right-top and bottom
rects from the corner markers; (3) whether the right rect has the right-eye colour; (4) at factor 2 in 2D, whether
the left rect equals the factor-1 default top shot pixel for pixel; (5) touch at factor 2 through a hacked mapping,
5 points read back from the guest log; (6) wall time per frame at both factors, under the load rule.
**Drop rule:** no run where the right rect differs from the left while the app draws different eyes parks 1113,
reason "the core does not render the right eye through libretro", candidate a core option for `mono_render_option`
(`src/common/settings.h:618`, not a libretro option today). Factor 2 exact (4) and touch right (5): D3 takes factor
2. Otherwise factor 1: half-size eyes, touch refused, documented as a preview. Factor 2 above 3x factor 1's wall
per frame: factor 1 is the default and factor 2 stays opt-in (`stereo="full"`).

**S3 microphone** (about 60 calls). Hack: env.c answers the interface with a stub serving a ramp (sample i =
i mod 32768) and logs each callback's thread against the run thread; `citra_input_type=frontend`; app `mic=1`.
Measure: (1) when and on which thread the core asks, and whether `open_mic`, `set_mic_state`, `read_mic` arrive as
`libretro_input.cpp:80-111`, `:155-180`, `:212-229` say; (2) samples per frame in the guest buffer (expect about
87 at 32730 Hz); (3) order: guest values rise about 1.47 per sample (48000 / 32728.5); (4) two identical runs give
identical `mic` rows; (5) a state saved while sampling and loaded: the mic reopens and samples keep coming; (6) the
warm-up frames. **Drop rule:** the interface never asked or `read_mic` never called parks 1114; two identical runs
differing parks 1114 (a test tool must repeat); both reasons go in the item's notes. Samples arriving slowed, as
expected: 1114 ships with the rate documented, and the main loop files the read-size candidate and asks Guy Q1. A
callback off the run thread does not drop it: `host/mic.c` then guards its state with a mutex (thread rule
`host/run.c:17-20`).

## 6. Lanes

Common rules: phase 11 section 5 as written (sonnet builders, briefs from `docs/briefs/TEMPLATE.md`, one worktree per
lane with links to MAIN's `vendor/`, `dl/` and `build-core/` dylib, storage rows, planted faults first, about 100 tool
calls, fakes first, emulator gates last under `maclock.sh wait`, load-scaled timeouts, timing and RSS gates only below
load 10 or on the PC). Lanes never build the Windows DLL. Lanes commit on their branch only. The main loop merges,
adds the `__init__.py` exports and USING section 20 rows, and moves the item files.

| Lane | Items | Calls | Wave | Waits for | Machine | Agent h |
|---|---|---|---|---|---|---|
| L0 `p12-app` | test-app hooks for all three | 80 | 0 | phase 11 closed | Mac (devkitARM) | 1.0 |
| S1, S2, S3 | spikes (section 5) | 40-60 each | 1 (parallel) | L0 merged, D1 | Mac (emulator, lock queue) | 0.5 + 1.0 + 1.0 |
| L1 `p12-stereo-host` | 1113 C side, ABI 9 | 100 | 2 | S2 go, D3 frozen | Mac | 1.5 |
| L2 `p12-mic-host` | 1114 C side | 100 | 2 (parallel with L1) | S3 go, D4 frozen | Mac | 1.5 |
| L5 `p12-home` | 1108 (only if S1 passes) | 80 | 2 (parallel) | S1 go | Mac | 1.0 |
| L3a `p12-stereo-py` | 1113 Python, CLI | 90 | 3 | L1 merged | Mac | 1.0 |
| L3b `p12-mic-py` | 1114 Python, CLI, WAV reader | 100 | 3 (parallel with L3a) | L2 merged | Mac | 1.5 |
| L4 `p12-live` | live flags, recipe keys, protocol 5 | 80 | 4 | L3a, L3b merged | Mac | 1.0 |
| E `p12-e2e` | E2E checks 9-11 | 50 | 4 (parallel with L4) | L3a, L3b merged | Mac, then PC in D3 | 0.5 |
| R | as-built review | - | 5 | all | Mac, read-only (opus) | 1.0 |
| F `p12-fix` | R's blockers | 80 | 6 | R | Mac | 1.0 |

What runs in parallel, so that no two lanes share a hunk:
- Wave 1: S1 + S2 + S3. Each is in its own scratch worktree, and the Mac lock serializes their emulator runs.
- Wave 2: L1 (crop, frame, run, input, api screens) + L2 (mic.c, env.c, api feed and info, Makefile) + L5 (input.c
  query and mask). L5 and L1 both touch `input.c` but in different functions (`:15`/`:107-118` against
  `:148`/`:220`). L5 merges last.
- Wave 3: L3a + L3b (one-line joins, D5).
- Wave 4: L4 + E (live files against `tests/p11_e2e.py`).

The PC gets every lane's code through deploy steps only.

Usable early: after wave 3 and D2, a batch user on either machine has `stereo=` and `mic=`.

### Deploy steps (main loop, from merged main)

- D1, after L0: `make testapp`, then copy `build/testapp.3dsx` and its ELF into the spike worktrees and the PC lane
  folder. Tests that need a new hook skip with "test app without phase 12 hooks" when the hook's row is absent, so
  CI (which fetches the released app) stays green.
- D2, after L1 and L2 (ABI 9), on the PC as `docs/briefs/p11-d4-final.md` steps 1-3:
  - Build the DLL from main with llvm-mingw. Run `make check && make && make test-version && make test-host`
    (`test_mic` included, and `0 failed`).
  - Layout gate: `check_layout` passes and reports ABI 9 with its new row count. Copy the DLL to a NEW folder under
    `D:\lazpy\live\host\<sha>\` and record its sha256.
  - Run the L1, L2 and L3 emulator tests with `LAZ_REQUIRE_EMULATOR=1`, plus the deferred timing gates (the factor-2
    frame cost).
- D3, after F: everything in D2, plus the FULL PC suite, `tests/p11_e2e.py --out runs/p12-e2e/pc`, and on the Mac
  the full suite and E2E at load < 10. Then restage the PC live install (`tools/win/stage_live.py`, the
  `p10-pc-stage` sub-folder) and tell the requester the DLL hash, ABI 9 and protocol 5.

### L0 `p12-app`: test-app hooks

Anchors: `testapp/source/control.c:79-86` (keys `cheatword`, `kbd`, `motion` as patterns); `main.c:185-200`
(`draw_frame_2d`, `GFX_LEFT` only), `:217-226` (per-frame hooks), `:285-288` (exit); libctru `apt.h:170-176`,
`mic.h:19-22`, `:65` (in `/opt/devkitpro/libctru/include/3ds/services/`).

Commits: (1) key `stereo`: `gfxSet3D(true)`, the same markers in both eyes, the right eye's background another
colour, `draw_frame_2d` also to `GFX_TOP, GFX_RIGHT`; (2) key `mic`: `MICU_Init` with a 0x30000 buffer,
`MICU_StartSampling(PCM16_SIGNED, 32730, 0, size - 4, true)`, log `mic f= off= first= last= n=` every 10 frames,
stop and `micExit` at exit; (3) key `home`: `aptSetHomeAllowed(false)`, log `home f=` when
`aptCheckHomePressRejected()`; (4) `tests/testapp_log.py` parsers with a fast test on canned lines.

REDs: the right eye drawn in the left colour (the S2 check script's unit test on a canned PNG pair fails); the `mic`
row prints the offset as `n` (the parser's range check fails). Gate: `make testapp`; `test_p11_golden.py` passes
with the new app and no new keys; one boot per key logs its rows (`mic` shows `n=0` under the default
`citra_input_type=none`; `home` logs nothing).

### L1 `p12-stereo-host`: crop mode, right eye, ABI 9

Anchors: `host/crop.c:9-30`; `azh_pure.h:17-20`; `frame.c:44-53`, `:151-161`; `run.c:194-213`, `:232`;
`api.c:523-527` (option read pattern), `:544-545`; `input.c:15`, `:107-118`; `azhost.h:9`, `:23`;
`azhost_main.c:335`, `:353`; `tests/host/test_rawcopy.c`, `test_touch.c`.

Commits: (1) pure crop with the mode and the right rect from S2's measured numbers, host tests for both factors and
modes; (2) mode read at boot, `side-by-side`/`cardboard` refused, `AZH_SCREEN_RIGHT`/`ALL`, right PNG, raw right
into the top slot; (3) touch pointer per mode at factor 2, or touch refused under stereo factor 1 (D3); (4) ABI 9,
exports, `test_abi9.c`, HOST-API.md.

REDs: the crop ignores the mode (the stereo top shot carries the right colour); the right rect off by one pixel
(corner-marker test); `side-by-side` accepted (refusal test); touch keeps factor-1 constants (S2's 5-point test).
Gate: with `stereo=1` the top shot has only the left colour and the right shot only the right colour, markers at
the rect corners; the bottom shot equals a non-stereo bottom (factor 2) or S2's half-size reference (factor 1); a
default run is unchanged (golden); RIGHT without stereo is `AZH_E_ARG`.

### L2 `p12-mic-host`: the interface, pacing and the feed

Anchors: `host/env.c:216-234`; thread rule `host/run.c:17-20`; frame tick `run.c:157` (`abs_frames++`); `api.c`
(open, boot); `Makefile:56`, `:125`; `vendor/libretro.h:2533`, `:8899-8901`, `:8918-9047`; core
`src/audio_core/libretro_input.cpp:46-111`, `:155-229`; `src/citra_libretro/citra_libretro.cpp:252-256`.

Commits: (1) pure `host/mic.c` (buffer, cursor, reduced int64 `due(n)`, read = min(num, due - delivered) padded
with silence, reset on state true), in `TEST_SRC` and `WIN_TEST_SRC`, with `tests/host/test_mic.c`; (2) callbacks
and the env answer only when fed before boot, the frame tick, resets on boot, reset and state load; (3)
`azh_mic_feed`/`azh_mic_info` in ABI 9, `azhost run --mic RAW`, HOST-API.md.

REDs: `due` as `n * 48000 * 4481136` overflows int64 at n = 1e8; the cursor not reset on `set_mic_state(true)` (the
second session starts mid-file); the interface answered without a feed (golden fails); `read_mic` paced by wall time
(two runs differ). Gate: a ramp file with app `mic=1` gives S3's slope at about 87 samples per frame with no gaps;
two runs identical; a state load restarts at sample 0; a default run unchanged; `make check` clean (`O_BINARY`).

### L3a `p12-stereo-py` and L3b `p12-mic-py`

L3a. Anchors: `emulator.py:32` (`MOTION_OPTION` pattern), `:242-246`, `:349-366`, `:688-713`; `_abi.py:38-40`, `:53`;
`_worker.py:165-168`; `_cli.py:484-515`. Work: `stereo=` (a clash with `options=` is an `ArgumentError`), 3-path
`shot`, `right_eye()`, `run --stereo`, touch refused at factor 1; fakes first; USING 9. REDs: `shot` returns 2 paths
under stereo; `right_eye()` skips the RIGHT shot (shows the left colour).

L3b. Anchors: `_wav.py` (writer only: `wav_bytes :27`, `write_wav :35`), `emulator.py:242-246`, `_host.py:14-33`,
`_worker.py:165-168`, `_cli.py:503`. Work: `read_wav_48k_mono` (tests on generated WAVs: 8/16-bit, mono/stereo,
22050/44100/48000 Hz, over-cap refused), `mic=`, `set_mic`, `mic_info`, ops `mic_feed`/`mic_info`, `run --mic`;
USING 12c. REDs: stereo taken from the left channel only; the resample drops the last sample; 64 MiB + 1 accepted.

Gates (both): fast suite green on fakes; emulator tests under the Mac lock: the right-eye colour check, and a 1 kHz
WAV whose guest rows show the period slowed by S3's factor.

### L4 `p12-live` and E `p12-e2e`

L4. Anchors: `live.py:1063-1065`; `_live_holder.py:502`, `:520`; `_live_recipe.py:75-100` (`--motion` at `:90` as
the pattern); `_live_proto.py:17`. Work: `--stereo`, `--mic FILE` (copied into the session like `--cheats`), key
`right` in shot replies, `mic=` in status, recipe keys and replay, protocol 5. REDs: replay drops `--mic`; a protocol
4 holder is not told to restart. Gate: the live recipe test with both flags replays to the same right-shot hash and
the same guest `mic` rows.

E (`tests/p11_e2e.py`). Add check 9 "right eye" (colours, corners, bottom unchanged), check 10 "mic" (ramp rows, two
runs equal), check 11 "home" only if L5 ran; `--phase 12` (default out `runs/p12-e2e/<machine>`), `--only N,...`,
and a docstring and `--help` that stop saying "eight". RED: check 10 comparing one run with itself must fail on a
planted second-run difference.

### L5 `p12-home` (only if S1 passes)

D2's route: `AZH_BTN_HOME` and the mask (`host/azhost.h:54`, `_abi.py:77`); `input.c:148`, `:220`; `Buttons.HOME`
(`python/libazahar/inputs.py:20-36`); the 2-frame press; the swap-mode option; shots on held frames refused or
skipped; script and step key `HOME`. REDs: a 1-frame press is missed; a shot on a held frame is accepted. Gate: app
`home=1` logs `home f=` for each press. Shots on non-held frames are unchanged.

## 7. End-to-end proof

`python3 -I tests/p11_e2e.py --phase 12 --out runs/p12-e2e/<mac|pc>` prints `E2E: k/10 PASS` (or 11). Checks 1-8 are
phase 11's (regressions). Check 9 boots `stereo=True` and compares the three shots against the S2-derived
expectations. Check 10 boots `mic=` with a generated ramp WAV twice and compares the guest rows and the slope. The
output folder gets its storage row in the commit that creates it.

## 8. Staging

0. Phase 11 closed (laz-1100). The main loop opens laz-1200 and moves 1108, 1113 and 1114 to `1-in-progress/` as
   their spikes start.
1. L0, then D1.
2. S1, S2 and S3 in parallel. The main loop freezes D2-D4 from the reports, writes each verdict into the item's
   Evidence, and parks the items that fail with their reasons.
3. L1, L2 (and L5), then merge, then D2 on the PC.
4. L3a and L3b, then merge.
5. L4 and E, then merge.
6. R (opus), F, D3, and close.

## 9. Risks

| Risk | Caught by |
|---|---|
| R1. The rect prediction is wrong | S2 measures it; L1 uses only measured rects; the corner-marker gate |
| R2. Stereo silently changes default shots | the crop mode, refusing unknown modes, the golden gate |
| R3. Mic callbacks run off the run thread | S3 point 1; a mutex in `mic.c` |
| R4. The mic stream does not repeat | pacing by frames only; L2's two-run gate; E2E check 10 |
| R5. Factor 2 is too slow on loaded machines | PC wall times in D2; factor 1 fallback (S2 rule) |
| R6. Windows paths and `O_BINARY` for the raw file | `check-obinary.sh`; the D2 PC tests |
| R7. Parked HOME looks like a missing feature | USING section 4 row says why, with the citation |
| R8. A WAV over the cap or in a bad format | `ArgumentError` naming the limit; L3b's planted RED |

## 10. Open questions

- Q1 (Guy). If S3 confirms the 128-sample cap, should phase 13 add the one-line core change that reads the emulated
  time's due count per frame (`libretro_input.cpp:72`, `:228-229`)? Proposed: yes. It joins the one phase 13 core
  revision at no extra rebuild, and the host pacing in D4 already matches it.
- Q2 (Guy). If S1 parks HOME, does any user need it? Proposed: file the phase 13 candidate (an option-gated patch
  that sends `HomeButtonSingle` to the application when no Home Menu is registered, `applet_manager.cpp:1748`), but
  build it only on a request.
- Q3. Stereo at factor 2 changes the frame for every screen (800x960). Should `stereo=True` without S2's exactness
  fall back to factor 1 silently? Proposed: no. The two are explicit choices, `stereo=True` (S2's pick) and
  `stereo="half"`/`"full"`.
- Q4. Should `screens()` grow a third array under stereo? Proposed: no; `right_eye()` keeps the map layout.

## 11. Left ready for phase 13 (core wave: 1111, 1112, 1115)

- One core revision gets the parked candidates the spikes justify, filed by the main loop as phase 13 steps:
  - the mic read size (Q1);
  - HOME notify (Q2), only on a request;
  - a `mono_render_option` option, only if S2 parked 1113.
  They join 1111, 1112 and 1115 so the rebuild, the state check and the release audit are paid once.
- ABI 9 and protocol 5 are settled. Phase 13 starts at ABI 10 and protocol 6.
- At phase 12 close the main loop records `tests/data/p12-golden.json` (default run, phase 12 host and app). Phase
  13's core patches must match it (phase 11 exit gate 4 pattern).
- `tests/p11_e2e.py` takes `--phase` and `--only`, so phase 13 adds its checks without a new script.
- The test app's `home` hook stays, ready for a HOME patch. Phase 13's register and breakpoint hooks follow the same
  opt-in key pattern.

## 12. Hours

The agent lanes total about 13.5 h (table in section 6, L5 included). The main loop adds about 4 h for merges,
D1-D3, item moves and briefs. Without HOME it is about 12.5 h. This fits the remaining full-finish estimate in the
handoff.

## 13. Where the claims were checked

Read for this plan (2026-12-15): every host, Python, test and test-app anchor above, and every core file cited, in
the patched tree: `citra_libretro.cpp`, `core_settings.cpp`, `libretro_window.cpp`, `emu_window.cpp`,
`framebuffer_layout.cpp`, `renderer_vulkan.cpp`, `libretro_input.cpp`, `mic_u.cpp`, `applet_manager.cpp`,
`core_timing.h`, `settings.h`; libctru `apt.h`, `mic.h`.

Stale anchors in the item files, corrected here: 1108's `host/input.c:174` is now `:148` and `:220`; 1114's
`host/env.c:229` is now `:232`; 1113's `core_settings.cpp:534-557, :1023-1035` are stock-tree lines (patched tree
`:543-566`, `:1133-1145`).

Not verified, measured by a spike instead: the side-by-side rects and factor-2 exactness (S2); which thread calls
the mic callbacks (S3); `aptCheckHomePressRejected` under HLE (S1); the right-eye texture for a 2D app with
`gfxSet3D` (S2; `renderer_vulkan.cpp:265-274` suggests the core uses the guest's right address). The input-type
option lines (`core_settings.cpp` around 278-281) come from a grep, not a full read.
