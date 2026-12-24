# Feature gap, second count: what is still open after v1.6.0

Written 2026-12-24 for item laz-1800, at commit c54f1be9 (host ABI 11, core lazpy.5). It recounts the 72 rows of `feature-gap.md`
(2026-12-15) that were partial, missing or not possible: 27 are closed and 45 are open (21 partial, 20 missing, 4 that were
called not possible). Nothing was run for this count. Revised the same day after `docs/reviews/roadmap-2-review.md`.

The last column of the tables says where a row goes in `docs/plans/roadmap-2.md`: a phase number, or out with the reason.

How each claim is marked: **[M]** read in this repo's code, docs or run logs; **[C]** read in the pinned Azahar 2126.2 source (`AZ` is
`dl/azahar-src/unpacked/azahar-unified-source-2126.2/`); **[I]** inference. In the tables, `emulator.py` and the other Python files are in
`python/libazahar/`.

## Closed since the first count (27)

- Running: single step (`emulator.py:1271`), reset (`emulator.py:1083`, `host/azhost.h:164`).
- Input: motion (`inputs.py:80`, `host/env.c:223`), microphone (`emulator.py:1096`, `host/env.c:226`), camera (`emulator.py:1121`, patch
  0021), HOME (patch 0016, `docs/USING.md:373`), software keyboard text, at most 10 characters (`_cfg.py:22`, `emulator.py:408`).
- Pictures: right eye (`emulator.py:993`).
- Memory: value search (`memory.py:325`), domain list (`memory.py:277`), breakpoints (`debug.py:50`), watchpoints (`debug.py:102`).
- States: in-memory states (`emulator.py:1057`, `host/azhost.h:150`), states with a big SD (`emulator.py:1032`, laz-1009).
- Debugging: read registers (`emulator.py:1225`), write registers (`emulator.py:1255`).
- Cheats: a cheat file at boot (`_cheats.py:44`, USING 14a).
- Wireless: between copies (`wireless.py:239`, patch 0023), which also closes "linked copies".
- System: NFC tags (`emulator.py:1135`, patch 0022), title information (`emulator.py:608`).
- Live sessions: peek and poke (`_live_holder.py:664`), watch list (`_live_holder.py:866`), wait until (`_live_steps.py:194`), drag
  (`_live_steps.py:183`), audio capture (`live.py:681`), threads and registers (`_live_holder.py:665`, `:1119`).

## Open rows (45)

| Row | Verdict now | Evidence today | Goes to |
|---|---|---|---|
| Cycle counter and frequency | missing | no export in `core/patches/`; the core has `GetGlobalTicks`, AZ src/core/core_timing.h:277 [C] | 25, may drop |
| Per-frame callback | partial | poll with `run_frame()` (`emulator.py:947`), no hook [M] | 20 |
| Event callbacks | partial | stops come back in `RunResult.stopped_by` (`results.py:109`), no hook [M] | 20 |
| Add, clear, read back keys | partial | `set_keys(raw)` only (`emulator.py:968`) [M] | 20 |
| POWER button | missing | the core sends the signal only with a registered Home Menu, AZ src/core/hle/service/apt/applet_manager.cpp:1747-1759 [C]; libctru takes the click as a jump to HOME, not as an order to close | 25 |
| Lid and sleep | missing | `shell_open = true`, AZ src/core/hle/service/ptm/ptm.h:163; the sleep replies are stubs, AZ src/core/hle/service/apt/apt.cpp:998-1018 [C] | 25; the sleep messages may drop |
| Battery level, charging | missing | level fixed at full, AZ src/core/hle/service/ptm/ptm.cpp:54; charging fixed, ptm.h:164; shared page set once, AZ src/core/hle/kernel/shared_page.cpp:75-79 [C] | 25 |
| Circle Pad Pro on Old 3DS | partial | the default is a New 3DS, whose C-stick and ZL/ZR work (`host/options-default.txt:6`) [M] | out: the New 3DS mode gives the same inputs |
| Higher-resolution capture | partial | PNG at any factor; raw pixels need factor 1 (`host/run.c:209`) [M] | out: PNG shots cover it |
| Other screen layouts | partial | only the default layout is cropped (`host/crop.c`) [M] | out: both screens are always captured apart, so a caller can arrange them |
| 3D slider while running | partial | fixed at boot: the host answers "nothing changed" (`host/env.c:187-189`), the core would re-read it, AZ src/citra_libretro/citra_libretro.cpp:227-231 [C] | 25 |
| Depth buffer image | missing | no export; the address is in the GPU registers, AZ src/video_core/pica/regs_framebuffer.h:244 [C] | 26, if the GPU registers make it into 25 |
| Tile, sprite and surface viewers | missing | no export of GPU state in `core/patches/` [M] | 25 and 26 |
| Texture dump, custom textures | partial | core options, off (`host/options-default.txt:20`), never tested, not in USING [M] | 26, within the legal consult of 23 |
| Encoded video | partial | shots and captured audio only [M] | 20 |
| GPU command log | missing | no export [M] | out: phase 26's texture list and registers answer the usual questions |
| Mute a sound channel | missing | no export; the mix loop is AZ src/audio_core/hle/hle.cpp:421-427 [C] | 25 |
| Set the sample rate | partial | `audio_rate` is reported only (`results.py:119`) [M] | out: any audio tool resamples the capture |
| Bus read and raw read | partial | one path, patch 0001 [M] | out: a caller has no use for the second path |
| Other processes' memory | missing | the app's process only (patch 0001) [M] | out: without system files no other process runs [I] |
| Freeze a value | partial | by hand between batches [M] | 20 |
| Thumbnail with a state | partial | a state is three paths, no picture (`emulator.py:1035`) [M] | 20 |
| Rewind | missing | the parts exist: `save_raw_state` and `load_raw_state` (`emulator.py:1057`, `:1067`), and `save_state` with the SD (`:1034`) [M] | 21 |
| States from another system | partial | refused on purpose (USING 15a) [M] | out: the state holds one build's memory layout |
| Save-written signal | partial | the text stop on one SD file (`emulator.py:931`) [M] | 20 |
| NAND, extdata and title saves | partial | only `sys/Azahar/sdmc` is copied with a state (`emulator.py:349`) [M] | 23, if its legal consult agrees |
| Boot or install a `.cia` | missing | the loader has no CIA case, AZ src/core/loader/loader.cpp:102-117 [C] | 23 for booting an unencrypted homebrew one, if its legal consult agrees; installing is out |
| Game patches, LayeredFS | missing | nothing in Python; the core applies them to NCCH files only, AZ src/core/file_sys/ncch_container.cpp:509-552, `:576`, `:641`; the `.3dsx` loader has none [C] | 23, for homebrew; the host must add the replaced files to a state's app check |
| GDB connection | missing | Azahar's stub is forced off, AZ CMakeLists.txt:109-111, `:184-186` [C] | 22 |
| Disassembly | missing | no disassembler in `python/libazahar/` [M] | 22 |
| Call stack | partial | pc, lr and sp per thread (`emulator.py:1199`) [M] | 22 |
| Log messages in Python | partial | `host.log` is a file (`emulator.py:349`) [M] | 20 |
| Instruction trace | missing | `step(n)` runs up to 10,000 without a trace (`host/azhost.h:35`) [M] | out: a full trace needs a slow interpreter mode; step plus disassembly covers short ones |
| Service call (IPC) log | missing | the recorder exists, AZ src/core/hle/kernel/ipc_debugger/recorder.h:109-111 [C] | 25, may drop |
| Cheats through the libretro call | not possible, now moot | still an empty function, AZ src/citra_libretro/citra_libretro.cpp:750-752; our own export can reach the engine, AZ src/core/cheats/cheats.h:36-48 [C] | 25, same work as the next row |
| Turn cheats on and off while running | missing | loaded once at boot, AZ src/core/core.cpp:521-522 [C] | 25, may drop |
| Record inputs | partial | live recipes and input scripts only [M] | 21 (the journal) |
| Play a `.ctm` movie | missing | exported by patch 0006, loses step, not called (laz-833) [M] | out: `exact_inputs=True` does the job; nobody has asked |
| Online services | not possible | forced off, AZ CMakeLists.txt:109-111 [C] | out, checked again: roadmap section 7 |
| User name, birthday | partial | the name can be set through `keyboard_text` (`_cfg.py:22`); the birthday sits in the same file, AZ src/core/hle/service/cfg/cfg.cpp:1191 [C] | 20 |
| Console keys, encrypted titles | not possible | Azahar refuses encrypted files, AZ src/core/file_sys/ncch_container.cpp:239-241, `:270-272` [C], and this project never handles keys | out, checked again: roadmap section 7 |
| HOME Menu, system applets | not possible | need Nintendo's own system files [C] | out, checked again: roadmap section 7 |
| Pedometer | missing | the total is 0, AZ src/core/hle/service/ptm/ptm.cpp:101; `steps_per_hour`, AZ src/common/settings.h:510, has no libretro option [C] | 25, may drop |
| 3GX plugins | missing | setting off, AZ src/common/settings.h:508; no libretro option [C] | out: it loads other people's plugins into titles; homebrew has no need |
| Raw C access | partial | `host/azhost.h` is the promised C interface; `_host.py` stays private [M] | out: works as intended |

## Open lines of `STATUS.md`

"What does not work yet" (`STATUS.md:150-161`):

| Line | Goes to |
|---|---|
| macOS before 15, Intel Macs | out: needs our own OpenSSL build; dropped before (`STATUS.md`, "Considered and dropped") |
| Linux beyond CI; no Linux file released | out: no Linux machine to prove it on |
| Windows 11, AMD and Intel GPUs | out: no such machine; a user's report would be welcome |
| Poll-exact movies | out: see the `.ctm` row |
| Audio playback | out: the tool is headless; phase 20 records sound with the video |
| Guest memory on Azahar's own core | out: that core has no such export |
| Apps that are not homebrew: keys, system files, encrypted titles | out: roadmap section 7 |

"Known limits" (`STATUS.md:218-244`):

| Line | Goes to |
|---|---|
| Azahar's own core does not repeat exactly | out: not our core |
| Four touch rows are one pixel off | out: documented, the same in Azahar's own program |
| States across versions; the v1.2.0 Windows core | a rule for every phase (roadmap section 2) and a gate of phase 25 |
| Records read half-written | out: true of any read between frames; a breakpoint gives an exact moment |
| One `azh_open` per process | out: the worker process is the answer |
| Wireless: no state with a link, the password is not checked | out: by design (USING 12g) |
| The instance cap counts only our workers | out: other emulators cannot be counted safely |
| The guest's HTTPS finds no CA file on Windows | out: homebrew tests do not need it |
| Each Windows state load leaves two handles open | **out of date**: fixed in 1.4.0 by patch 0013 (`STATUS.md:131-134`, laz-906); phase 19 corrects the line |
| `doctor` shows `pid unknown` on Windows | 20 |
| `azhost` has no `--help` | 25, with the other host work |

## Wrong statements found while counting

1. `STATUS.md:238` still lists the Windows handle leak that patch 0013 fixed.
2. `docs/USING.md:616` says a raw state is "hundreds of MB on a real game". The core compresses every state itself, AZ
   src/core/savestate.cpp:245-262 [C]; the largest size on record is 3,922,150 bytes, a real 3D scene (laz-660) [M]. The guest's memory
   before compression is hundreds of MB.
3. The help of `run` and of `live start` says `.cia` can be run (`_cli.py:712`, `live.py:1284`). The core has no loader for it, AZ
   src/core/loader/loader.cpp:102-117 [C]; no run was made to confirm the refusal.

Phase 19 corrects all three.
