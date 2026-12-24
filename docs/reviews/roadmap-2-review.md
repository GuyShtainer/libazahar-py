# Review of roadmap 2 (laz-1800)

Reviewer: opus, 2026-12-24, read-only. Nothing was built, run or committed. Reviewed: `docs/plans/roadmap-2.md` ("the plan") and
`docs/research/feature-gap-2.md` ("the recount"). `AZ` is `dl/azahar-src/unpacked/azahar-unified-source-2126.2/`. `apt.c` is libctru's
`source/services/apt.c` in the toolkit's reference copy (`projects/_reference/libctru/libctru`, commit 9b55eda).
**[I]** marks my own inferences; the rest was read at the place cited.

## Verdict: GO AFTER FIXES

No blockers: the order holds and phases 19 and 20 can start once the text is revised. Eleven should-fix findings; four of them (1, 2, 3, 4) are
designs or tests that would fail as written.

## Blockers

None.

## Should fix

**1. Rewind refuses by default on our own test app (phase 21).** Plan 3.3 says `back()` refuses when the SD changed, unless the caller chose "the slower
states that carry it". The test app writes a flushed line to its SD log every frame (`testapp/source/main.c:321`, `sdlog.c:63-79`), so every
`back()` on it would be refused, and so would any app that logs or saves often. "Slower" is also not what the logs show: the SD part of 69 file
saves has a median of 0.5 ms (highest 6.7), next to 873 ms of packing. Those SD folders were small.
*Fix:* make the state that carries the SD the default, and the one without it the option for big SD folders. Test both.

**2. The POWER test cannot pass as designed (phase 25).** "POWER ends the app the way libctru does" is not what libctru does. The click only sets a flag
(`apt.c:607-608`), and that flag means "jump to HOME" (`apt.c:296-298`), not "close": `aptShouldClose()` looks only at the close order and
a cancel (`apt.c:258-261`). The jump then waits until the HOME Menu is registered (`aptScreenTransfer`, `apt.c:739` on), which our core answers
only with `home=True` (patch 0016, `IsRegistered`). So a bare click hangs an app booted without `home=True`; with it the app comes back and, as only
signal 9 clears the flag (`apt.c:610-611`), it jumps again on the next loop **[I]**. An app ends on signal 7 or 11 (`apt.c:604-605`, `:624-625`).
*Fix:* define `press_power()` as the click followed by the close order, say how it works without `home=True`, and test that the main loop ends.

**3. A closed lid does stop a libctru app (phase 25, plan section 5 point 4).** The plan tells Guy the lid "does not freeze the app". After the sleep
message, `aptMainLoop()` waits on an event until the wake message arrives (`aptHandleSleep`, `apt.c:835-849`; signal at `apt.c:591-602`). The emulated
clock and frames go on, the app's main thread does not. The app also answers a query first and may refuse (`apt.c:560-575`), while the core's reply
handlers are stubs (AZ src/core/hle/service/apt/apt.cpp:998-1018).
*Fix:* reword section 5 point 4 ("the app stops itself until the lid opens; the emulator keeps running"). Have the patch wait for the reply and send
the sleep message only after an accept. Test accept, refuse and wake.

**4. Skipping a muted voice in the mix changes its sound after unmuting (3.8, phase 25).** `Source::MixInto` also moves the volume ramp on
(AZ src/audio_core/hle/source.cpp:28-62), so a skipped call leaves an old ramp behind. The final mix is not the only thing written back
either: the intermediate mixes go to guest memory too (AZ src/audio_core/hle/hle.cpp:430-431, besides `:438`).
*Fix:* call `MixInto` for a muted voice into a scratch buffer. Name both write-backs in USING. Add a test: mute, change the volume, unmute, compare
with a run that was never muted.

**5. "Frame N comes back as frame N" is promised too widely (3.3, phase 21).** Our own USING 10a says random bytes from the process and SSL services are
not fixed and need a core change (`docs/USING.md:633`), and that a load does not restore held input (`:638`). A save can also run guest frames while it
drains (AZ src/citra_libretro/citra_libretro.cpp:665-710; `SaveInfo.k`). `k` was 0 in all 833 saves on record, so this is rare, but those
were small apps.
*Fix:* state the random-bytes limit in phase 21 (or put a fixed seed into phase 25), store the held input with each state, and define the frame
number after a save with `k` above 0.

**6. Rule 2 of section 2 clashes with what Azahar already saves (phases 21 and 25).** "New core state stays out of saved data; the host puts it back"
cannot hold for the lid and charging: Azahar saves both (AZ src/core/hle/service/ptm/ptm.cpp:273-278), and the shared page with the battery and
slider. After a load, does the state or the host win? The rewind journal also does not mention phase 25's new controls.
*Fix:* one small table in the phase 25 entry: per control (lid, battery, steps, POWER, slider, mute, cheats), whether the state or the host wins
after a load, and whether rewind replays it or starts a new window.

**7. Phase 23 is not Python only: `mods=` escapes the state's app check.** The plan asks that the state's app hash covers the patch. For `patch=` it
does, because the patched copy is the booted file. For `mods=` the booted `.cxi` is unchanged, and the hash is taken in the host from that
file alone (`host/state.c:62`, `:397-415`). A state made with mods would load without them.
*Fix:* say which layer adds the mods folder to the check, for file states and raw states, and drop "Python only" if it is the host. That also
means new host files for release 1.7.0.

**8. The texture list misses cube maps (3.7, phases 25 and 26).** "Every texture passes one function" is not true for cube maps: `GetTextureCube` calls
`GetTextureSurface` only when the cube is new (AZ src/video_core/rasterizer_cache/rasterizer_cache.h:628-655), so from the second frame it is
not listed. The call comes from AZ src/video_core/renderer_vulkan/vk_rasterizer.cpp:763.
*Fix:* note the texture in `GetTextureCube` as well, and give the test app one cube map kept for several frames.

**9. The state timings are not what the plan says, and phase 19 cannot repeat them for rewind.** Plan 3.3 cites "all `host.log` files in `runs/`" with 52
saves and 151 loads. All of them hold 69 and 237. The plan's counts and medians match exactly when `runs/p9` is left out, and that is among the
fastest sets:

| Set | Save, median ms | Drain before a load | Load |
|---|---|---|---|
| Plan (without `runs/p9`) | 1,327 (n=52) | 1,233 | 2,202 (n=151) |
| `runs/p9` | 392 (n=17) | 196 | 528 (n=86) |
| All | 873 (n=69) | 971 | 1,659 (n=237) |

Rewind also uses raw states, and those write no time to `host.log` (`host/state.c:667`, `:710`; 764 raw saves on record, none timed). The "600 frames"
default still looks right: the lowest save, 260 ms, is the same in both sets. The running time it is compared with (0.955 ms a frame) is
the light test scene, which rule 7 of `docs/map/rules.md` says not to quote as the tool's speed.
*Fix:* correct the numbers and the sentence, call the percentages "light scene", and in phase 19 time `save_raw_state` and `load_raw_state` from
Python, on the test app and on one real 3D scene.

**10. No legal consult is planned, and phase 23 needs one before its build.** The plan names only the release audits. The release consult keeps the core
green on conditions: no documentation or tooling about running commercial titles, and no NAND features (`docs/reviews/release-ip-legal.md:77-82`).
`.cia` unpacking, game patches, replaced files and "saves outside the SD folder" all sit next to those lines. Texture dumps and
custom textures (phase 26) are a smaller question of the same kind.
*Fix:* an `ip-legal` consult as the first step of phase 23, covering 26 in the same go: features, examples, help text and error texts. Homebrew
examples only. If patch code is copied from Azahar, its header and notice come along (rules.md 3).

**11. Phase 25 is too big for its estimate and has no rule for a half-failed stack.** Its basis is phase 13 (22.83 h, five core patches: 0016-0020) and
phase 16 (33.63 h, four core patches: 0021-0023 and 0025, plus Linux). Phase 25 has eight patch rows holding about twelve features, new test
app screens, the host and Python. At those two phases' rates per patch, eight rows are 37 to 67 h, not 23-34. "Dropped from the stack" does not say
what then happens to the public name, the phase 26 part that reads it, or the item.
*Fix:* keep one rebuild, but split the rows in two lists before the build. Must have: lid, battery and charging, POWER, voices, texture list,
drain. May drop: sleep messages, call log, registers, lighter compression, steps, cycles. A dropped row ships no public name, gets its own item, and
phase 26 loses only the viewer that needs it. Raise the hours.

## Small

**12. Section 7, "Console keys, encrypted titles: out by this project's rules".** True, but not the whole reason: the core refuses every encrypted file
outright, with or without keys (AZ src/core/file_sys/ncch_container.cpp:239-241, `:270-272`). As written it can be read as "only our patch stands in the
way". *Fix:* "Azahar refuses encrypted files, and this project never handles keys." The same in the recount's row.

**13. "What libctru does with POWER, sleep and wake" is not a measurement any more.** The planner's report says the source is not local; it is, and
findings 2 and 3 answer the row. *Fix:* take the answers from here. The rows for texture addresses and for re-reading options serve only 25 and 26 and
can move to those plans; the rest of phase 19 can change a decision and should stay.

**14. "Does a write to code memory take effect" has no branch for "no".** Our write export does not clear translated code (patch 0001 calls only
`WriteBlock`), so the likely answer is no **[I]**. No core change is needed for phase 22: any change of the breakpoint list clears the code
cache on every core (patch 0020, `ClearCaches`). *Fix:* write that route into phase 22, and have the GDB server use only breakpoint commands,
never patched instructions. A proper fix in the write export fits phase 25.

**15. The live protocol test points the wrong way (phase 26).** The plan tests "an old client against a new holder gives a clear error". Protocol changes so
far only add, so that pair should simply work, as the 1.x promise implies. The refusal is for a **new client on an old holder**
(`python/libazahar/_live_proto.py:1-3`, `:43-50`). *Fix:* test both: old client works, new verb on a protocol 8 session gives the restart text.

**16. Phase 23 at "about 5 hours" is low.** Its basis, phase 15, was one live step and one fix. Phase 23 is two patch readers, `.cia` unpacking, the mods
folder, title saves, a test app in two new packages with a RomFS, both machines, and now a consult. Phase 11 (15.08) is closer. Phase 22 also has
three separate parts against phase 10's one server; 11-15 is fairer.

**17. A failed rewind load ends the emulator.** When the core refuses a raw state halfway, the instance is dead (`host/state.c:703-706`).
*Fix:* say so in phase 21, and what `back()` raises.

**18. The batch splitter needs its merge rules written down.** `RunResult` has per-batch fields (`python/libazahar/results.py:107-121`), and audio is
captured to a file per batch. *Fix:* phase 20's equality test compares every field and the joined audio, not only picture and sound hashes. One
script with shots, watch, audio and a stop text is enough.

## What was checked and holds

- **Coverage.** Every gap in the item's notes has a phase and an exit gate. The private side test sits in phase 19 (a private side test, details
  kept outside the repo). 20 "closed" rows were read in the code (step, reset, motion, microphone, camera, right eye, search,
  domains, breakpoints, watchpoints, raw states, reading and writing registers, cheat file, wireless, NFC, title, live peek, watch list, until, drag): all
  are closed. More than 8 "open" rows were read (POWER, lid, battery, charging, pedometer, slider, cycles, GDB, mods, `.cia`, call log, cheat call):
  all are open as described. The count adds up (27 + 45 = 72; 21 + 20 + 4 = 45). The reasons for leaving rows out are fair.
- **Callbacks between batches.** The design is sound, and 0.114 ms per call matches `docs/research/speed-table-e.md:17`.
- **Unwind tables.** `build/testapp.elf` has 853 entries in `.debug_frame` and no `.ARM.exidx` section; the build uses `-g -O2`.
- **GDB.** Azahar's stub is forced off in libretro builds (AZ CMakeLists.txt:109-111, 184-186) and would share its hooks with patch 0020. Our own
  server is the right choice.
- **Mods folder.** Code patches, replaced sections and files are read for NCCH files only (AZ src/core/file_sys/ncch_container.cpp:507-552,
  `:575-580`, `:641`; called from AZ src/core/loader/ncch.cpp:167).
- **Slider is host only.** The core copies the setting to the guest at every pad update (AZ src/core/hle/service/hid/hid.cpp:315-316), so re-reading the
  option is enough.
- **A load pays for a full save** (`host/state.c:499`, `:700`): correct, so the drain export is worth having.
- **The four "not possible" rows** are right in their conclusions; only the wording in finding 12 needs work.
- **Old states.** A load checks the source revision, which patch 0005 does not change, so a lazpy.5 state can load on lazpy.6 as long as no saved
  layout changes. The gate in phase 25 is the right one.
- **Order.** No better one found. Nothing in 20-22 needs the core; 23 may need it only if an unencrypted `.cxi` does not boot, and phase 19 asks that.
- **Hour bases.** The six phase totals the plan quotes match `docs/hours.tsv`.

## Not checked

Nothing was run, so these are open: whether our core boots an unencrypted `.cxi`; whether a code write reaches running code; state costs on an idle machine
and on the PC; whether a periodic save changes a run; the texture address rule; what else re-reading the options disturbs while sound, camera or
microphone are in use. Phase 19 has a row for each.
