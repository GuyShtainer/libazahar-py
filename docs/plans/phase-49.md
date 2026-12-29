# Phase 49: Old 3DS and New 3DS (part 1 for 1.14.0 with today's core; part 2 for 1.15.0, core lazpy.9)

Rev 1, 2026-12-29, opus planner, after one opus review (`runs/p41/review-49.md`: 1 blocker, 7 changes, 11 notes; all taken, none rejected). The planner ran nothing; "tried" = the main loop's try of 2026-12-29 (item laz-4900). [C] checked, [A] assumed. `py/` = `python/libazahar/`; `S/` = the core's `src/core/`.

## 1. What and why
One plain word chooses the console: `model="old"` or `"new"`. The Old 3DS is much less capable, and an app that is only tested as New can fail there for want of memory or cores.
**A pass on the Old model is no proof of real Old 3DS speed.** That sentence stands in the guide, in every report that names the Old model, and in the release text.

## 2. What the model changes, and what it cannot show
| Changes in the emulator [C] | Old | New |
|---|---|---|
| Processor cores (`S/core.cpp:466`) | 2 | 4 |
| Memory, an app with a New memory mode in its header (`S/hle/kernel/memory.cpp:30-43`) | 64 MB, or what the header asks for Old: 32, 72, 80, 96 | 124 or 178 MB |
| Memory, an ordinary app without that mode (`memory.cpp:70-82`, `S/loader/ncch.cpp:190-215`) | the same | the same size and limit as on Old |
| Memory, a `.3dsx` (`S/loader/loader.h:144-162`, `S/loader/3dsx.cpp:293-295`) | told 96 MB | told 96 MB too, but may use 124 |
| "Is this a New 3DS?" (`ptm.cpp:139`, `apt.cpp:1533`, `svc.cpp:1861`), the system model answer (`cfg.cpp:583-587`), which system applets are used (`applet_manager.cpp:131`) | Old | New |
| An installed title or cartridge marked New-only (`S/core.cpp:440`); never a `.3dsx` | refused | runs |

Limits for an app's threads, events and locks are the **same** on both (`S/hle/kernel/resource_limit.cpp:175-188`).
**Not shown, written in the guide:** (1) speed: both run at 268 MHz (`S/core_timing.h:38`), and a New 3DS app that asks for 804 MHz does not get it (`S/hle/service/ptm/ptm_sysm.cpp:64` is empty) until part 2.
(2) The second-level cache and slow memory: every instruction has a fixed cost. (3) Core 1: the app's time limit there is modelled in part (`S/hle/kernel/thread.cpp:584-632`; the "Single" mode is not, `:740`), the system's own work on it is not [A].
(4) "The graphics chip's time is a rough guess, about twice as fast as a real one, and the same on both models" (400 ns per triangle, `S/../video_core/pica/pica_core.h:32-98`). (5) The C-stick, ZL and ZR still answer on the Old model (`S/hle/service/ir/ir_rst.cpp:57-62`); a real one has none without the extra pad.
(6) "An app that starts a thread on core 2 or 3 without asking for the console first may end the emulator (HostCrashed) on the Old model. A real Old 3DS gives the app an error instead." Cause: `S/hle/kernel/svc.cpp:1298-1306` lets 2 and 3 through, `thread.cpp:408,416` then reads past two lists of two [C]. Part 2 cures it.

## 3. Part 1, for 1.14.0: Python only, no new core, no new host
1. **The switch.** `Emulator(model=None | "old" | "new")`, `emu.model`, `libazahar.MODELS`. It sets the core option `citra_is_new_3ds`; `model=` together with that key in `options=` is an `ArgumentError`. With `None`: the option in `options=`, else **the state's own console**, else the profile (New).
   Decided in the constructor beside `_links_check`, before `_clear_sd` empties anything; `_boot` only appends the pair, and only when the decided console **differs** from what profile and `options=` give. Nothing changes for anyone who does not ask.
2. **Which console made a state? The state already says it; old states too.** A state file is a 256-byte header, then one zstd frame whose own header holds the unpacked size [C: 31 sizes on disk, all New, 302,632,831 to 343,776,088]. A New state always holds four memories whole:
   268,435,456 + 6,291,456 + 4,194,304 + 524,288 = 279,445,504 (`S/memory.cpp:351-358`, `S/memory.h:161-183` [C]). **Rule: 279,445,504 or more is New, less is Old** (one Old state seen: 164,293,407; worst case by estimate about 265 million). It reads 18 bytes and unpacks nothing.
   No key is added to `.meta`: older versions refuse an unknown key (`host/statemeta.c:139-200`). No such size in the file: "unknown", and the load goes on as today, with today's errors.
3. **The clean refusal.** `Emulator(state=)`, `load_state` (before `_send_kept()` and `_drop_domains()`) and `load_raw_state` (the core's bytes start at 104, `host/azh_pure.h:154`) compare the state's console with the emulator's. Different: `StateError`, "this state is from an Old 3DS, this emulator is a New 3DS:
   open it in a new Emulator(state=...) without model= and without citra_is_new_3ds in options=". The guest runs on. Today the core dies on an assert (`S/hle/kernel/memory.cpp:58` [C]; tried: signal 5, both ways). An option value that is neither text: no check, the host's own refusal (`host/options.c:129`) is the error seen.
4. **`HostCrashed` on the Old model** says one sentence more: "On the Old 3DS model this can be an app that starts a thread on core 2 or 3, which only a New 3DS has." Python cannot know before the boot, and the worker cannot go on after it.
5. **State library.** `model = old` in `[library]`, `StateLibrary(model=)`, `states --model old|new`. Old states live in `<folder>/old.model/` (a state's name cannot hold a dot, `py/library.py:45`), so both sets stay side by side and today's New states stay fresh. The recipe text gets `model=old` only for Old; `record.json` names it.
6. **Command line.** `--model old|new` for `run`, `states`, `hunt`, `live start` (protocol 12). Live `status` and the recipe line `# model: old` take `emu.model`, never the session key: a session begun with an Old state has an empty key.
7. **One test or one hunt on both.** Test: `@pytest.mark.parametrize("model", libazahar.MODELS)`; example in the guide. `hunt --model both` plays the **same** move lists on both, New first, writes two reports (`LIB-hunt`, `LIB-hunt-old`; with `--out DIR`: `DIR`, `DIR-old`), exits 1 if either found something. On Old, and with `both`, ZL and ZR are left
   out unless `--keys` names them. An app that cannot reach its states on Old: that reason is Old's closing line, exit 1. It takes twice the time, and says so.
8. **Later commands** (phases 41, 42, 46) take `lib.model` and write it in their map, report and JSON; `speed --against` a file of the other model is refused; `compare` uses one model for both builds. `Pool` and `Wireless` pass `model` through (`py/pool.py:57`, `py/wireless.py:276` [C]).

## 4. Part 2, for 1.15.0: two small patches in the one core build with 0043 and 0044
- **Patch 0046, a core the console does not have (first).** In `SVC::CreateThread`, after the switch and before `Reserve` (`S/hle/kernel/svc.cpp:1309-1312`): `processor_id >= system.GetNumCores()` returns `ResultOutOfRangeKernel`, 0xD8E007FD (`errors.h:103`). Source: 3dbrew (`3dbrew.org/wiki/Multi-threading` and its page on system flaws):
  the kernel refuses an id at or above the number of cores with that code [C, but read only in a search summary: the site refuses automated readers]; that the Old kernel gives the same code for core 2 is [A]. libctru says "On Old3DS it must be <2" (`3ds/thread.h:37` [C]). New is unchanged: 2 and 3 pass there as today.
  A title whose **header** names core 2 or 3 (`S/loader/ncch.cpp:218-219`) is refused at the top of `LoadExec` (`:122`), before a process is made, with `ErrorN3DSApplication` (`S/core.h:108`), as a New-only title is; what a real console does there is [A].
- **Patch 0045, the fast mode**, on only with the boot option `citra_lazpy_speedup`. The core already keeps the flag and saves it in states (`running_804MHz`, `S/hle/kernel/kernel.cpp:185`, `:242` [C]); only the clock never follows. One place, `SetRunning804MHz`, sets the clock to `percentage x 3`; it is called again
  **at the end of a state load** (the scale is not in states, `S/core_timing.h:240-248` [C]) and in `ApplySettings` (`S/core.cpp:874`). A handler for `ConfigureNew3DSCPU` calls it and does nothing on Old. The call's bit 0 is the clock (`libctru ptmsysm.h:130-134`), in the app's header it is bit 1 (`S/file_sys/ncch_container.h:175`): no shared mask.
  The flag also changes `GetApplicationRunningMode` (`applet_manager.cpp:1352`). The cache bit is only logged. Option off: the handler is not registered; on: before the table, since `emplace` keeps the first entry (`service.cpp:147-153` [C]).
- **Default off.** `Emulator(speedup=True)`, `--speedup`, `speedup = yes` in a library (then in the recipe text). Sent like `HOME_OPTION` (`py/emulator.py:887`), so older cores never see it; refused with the Old model. A state made without it does not know that the app asked by the call: make states again.
- `speed` then answers "how full is the core" for Old, New and New with `speedup`. The report says: too full here means too slow there [A]; **not** full here proves nothing.
- **Host 14** gets the check of 3.3 for `azhost`: in `restore_core` (`host/state.c:515`) **before the SD folder is replaced**, and in the raw load (`:732`). In the same build, if it costs nothing more: one of the 168 unused bytes of the state header names the console (`S/savestate.cpp:36-49` [C]).

## 5. Gates
- **G7a (part 1, before the merge):** testapp as Old has memory type 2 (byte `0x1FF80030`; 6 as New); a state of each opens by itself; all wrong ways refused with 0 requests sent to the worker; the suite is green with no expected value changed but the protocol number and the two public names.
  **Fallback** when the size rule fails on any state: the model goes in the library's `record.json` and in a file beside the state (`P.model`); a state without one counts as New.
- **G7b (part 2, development core):** testapp keys `load=N` and `fast=1`: busy ticks a third of those without `fast` ±5 %, and again after save and load; option off: pictures and cycles of 3,600 frames equal the old core's. The cost in host time is written down, no limit.
  **Fallback:** no patch 0045; the guide gives `options={"citra_cpu_clock_percentage": "300"}` (tried: boots), which is on for the whole run, whether the app asks or not.
- **G7c (part 2):** M5 red on today's core, green on the new one. **Fallback** when the red run shows no crash: the cause is another one; 0046 still goes in (the source is plain), 1.14.0's sentence and guide line are taken back, and the other app's crash gets its own item.

## 6. Steps
| Step | What | Who |
|---|---|---|
| A | part 1 whole, one lane; brief `49-A.md`. After 43-AB is merged (both edit `_cli.py` and `emulator.py`), before 41 B and 42 A start (they use `lib.model`) | sonnet |
| B | on the Windows PC (a crash shows no popup there): a first app booted **once** as Old for 600 frames; if it runs, hunted with `--model both`, 12 sessions each; read both reports | main loop |
| C1 | **first of part 2:** probe app with `thread_core=2` (step T of the roadmap), M5's red run on today's core, on the PC. Needs no new core | sonnet |
| C2 | patches 0046 and 0045 beside 0043 and 0044; G7b, G7c. Key `fast=1` comes with step T | opus writes, sonnet runs |
| D | `speedup` in Python and the guide, guide point (6) and the sentence of 3.4 limited to cores before lazpy.9, the check in the host: with phase 46 step 2C and the host 14 change | that lane |
| E | part 1 in the review of 41-43, part 2 in that of 45 | opus |

## 7. Test plan
| # | Behaviour | Input | Tool | Pass | Red (planted fault) |
|---|---|---|---|---|---|
| M1 | the size rule (279,445,504 New, one less Old, no size, cut file, raw header); who wins: `model=`, `options=`, state, profile; clash refused; **wrong console refused in the constructor, `load_state`, `load_raw_state`**; the sentence in `HostCrashed` | made-up headers of 300 bytes; the stand-in client of `test_p13_debug.py:20` | fast pytest, **no core** | right model and option; `StateError`; the stand-in got no request at all, the SD card was not emptied | the comparison taken out: the stand-in records the request. Nothing can crash |
| M2 | library, hunt and live: Old beside New, New still fresh, `both` plays equal lists, exit 1 if one finds, `--replay` takes the finding's model; **an Old state without a flag, then `live reset`: the recipe has `--model old`** | stand-ins of `test_p36_library.py:26` (a subclass that takes `model`) and `test_p39_hunt.py:62` | fast pytest | two folders, two reports, New's record untouched | Old uses New's folder; the recipe line reads the session key |
| M3 | the real thing: Old boots, file and raw state saved, a new emulator without `model=` opens that state as Old and runs | testapp | one live test, 2 boots | byte is 2, `emu.model == "old"`, 10 frames | the option is not sent: byte is 6 |
| M4 (part 2) | fast mode on, off, after a load | testapp `load=`, `fast=1` | one live test, 2 boots, core lazpy.9 | a third ±5 %; off: no change | not applied again after a load |
| M5 (part 2) | a thread on core 2 of a 2-core console is refused, the app goes on | testapp-probe `thread_core=2`, as Old, 60 frames | one boot, **Windows PC**, once per core | batch ends with `frames`, the log holds `0xD8E007FD` | today's core: HostCrashed (address 0x1678 proves the cause too) |

**Size.** Too narrow? No title marked New-only and none whose header names core 2 is tested: we have none we may use; the review reads those lines. The rule's Old side rests on one state so far, M3 adds a real one on each test machine. Overkill? No: `run` and `live` get one line each in existing argument tests; M5 has no New boot and no core 3 boot (same path); the suite is **not** run twice.

## 8. Risks
| Risk | Answer |
|---|---|
| Read as "works on a real Old 3DS" | the sentence of section 1; section 2's list in the guide |
| Another zstd or core version leaves the size out | "unknown" goes on as today; M3 fails on the first such core, before a release |
| An app takes other paths on Old, or does not fit in its memory once 0046 lets it go on | the library says which state failed; `until` steps instead of fixed waits, said in the guide; it shows as an app error |
| Old and New states double the disk use | only when asked for; `states list --model old` shows them |
