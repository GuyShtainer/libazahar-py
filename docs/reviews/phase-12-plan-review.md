# libazahar-py phase 12 plan review (laz-1200, plan Rev 0)

Reviewer: fresh opus, read-only. Plan `docs/plans/phase-12.md` at main ce3d67d. No tracked file edited, no emulator
run. Checked every host/Python/test-app anchor against main, and the core claims against the patched tree
`dl/azahar-src/build-src/azahar-unified-source-2126.2/src/` (written `src/`), plus libctru headers in
`/opt/devkitpro/libctru/include/3ds/`.

## Verdict: APPROVE WITH CHANGES

The shape is right: spikes before lanes, the core stays put, the crop gets a mode, the mic is paced by frames. Most
anchors hold, and the core reading is mostly accurate: the sbs-full layout math, the HOME gate, the 128-sample read,
and the 802.257 due constant (exact in int64 to n = 1e8) all check out. But one core fact the plan missed breaks D3.
Touch under side-by-side-full is broken in the core at both factors, so S2's touch test can pass with a wrong result,
and the factor-choice rule then picks the half-size mode, where the plan's own API cannot work. Ten majors follow.
They are all plan-text fixes: no new spike, no new lane. Rev 1 must fix B1 and M1-M10 before the L0 brief is written.
The one-review-loop rule needs no second review if rev 1 takes the fixes below as written.

## Findings

### B1 BLOCKER: touch under stereo is broken in the core at every factor; D3's touch route and S2's rule rest on it
`src/citra_libretro/input/mouse_tracker.cpp:67-80`: the libretro touch path (`UpdateTouch`,
`src/citra_libretro/emu_window/libretro_window.cpp:213-231`, calls `tracker->Update` and then `GetPressedPosition`)
has its own `IsWithinTouchscreen`. That function treats `SideBySideFull` like `SideBySide`: it accepts x only in
`[bottom.left/2, bottom.right/2)`. Factor 2 gives a half layout of 400 with bottom at x 40..360, so the accepted range
is frame x 20..180, which is touch x 0..139 only. Factor 1 has the same 140 cutoff. Outside that range
`mouse_tracker.cpp:178-187` leaves x and y at their last values while `state` stays pressed, so the guest gets a
touch at a stale position, not a dropped touch. `EmuWindow::IsWithinTouchscreen` (`src/core/frontend/emu_window.cpp:89-110`)
handles SideBySideFull correctly, but it runs only after the tracker has already filtered.
Consequences:
- S2 point (5) "5 points read back" passes if all five points have x < 140, which is a wrong pass.
- D3 claims touch works at factor 2 with a host mapping (`host/input.c:15`, `:107-118`). No host mapping can work.
- S2's rule "factor 2 exact (4) and touch right (5): D3 takes factor 2, otherwise factor 1" then picks factor 1 for a
  reason unrelated to the image, and factor 1 breaks the raw API (M2).
Fix:
- Under stereo, Python refuses touch at every factor with an `ArgumentError` that cites `mouse_tracker.cpp:74-80`.
- Drop the `input.c` touch-mode work from L1 (commit 3, and the `input.c:15`/`:107-118` anchors). That also removes
  the L1/L5 `input.c` overlap.
- S2 point (5) becomes a confirmation run: points at x = 0, 139, 140, 200, 319 must show the stale position for
  x >= 140.
- Take touch out of the factor rule.
- File a one-line phase 13 core candidate: `SideBySideFull` takes the full-width branch in `mouse_tracker.cpp`.

### M1 MAJOR: plan section 2 D3 (line 87-89), the render_3d refusal is a deny-list and misses three modes
The core accepts `off`, `side-by-side`, `side-by-side-full`, `anaglyph`, `interlaced`, `reverse-interlaced` and
`cardboard` (`src/citra_libretro/core_settings.cpp:543-566`, parsed at `:1113-1127`; unknown strings fall back to
Off). Anaglyph and both interlaced modes keep the 400f x 480f frame and change its pixels. The crop then cuts merged
or interleaved eyes with no error: exactly the silent failure R2 is meant to stop.
Fix: use an allow-list. Absent or `off` gives `default`, `side-by-side-full` gives `sbs_full`, and any other value
is `AZH_E_ARG` naming the two allowed values. Add a planted RED: `anaglyph` is accepted.

### M2 MAJOR: D3 and section 3, the factor-1 stereo path contradicts the raw API (`right_eye()`, `screens()`)
At factor 1 each eye is 200x120 and the bottom screen is 160x120. D3 changes the raw check at `host/run.c:194` to "the
crop's top rect is 400x240", so a raw shot is refused at factor 1. That takes out `screens()` (`emulator.py:688-706`),
`images.screen_hash`, and the plan's own `right_eye()`, which section 3 says returns `(240, 400, 4)`. The plan never
says what these calls do at factor 1, and Q3 then proposes keeping both modes.
Fix: ship one stereo mode, factor 2 (see the Q3 answer). If S2 shows that factor 2's left eye of the CPU-drawn 2D
app is not pixel-exact to the factor-1 default top shot, park 1113 instead of shipping a half-size preview. If Guy
still wants factor 1, rev 1 must state that factor 1 gives PNG only and that `screens()`/`right_eye()` raise
`ArgumentError`, with tests.

### M3 MAJOR: plan section 6 L0 (line 261-263 and 267-270), the stereo hook draws only 2D; S2's "3d mode" runs measure nothing
L0 commit (1) adds `GFX_RIGHT` only to `draw_frame_2d` (`testapp/source/main.c:187-207`). The 3D scene draws to
`C2D_CreateScreenTarget(GFX_TOP, GFX_LEFT)` only (`testapp/source/scene3d.c:66`). Under `gfxSet3D(true)` with nothing
written to the right buffer, the right eye shows stale memory. So S2's "2D and 3d modes" runs say nothing about 3D.
That leaves D3's claim that GPU 3D at factor 2 "will not match a 1x render" untested, and leaves the rule-7 cost
number taken on an idle 2D app (see m9).
Fix: L0 adds a second target, `C2D_CreateScreenTarget(GFX_TOP, GFX_RIGHT)`, cleared to the right-eye colour when
`stereo=1`. Otherwise drop 3d mode from S2 and say that 3D stereo is unmeasured.

### M4 MAJOR: plan section 6 L0 (line 262-263), wrong libctru mic calls; one compiles and hits UNREACHABLE in the core
- `MICU_Init` does not exist. The call is `micInit(u8 *buffer, u32 size)` (`services/mic.h:30`), and the buffer must
  be 0x1000-aligned (`memalign(0x1000, 0x30000)`).
- `MICU_StartSampling(PCM16_SIGNED, 32730, ...)` passes the integer 32730 where the enum `MICU_SAMPLE_RATE_32730`
  (value 0, `mic.h:19`) belongs. It compiles, and the core's `GetSampleRateInHz` then reaches `UNREACHABLE()`
  (`src/core/hle/service/mic/mic_u.cpp:50-62`).
- The encoding is `MICU_ENCODING_PCM16_SIGNED`.
A sonnet builder will copy these lines literally.
Fix: write the exact calls in L0:
`micInit(buf, 0x30000)`, `MICU_StartSampling(MICU_ENCODING_PCM16_SIGNED, MICU_SAMPLE_RATE_32730, 0, micGetSampleDataSize(), true)`,
`micGetLastSampleOffset()` for `off=`, and `micExit()` plus `free` at exit.

### M5 MAJOR: plan section 6 L2 (line 300-302), the planted fault "read_mic paced by wall time (two runs differ)" cannot turn red
Under the core's 128-sample read (`src/audio_core/libretro_input.cpp:72`, `:232-233`), `due - delivered` grows about
674 samples per frame. So `min(num, due - delivered)` always returns 128, and D4's pacing never binds. A wall-time
pacer also returns 128 every frame unless the emulator runs more than 6.3x slower than real time. A headless test app
runs faster than real time, so both runs stay identical and the RED survives. With the current core, no integration
test can exercise the pacing at all.
Fix: make the pacing REDs pure unit tests in `tests/host/test_mic.c`:
- `read(2000)` after n frames returns exactly `due(n) - delivered`, with an injected frame count;
- a wall-clock pacer, planted, fails a test that advances frames and not time;
- `due` overflow at n = 1e8.
State in D4 that the pacing is dormant until the phase 13 read-size patch (Q1). Its integration test belongs to that
patch.

### M6 MAJOR: plan section 6 common rules (line 209-210), the load-skip pattern that hid phase 11's 4 MB/cycle leak is copied unchanged
"Timing and RSS gates only below load 10 or on the PC" is the rule that let `test_raw_cycles_do_not_leak` skip from
e608d66 to the phase end (`docs/briefs/p11-rawleak.md`; learn note "a skip is not a pass"). Phase 12 adds new memory
owners:
- a mic buffer of up to 64 MiB, replaced on every `set_mic`, feed and reset;
- frame buffers 4x larger at factor 2 (`azh_g.sw` realloc, `host/frame.c:58-60`);
- the right-eye PNG and raw paths.
The plan has no leak gate for any of them.
Fix:
- (a) Leak checks for the new code are deterministic and never load-gated. Either the host exposes the mic's live
  bytes in `azh_mic_info` or a test hook, and `test_mic.c` asserts 0 after 100 feed/replace/close cycles, or a fake
  allocator counts. Add a planted RED: `set_mic` leaks the old buffer.
- (b) Every gate report lists the skipped tests by name. Exit gate 3 adds "no test skipped for load", or else the
  skipped ones run alone at load < 10 or on the PC before close.
- (c) Python's `set_mic` x100 RSS test runs in D2 on the PC (no load average there, `test_raw_state_live.py:74`).

### M7 MAJOR: plan section 6 deploy D1 (line 241-243), "skip when the hook's row is absent" hides regressions
If a host change stops the guest from logging `mic` rows (a crash before the row, or the interface answered wrongly),
the test skips as if the test app were old. The stereo hook logs no row, so its absence test is undefined anyway.
Fix: L0 adds the hook list to the start line (`start ... hooks=stereo,mic`). Tests skip only when the start line
lacks the hook name, and under `LAZ_REQUIRE_EMULATOR=1` that skip is a failure. CI keeps its skip because the start
line of the released app has no `hooks=`.

### M8 MAJOR: exit gate 4 (plan line 42-44), the golden will probably break when L0 lands; the plan has no rule for it
`tests/python/test_p11_golden.py:32-34`: "the guest tick field s= depends on the test app's own code (L3a's hook
checks shift it by a few ticks), so the baseline pairs the old host with the new app". L0 adds three more per-frame
`if (g_ctl.x)` checks, which very likely shift `s=` in every line of `tests/data/p11-golden.json`. Gate 4 as written
("still matches ... with the new test app") then fails for a reason unrelated to the host.
Fix: L0's gate re-records the golden. Use the phase 11 host and the new app (D1), compare it with the old JSON field
by field so that only `s=` may differ, and commit that difference with its reason. Every later lane compares against
the re-recorded file. Section 11's `p12-golden.json` follows the same rule.

### M9 MAJOR: plan section 6 deploy D2 (line 249-250) and section 8 staging 3-4, D2 runs tests that do not exist yet
D2 comes after L1 and L2 (staging 3), but runs "the L1, L2 and L3 emulator tests". L3a and L3b merge in staging 4.
As written, the PC first runs the Python stereo and mic code (`_wav.py` on Python 3.10, Windows paths, the raw
`mic.raw` handoff) in D3's full suite, at phase close.
Fix: D2 runs only `make test-host` (including `test_mic`), `check_layout`, and the host-level emulator checks
(`azhost run --mic RAW`, `--opt citra_render_3d=side-by-side-full`). Add D2b after wave 3 on the PC: the L3a and L3b
emulator tests plus the `set_mic` RSS loop (M6c). Then the PC's Python code is tested before L4 and E build on it.

### M10 MAJOR: plan section 5 S1 and Q2, the spike is already decided by the code; and the "only on a request" parking conflicts with the phase ask
`src/core/hle/service/apt/applet_manager.cpp:1742-1748` sends `HomeButtonSingle` only when the Home Menu slot is
registered, and its comment says the gate is deliberate. A directly booted app never registers it, and
`EnsureHomeMenuLoaded` (`:1609-1628`) needs the NAND title. S1 would spend about 40 calls and a lock slot proving
this. The `home` hook also adds a per-frame branch, which feeds M8.
Separately, the 1200 item says Guy asked 21:0x for a "true 100%" finish, so parking HOME "only on a request" (Q2,
section 11) contradicts the phase's own goal.
Fix:
- Park 1108 now by desk check: put the citation in its notes and drop S1, L5 and the `home` hook (saves about 1.5 h
  of agent time and one golden risk).
- File HOME as a real phase 13 core step: an option-gated patch that sends `HomeButtonSingle` to the app when no
  Home Menu is registered. Its risk: an app that allows HOME will then try to jump home and fail at
  `EnsureHomeMenuLoaded`, so the patch must also refuse the jump cleanly.
- Ask Guy only if he wants HOME dropped instead.

### m1 MINOR: stale or off anchors
- `host/azhost.h:9`: the ABI line is `:10` (D5, L1).
- `libretro_input.cpp:228-229` (the read): it is `:232-233`.
- `:212-215` (warm-up): it is `:221-224`.
- `:168` (`set_mic_state(true)`): it is `:170`.
- `testapp/source/main.c:185-200`: `draw_frame_2d` is at `:187-207`.
- `:217-226` (hooks): `run_hooks` is at `:220-233`.
- L1 misses `host/api.c:608`, the `azh_shot` screens check that `emu.shot()` goes through. Today only `:544-545` is
  listed.
- `host/api.c:174-176` (the layout table's `const.AZH_SCREEN_*` rows) also needs `RIGHT` and `ALL`.
- The `AZH_FMT_RAW` comment "factor 1 only" at `azhost.h:24` changes.

### m2 MINOR: plan section 4, file ownership has gaps where parallel lanes collide
- `host/api.c` belongs to both L1 (screens checks, layout rows) and L2 (feed, info, boot and reset hooks), but the
  "shared" line leaves it out.
- `tests/host/test_main.c` and `test_main.h` (each new test is registered by hand, `:34-45`) and
  `docs/HOST-API.md` are edited by L1 and L2 at once.
- `test_abi9.c` in L1 cannot check L2's exports. The main loop should write the export checks after both merge.
- `python/libazahar/results.py` (`Shot` needs `right: Optional[Path] = None` at the end) has no owner.
- `testapp/source/record.c`, `record.h` and `control.h` (new row formats and control fields) are not listed for L0.
Fix: add these to the join list in D5 or name the owner.

### m3 MINOR: L0's RED "the S2 check script's unit test on a canned PNG pair" uses a script that S2 writes later
L0 runs before S2. Fix: L0 writes the eye-colour and corner check itself (in `tests/testapp_log.py` or
`tests/stereo_check.py`), and S2 and L1 reuse it.

### m4 MINOR: D2's 2-frame HOME press (plan line 77-78) is wrong, and so is the L5 RED "a 1-frame press is missed"
The poll runs every 16666 us of emulated time, which is shorter than one 16713 us frame, so every frame contains at
least one poll and a 1-frame press is seen. Moot if M10 is taken; otherwise use a 1-frame press and drop that RED.

### m5 MINOR: L3b WAV reader
- Python 3.10 (the PC) `wave` refuses `WAVE_FORMAT_EXTENSIBLE` (0xFFFE), which many tools write; 3.12 accepts it.
  So the same file works on one machine and fails on the other. Parse the RIFF and fmt chunks with `struct` (EXTENSIBLE
  with the PCM subformat accepted), or refuse EXTENSIBLE on every version.
- Add the REDs "8-bit read as signed" (8-bit WAV is unsigned) and "24-bit accepted" (refuse with a clear message).
- The 64 MiB cap is about 73 minutes of emulated mic at 128 samples per frame. Each pool worker holds it in host
  memory, and pure-Python resampling of 33M samples without numpy takes minutes. Use 8 MiB (87 s of audio), refuse
  above it, and resample with `array` in blocks.
- Do not use `audioop` (removed in 3.13).

### m6 MINOR: core mic behaviours D4 must state and S3 must tolerate
- The guest's `AdjustSampling` calls `StopSampling` then `StartSampling` (`libretro_input.cpp:199-209`), which calls
  `set_mic_state(true)`, so the cursor restarts mid-session. Document it.
- `Read()` resamples each popped chunk on its own and truncates (`:257-274`): about 0.3 of a sample is lost per
  chunk, the step at chunk joins differs from 1.47, and at the ramp's wrap (32767 to 0) the interpolation gives
  mid-range values. S3 (3) and L2's "no gaps" gate must check steps within a chunk and handle the wrap (or use a ramp
  that never wraps within a run, for example `i mod 32768` with checks on differences mod 32768).
- The reset on load must cover raw-state loads too (`azh_state_mem_load`): the core re-creates the mic on any load
  (`mic_u.cpp:415-421`).
- Make `close_mic` idempotent and log a second concurrent `open_mic` (`CreateMic` replaces the object, `mic_u.cpp:372-385`).
- Make S3's pass rule include point (3), the order and slope, so that corrupted samples cannot pass "read_mic called".

### m7 MINOR: `emu.set_mic(path)` on an instance booted without `mic=` is unspecified
The interface was refused at `CreateMic`, so a swap can do nothing. Fix: `ArgumentError` "boot with mic= to swap
feeds". `set_mic(None)` with a feed set gives silence.

### m8 MINOR: the raw right eye in the map's top slot
`screens()` returns read-only views of the map (`emulator.py:688-706`), so a later `right_eye()` silently turns the
held "top" array into the right eye. Nothing in the map tells a reader which eye the slot holds.
Fix: `right_eye()` returns a copy. Refuse RAW with `RIGHT` together with `TOP` or `BOTTOM` (`AZH_E_ARG`). Optionally
add an eye flag in `map.dims`.

### m9 MINOR: S2 point (6), the cost measure
On the 2D test app it is an idle-scene number (rules.md rule 7). On a Mac near load 90 the load rule skips it, so the
"factor 2 above 3x" rule cannot be decided.
Fix: measure on the stereo 3d scene (after M3), interleave the two factors (ABAB, 3 each) under one lock, record the
load, and repeat on the PC in D2. Also record RSS per instance at factor 2, so USING can give the pool cap (rule 5).

### m10 MINOR: the item files' `parent: laz-1100`
1108, 1113 and 1114 still say `laz-1100`, and phase 12 hours book through laz-1200's `hours: phase-12`. Set the
parent to `laz-1200` in the same commit that moves each item.

### m11 MINOR: anchors predate the two running phase 11 lanes
The raw-state leak lane may touch `host/state.c`, `host/run.c` or `emulator.py`. Fix: the main loop re-verifies the
host and Python anchors after those merges, before writing each lane brief, as phase 11's briefs did.

### m12 MINOR: E2E count and exit gates when an item parks
"E2E: k/10 (or 11)" and exit gate 1's "live flag" assume both items ship. Fix: the check count equals phase 11's
checks plus those of the shipped items. A parked item drops its check, its live flag and its protocol key. If both
1113 and 1114 park, there is no ABI 9 or protocol 5 bump at all.

### m13 MINOR: `run(..., screens="all")` (section 3) is a new `run` kwarg missing from L3a's work list
`emulator.py:443-448` has no `screens` parameter today. Add it to L3a with `Shot.right` (m2), or drop it and have
stereo add `right` to every batch shot automatically.

### m14 MINOR: L1 gate "the bottom shot equals a non-stereo bottom (factor 2)" is ambiguous
Name the reference: the factor-1 non-stereo bottom for the CPU-drawn 2D app. State that GPU-drawn content is not
compared.

### m15 MINOR: cost
The arithmetic is right (13.5 agent h; 12.5 without HOME). For reference, phase 11 has booked 12.1 h in
`docs/hours.tsv` so far against 25.5 planned, so this estimate is more likely high than low. With M10 taken (no S1,
no L5, no hook) phase 12 is about 12 agent h plus 4 main-loop h. Scope versus value: no user asked for the right eye
or the mic, but the 1200 item records Guy's "true 100%" request, so keeping 1113 and 1114 is justified. Protocol 5
does make the PC live user (3DP) restart its sessions for features it does not use: tell it before D3, as the plan
says.

## Open questions

- Q1 (mic read size in phase 13): yes, but only if 1114 ships in phase 12, and only in our core. The patch sizes
  `read_buffer` at 1024 or more, and the host's D4 pacing then returns `due - delivered` (802 or 803 per frame). The
  same patch brings the first integration test of the pacing (M5). Put the `mouse_tracker` SideBySideFull touch fix
  (B1) into the same core revision.
- Q2 (HOME): skip S1 and park 1108 now by desk check (M10). Because Guy asked for a true 100%, file the option-gated
  `HomeButtonSingle` patch as a phase 13 core step, not "only on a request", with the jump-home refusal noted. Ask
  Guy one question only if he would rather drop HOME.
- Q3 (stereo modes): no silent fallback, and no `"half"`/`"full"` strings either. `stereo=True` means
  side-by-side-full at resolution factor 2, the only mode, with touch refused (B1). If S2 shows factor 2 is not
  pixel-exact for CPU-drawn 2D, park 1113 instead of shipping half-size eyes (M2).
- Q4 (third array in `screens()`): agree, no. `right_eye()` stays separate and returns a copy (m8). USING says that
  under stereo `screens()`'s top is the left eye at native size.

Note for the main loop: rules.md rule 10 wants a storage row for this file (`/tmp/libazahar-py-phase-12-review.md`).
