# Phase 25 plan, rev 1: adversarial review (laz-2500, 2026-12-24)

**Verdict: go with changes.** Four blockers, all fixable in the plan text. Reading only: no build, no emulator, no test was run.
`P:n` = `docs/plans/phase-25.md` line n. `AZ` as in the plan. `apt.c` = libctru `source/services/apt.c`. Python tests are those of branch `p20`.
**[C]** = read in the source by this review, **[I]** = concluded, not run.

## BLOCKER

**B1. The export wildcard breaks every build script and gate, and the plan finds out last (P:19, P:99, P:129, P:183).**
- `tools/build-core-win64.sh:181-182` and `tools/pc/devcore-win64.sh:74` turn `libretro.osx.def` into a Windows `.def` line by line. `_lazpy_*` becomes the literal name `lazpy_*`; a `.def` takes names, not patterns [I]. The release script also stops unless it counts exactly 21 `lazpy_` lines [C].
- `tools/build-core-linux.sh:272-276` refuses anything but 21 `lazpy_` exports, so "the Linux recipe gets only the version bump" is wrong [C].
- `tests/gate_f2.py:268-272` and `tools/release_check.py:73-77, :310-315` hold the exact name list. On the Mac the wildcard would also export `lazpy_home_on` (`AZ/core/hle/service/apt/applet_manager.cpp:28`) and `lazpy_exact_inputs_flag`, which that list does not have [C].
- K0 tests only the Mac, and the PC build is the last step, so the Windows failure shows after both release builds are planned.

*Change:* no wildcard. New file `core/EXPORTS`, one `part name` per line. The join writes the `.def` lines of patch 0026 from it, and the three build scripts, `devcore-win64.sh`, `gate_f2.py` and `release_check.py` take names and count from it. Leaving a part out = delete its patch and its lines there. Add these files to lane A (P:117). K0's fault becomes "one name missing from `core/EXPORTS`". Add a **PC dev build right after the join**, before lane I (P:129-130). Correct the Linux sentence.

**B2. The depth image cannot be made from the registers (P:26, P:88, P:101).**
`lazpy_gpu_regs` between two frames shows the state of the last draw. That is usually the bottom screen or a 2D pass, not the 3D scene, so its depth address is the wrong one or none. Phase 26 promises `emu.gpu.depth_image()` and would need a second rebuild.

*Change:* patch 0030 also lists render targets. Hook `RasterizerCache::GetFramebufferSurfaces` (`AZ/video_core/rasterizer_cache/rasterizer_cache.h`), which already works out colour and depth address, size and format for each draw; same null test, same list, only the buffers the draw uses. The row's `kind` is 2D, cube face, shadow, colour target or depth target. P:88 reads: "depth picture: the depth-target rows of `lazpy_tex_list` + `lazpy_read_phys`". L5 also expects one depth row with the 3D scene's size. 0033 is then not needed by phase 26.

**B3. The voice row is undefined and too small, and "may grow without a rebuild" is false (P:39, P:46, P:101).**
"24 words, fields of `Source::state`" names no field [C]. To show a voice: enabled, sync count, format, mono/stereo, looping, 12 gains, rate, interpolation, sample number, buffer address, buffer length, buffer id, queue length: about 24 words. To decode its sample as well: 16 ADPCM coefficients (8 words), which are in the state (`AZ/audio_core/hle/source.h`, `adpcm_coeffs`) and nowhere else a viewer can reach [C]. New words must be filled by the core, so a longer row does need a new core.

*Change:* put the column list in the plan, 40 words, spare ones zero, the ADPCM start values (`adpcm_ps`, `adpcm_yn`) included if they are kept for the current buffer. Do the same for the texture row (P:67 is nearly there: say which word is which). Replace the sentence in P:39 with: "`row_words` lets an old host read a newer core's longer row; new columns need a new core."

**B4. The sleep rules can leave an app asleep with the lid open (P:61-63, P:187).** The app has one message slot, and a new message replaces an unread one (`AZ/.../applet_manager.cpp:547`). Three orders fail [C for the code, I for the outcome]:
1. The app has read `SleepQuery` and not yet replied; the lid opens: `SleepAwake`. Then its ACCEPT arrives and the plan sends `SleepAccepted`. The app sleeps, and nothing will wake it.
2. Two accepts in one closing. libctru asks again by itself (`aptClearJumpToHome`, `aptSetSleepAllowed`, `aptWaitForWakeUp`). The second `SleepAccepted` sets `FLAG_SHOULDSLEEP` while the app already sleeps. The wake handler only signals the sleeper and leaves that flag, so the next `aptMainLoop` sleeps again with the lid open.
3. HOME (`applet_manager.cpp:1772-1775`) or `press_power()` just after `open_lid()` replaces the unread `SleepAwake`.

*Change*, still with no new saved data:
- an ACCEPT with the lid open sends nothing;
- `ReplySleepNotificationComplete` with the lid **open** sends `SleepAwake` at once (it is called right before the app waits, `apt.c:842-843`; this heals 1 and 2);
- an unread `SleepAwake` is never replaced: HOME is tried again at the next button tick, `press_power()` returns -4;
- an unread `SleepQuery` or `SleepAccepted` at opening becomes `SleepCancelledByOpen`.

Write the rule as one pure function (lid, unread message, event → new message) with a host table test holding the three orders. P:187 "always sends a message" goes.

## SHOULD

**S1. L6 cannot run as written (P:165).** Fixture `old_core` (`tests/python/conftest.py:161-171`) fails the test when the core exports lazpy.3's names, and lazpy.5 does. *Change:* new fixture `old5_core` in the style of `old4_core` (:215), wanting exactly 21 names. First step of lane A: keep a copy of the lazpy.5 core on both machines, before any build writes into `build-core/`.

**S2. K5's fault proves nothing (P:104, P:161).** Command 4 is used only when an app allows sleep again while the lid is closed. No row does that: closing sends the query itself, and the refusing app never changes its mind. So "command 4 stays a stub" leaves L1 and L2 green. *Change:* key `sys_allow_at=N` in `testapp`; L2: refuse, close, allow at frame N → `ONSLEEP`, open → `ONWAKEUP`. Second fault: the ACCEPT reply is ignored → L1 red.

**S3. Cube faces are listed twice on their first frame (P:23, P:164).** `GetTextureCube` calls `GetTextureSurface(info)` for a new cube (`rasterizer_cache.h`, inside `if (new_surface)`), so a hook at :564 adds the faces as 2D textures too. "Both lists hold" passes anyway. *Change:* hook the overload at :555 (all normal and shadow lookups of the renderer) and `GetTextureCube`; `BindShadowCube` calls the `info` overload directly and needs its own line. L5 compares the **whole** list, equal at N and N+5.

**S4. After a load, the battery has two values (P:68).** The shared page is in the state, the level PTM answers is not. A state saved at level 1 and loaded with battery unset gives page 1, PTM full. "A control never used has the state's" is true for the page only, and never for steps. *Change:* when unset, PTM reads level, charging and adapter from the shared page. Say that steps are in no state. L2's fresh instance logs both values: equal.

**S5. Messages go to the wrong program while a library applet is open (P:21, P:33, P:62).** `SendNotification` writes to `active_slot`. With the software keyboard open that is the applet's slot, which nobody reads: the app never hears lid or POWER, and later `press_power()` calls say "not yet answered" for ever. *Change:* send to the Application slot. libctru handles both while inactive.

**S6. "Leaving a part out = deleting its patch file" is false (P:15, P:79).** 0040 must be called by the lid setter (0027) and share the slot rules of 0028, so 0027 or 0028 has to know it. Also left behind: the host binding, ABI rows, Python name, a part of L1, the fault patch, app keys, USING, the API list, and B1's lists. *Change:* 0026 defines an empty hook pointer that 0040 fills. Add a drop table to the plan: part → patch, `core/EXPORTS` lines, host table row, Python name, test function, USING paragraph. The fault patch is split per part.

**S7. `lazpy_drain` needs the "stopped" guard (P:49, P:82).** Draining runs the guest. `retro_serialize_size` refuses while a debug stop is held (`AZ/citra_libretro/citra_libretro.cpp:771`). Today such a load is refused with the text "drain timed out" (`host/state.c:499`, `:700`). *Change:* same check, returning its own code (-5); the host still refuses, with "the guest is stopped: run on first".

**S8. L1 can be red for the wrong reason (P:160, P:167).** Nine parts share one boot; the first failed check hides the rest, and a fault anywhere turns the row red. It also names no cheat file as input. *Change:* one boot in a module fixture that collects the log, then one small test function per part. Each fault names the function it must turn red, and the others must stay green. Input: a one-line cheat file written by the test.

**S9. Sound after sleep is not proven (P:160-163).** On sleep and wake libctru stops and restarts its sound driver (`apt.c`, `aptDspSleep`/`aptDspWakeup`; `ndsp.c:340-357`). That is a different code path from the main loop, and most apps with sound take it. *Change:* one line at the end of L4's boot: close, 30 frames, open, 60 frames: 440 Hz is back.

**S10. Two lane collisions (P:117, P:122, P:123, P:128).** Lanes A and F both edit `host/pins.h` or its folder at the same time; lane G has step P2 (`emulator.py`), which only the main session may edit. *Change:* `host/pins.h` belongs to F; P2 moves to the main session. Lanes work on A's tree without each other's patches, so two patches that add their "Modified by" line at the top of one file (0027/0034 in `ptm.cpp`, 0031/0036 in `citra_libretro.cpp`, 0028/0040 in the APT files) reject at `--fuzz 0`: 0026 writes those lines for all parts.

**S11. One rule on states is missing (P:81).** Emulated-time event names are part of a state, so a part that registers a new event would stop its states from loading on lazpy.5. *Change:* add "no part registers a CoreTiming event". Add to USING: a state saved asleep and loaded on lazpy.5 cannot be woken.

**S12. Range check of `lazpy_read_phys` (P:48).** `GetPhysMemRegionInfo` (`AZ/core/memory.cpp:950`) accepts the address one past the end. *Change:* 64-bit sum, `addr >= start && addr + len <= end`, and a live check in L5 with the last byte, one past it, and a length that wraps.

## NIT
- N1 (P:19) The CMake glob needs `CONFIGURE_DEPENDS`, or the incremental build after the join does not see new files.
- N2 (P:25) `hid.cpp` needs no edit: setting `Settings::values.factor_3d` is enough. Option parsing (`core_settings.cpp:1171`) writes it again, so re-send the slider after any option change too, not only after load and reset.
- N3 (P:67) Do not search 1024 rows for each texture lookup; use a small hash. Matters only while watching.
- N4 (P:47) With the software renderer the list is always empty: raise `StateError`.
- N5 (P:56) Two cheats may have one name: `emu.cheats[name]` takes the first; also accept an index.
- N6 (P:135) `sys_answer()` must be `noinline`, or the changed constant is never read.
- N7 (P:180) "A and B together over 5 h" comes too late: lanes of phases 19-23 took 0.03-0.30 h. Use 2 h.

## The ten questions
1. **Phase 26:** textures yes; depth no (B2); one voice no (B3). Live verbs: nothing missing found.
2. **[C] points:** all patch points opened are where the plan says. **[I]:** the wildcard is wrong (B1); the glob is tested in K0; states both ways has a row that cannot run (S1); asleep-in-a-state is tested in L2.
3. **Lid, sleep, POWER:** POWER is right in both modes. Normal sleep and wake work. Three orders hang (B4); an open applet loses messages (S5).
4. **Leaving out:** not true outside the patch folder, nor for 0040 (S6, B1).
5. **States:** saved: lid, message slot, whole shared page (battery byte, slider). Not saved: PTM's battery level, steps, voice mask, cheats, watches. The loader compares program and Azahar revision only (`AZ/core/savestate.cpp`), so states should pass both ways [I]; no error message is needed, S11 is.
6. **Unused:** unchanged by reading. Hooks per draw: texture and render-target lookup, one null test each. Voice mask: per audio frame. `speed_table.py` is the right check.
7. **Old cores and hosts:** none / all / half is right per part and matches `host/core.c`.
8. **Rows and faults:** K5's fault stays green (S2); L5 passes with double rows (S3); L1 too coarse (S8); L6 does not start (S1). The faults of K1, K2, K3 and K4 turn their rows red. If 0036 is cut, K4 needs another fault: the slider stays at the option's value.
9. **Size:** see below.
10. **Lanes and builds:** S10. The Mac needs no second full dev build; the PC needs one early dev build (B1). **Hours:** 8-20 is believable, more likely the upper half: in phases 13 and 16 the main session took 45 % and 43 % of the hours, and the plan gives it 25 %. The roadmap's 37-67 is too high for lanes of today's length.

## Tests to cut, tests to add
- **Cut:** L1's call log, code write and lighter-state parts, with their patches (below). H1: one value past the end per *kind* of check, not per control. Nothing else; L2 and L3 run different code and stay.
- **Add:** B4's table test; "allow again" in L2 (S2); battery page = PTM in L2 (S4); sound after sleep in L4 (S9); depth row and exact list in L5 (B2, S3). No new boot.

## May-drop parts
| Part | Verdict |
|---|---|
| 0039 call log | cut now: own row format, own reader, no viewer in phase 26 uses it |
| 0036 code writes | cut now: the host can add and remove a breakpoint after a code write, which works today (phase 19, M6) |
| 0037 lighter states | cut now unless its measurement is done first; no phase waits for it |
| 0033 registers | cut once B2 is in; else it serves only a raw dump |
| 0034 steps, 0035 cycles, 0038 cheats | keep: a few lines each |
| 0040 sleep | keep, last to drop, with B4 |
