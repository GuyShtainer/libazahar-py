# Phase 11: feature parity

Status: rev 0 (draft for the one opus review). Item: `docs/status/lazpy/1-in-progress/1100-phase-11-feature-parity.md`.
Steps: laz-1101 .. laz-1114 (`docs/status/lazpy/4-not-started/`).

Phase 11 closes the most-wanted gaps against libmgba-py and mGBA scripting, from the inventory in
`docs/research/feature-gap.md` (132 features, "Top 15 gaps to build, ranked"). It builds nine of the fourteen steps
with no core patch and no core rebuild. The five that need a core patch or a spike move to later phases.

## 0. Reading list (builders read only their lane's rows)

| What | Where | Why |
|---|---|---|
| The gap table and ranks | `docs/research/feature-gap.md`, summary + "Top 15" + the area table of your lane | names, costs, sources |
| Rules | `docs/map/rules.md` | private words, storage rows, worktrees, push check |
| Commands | `docs/map/runners.md` | Mac lock, PC lock, PC copy limits, DLL build |
| Phase 10 plan, sections 1, 5, 8 | `docs/plans/phase-10.md` | lane format and how risks are written |
| Host ABI and the C API | `host/azhost.h`, `docs/HOST-API.md` | every host lane |
| The Python API | `docs/USING.md` sections 2a, 2b, 10, 12a, 20 | every lane |
| Brief template | `docs/briefs/TEMPLATE.md` | the main loop writes each brief from it |

## 1. Exit gate

Phase 11 closes when all of these hold, on the Mac and on the Windows PC:

1. Each built feature has a Python API, a CLI form where the table in section 3 says so, a live verb where it says
   so, a USING.md section, and an entry in USING section 20.
2. Each lane's planted faults turn its tests red, and the fixed code turns them green (section 5).
3. The full suite passes with `LAZ_REQUIRE_EMULATOR=1` on the Mac and on the PC.
4. Default runs do not change. A run with no new argument gives the same log and PNG hashes as the phase 10
   build, on the determinism test (`tests/python/test_determinism.py`).
5. The end-to-end proof (section 6) passes on both machines and its outputs are kept under `runs/p11-e2e/`.
6. The core stays at its phase 10 revision. No new core patch is merged in this phase.
7. Host ABI is 8 (7 for reset and raw states, 8 for motion). An old Python refuses the new host and a new Python
   refuses an old host, with the existing clear error.
8. One opus as-built review has run. Its blockers are fixed.

## 2. Design decisions

### D1. What is in, what is deferred

Value is the research rank and how many test harness users asked. Cost counts a core patch heavily: a core patch
means a core rebuild on the Mac (about 27 minutes under the Mac lock), a rebuild on the PC, a new core revision,
state compatibility checks, and a release audit before it ships (`docs/map/runners.md`, `docs/map/rules.md`).

In phase 11 (no core patch):

| Item | Feature | Where the work is | Why now |
|---|---|---|---|
| laz-1101 | memory domains | Python + worker | rank 1; enables search; cheap |
| laz-1102 | memory search | Python | rank 2; the top ask from scripting users |
| laz-1103 | reset | host (ABI 7) + Python | rank 3; `retro_reset` is already bound |
| laz-1104 | in-memory states | host (ABI 7) + Python | rank 4; fast branch-and-retry loops |
| laz-1105 | gyro and accelerometer | host (ABI 8) + Python | rank 5; core already has a libretro motion device |
| laz-1106 | cheat file | Python | rank 6; core already loads cheat files |
| laz-1107 | software keyboard text | Python | rank 7; the core's keyboard answers with the console name, which we can set |
| laz-1109 | title info | Python | rank 9; pure file parsing |
| laz-1110 | live batch parity | Python | rank 10; small live gaps users hit |

Deferred:

| Item | Feature | Why deferred | When |
|---|---|---|---|
| laz-1108 | HOME button | Needs a core patch. The core binds Home to L3, and L3 also toggles the screen swap in `retro_run`. A swap changes the frame layout, and `host/crop.c:9-30` only knows the default layout. With no Home Menu installed, what HOME does under HLE is not known. | Core revision wave (phase 13) |
| laz-1111 | registers + single step | Needs a core patch to read and write the live CPU context (patch 0009 only copies thread pc/lr/sp/cpsr). Step needs the CPU loop to stop after one instruction under the JIT. | Core revision wave, after a spike |
| laz-1112 | breakpoints + watchpoints | The JIT handles `BKPT` only through the GDB stub, and the GDB stub is compiled out of the libretro build. A host hook needs a core patch and a spike (interpreter route or patched code plus cache flush). | Core revision wave, after a spike |
| laz-1113 | right-eye image | Lowest value. Needs a spike on the side-by-side layout and its crop. No requester asked. | Host wave (phase 12) |
| laz-1114 | mic from WAV | Lowest value. The host refuses the microphone interface; feeding samples needs a timing design. No requester asked. | Host wave (phase 12) |

1108, 1111 and 1112 go together into one core revision so the rebuild, state check and release audit are paid once.
Their item files keep these reasons.

### D2. Memory domains come from probing, not from the core's memory map

The research says the core already sends a memory map and only the host must keep it. That is wrong for our use.
The core sends `SET_MEMORY_MAPS` once, at game load (`citra_libretro.cpp:416`, built in `setup_memory_maps`
`:309-367`), and our logs show only two descriptors: the stack page window at `0x0FFFC000` (length `0x4000`) and
VRAM at `0x1F000000` (`docs/research/spike-2-real-scene.md:54`). The app image and the heap are missing because
they are mapped after load. Phase 3 already declined this route (`docs/plans/phase-3.md:478`).

So domains are found by probing. The worker walks a fixed list of 3DS virtual windows page by page (4 KiB) with
`lazpy_read_memory`, which returns `-2` for an unmapped page (patch 0001). Each run of mapped pages becomes one
domain. The windows come from `src/core/memory.h:192-255`: process image `0x00100000`, heap `0x08000000`,
shared memory `0x10000000`, linear `0x14000000`, New 3DS extra `0x1E800000`, VRAM `0x1F000000`, DSP
`0x1FF00000`, config `0x1FF80000`, shared page `0x1FF81000`, TLS `0x1FF82000`, new linear `0x30000000`.

Probing is done in the worker, in one new op, so the pipe carries one reply, not one call per page. A probe reads
one byte per page. The result is cached per frame count and dropped on the next run, load or reset.

### D3. Search is plain Python over chunked reads

`Memory.search` reads each domain in chunks of at most `AZH_MEM_MAX_LEN` (`host/azhost.h:47`, 64 MiB) with an
overlap of `width - 1` bytes, so a value that straddles two chunks is found once. Matching uses `bytes.find` in a
loop, or numpy when it is installed (numpy stays optional, `pyproject.toml`). Narrowing (`changed`, `unchanged`,
`increased`, `decreased`, `equal`) re-reads only the result addresses. A result list has a limit (default 10000,
mGBA's `limit` argument) and says when it was cut.

### D4. Reset is the core's reset, with the boot guard

`host/core.c:48` loads `retro_reset` and nothing calls it (grep finds no caller; `host/api.c` calls only
`context_reset`). The core's `retro_reset` (`citra_libretro.cpp:493-498`) shuts the system down, loads the game
again and runs the first loop, which recreates the renderer. That path sends the same environment calls as boot,
so the host sets `azh_g.in_reset` around it, as boot does at `host/api.c:398-401`, so a boot-time message failure
is caught the same way (`host/env.c:80-96`). The new `azh_reset()` keeps the frame counters going (a reset is not a
new session) and writes a `reset` line in the run log. The SD card is left as it is. A movie loaded with patch 0006
replays from its start, as on boot.

### D5. In-memory states reuse the file-state code, without the SD

`host/state.c` already serializes into a buffer (`save_core` `:255`) and restores from a buffer the caller owns
(`restore_core` `:456`). The new calls are `azh_state_mem_size`, `azh_state_mem_save(buf, len)` and
`azh_state_mem_load(buf, len)`. They carry the core blob plus a small header: magic, ABI, frame total, vblank
count, the app's SHA-256 and the core version. They do not snapshot or restore the SD card. A raw state loaded
after the app wrote to the SD gives the old RAM with the new SD; USING says this plainly. States are about 160 to
200 KB (measured on `runs/d-pytest/*.state`), so the pipe carries them as bytes with no file. A raw state from
another app or another core version is refused with `AZH_E_STATE`.

### D6. Motion goes through the libretro sensor interface, off by default

The core reads motion from a libretro motion device (`src/input/input_factory.cpp:99-210`), only when the option
`citra_enable_motion` is enabled (`core_settings.cpp:1115-1126`). Our default profile has it disabled
(`host/options-default.txt:34`), and the host refuses `GET_SENSOR_INTERFACE` (`host/env.c:230`). So default runs
use the core's emulated motion and stay exactly as they are.

When a run passes `motion=True` (or any motion input), the Python layer adds `citra_enable_motion=enabled` to the
options, and the host answers `GET_SENSOR_INTERFACE` with `set_sensor_state` and `get_sensor_input`. The input
record grows from 9 to 15 ints (`host/azhost.h:30-40`): accel x, y, z in milli-g and gyro x, y, z in milli-degrees
per second. The core converts gyro from radians per second (`input_factory.cpp`), so the host returns radians per
second. The neutral value is accel `(0, 0, -1000)` and gyro zero, which matches the core's own default. The input
script keeps its 7- and 9-field forms and adds a 15-field form, as phase 9 did for the C-stick.

### D7. Cheats are a file placed before boot

The core loads `{cheats dir}/{title id as 16 upper-case hex digits}.txt` when the game loads
(`src/core/core.cpp:521-522`, file name in `src/core/cheats/cheats.cpp:81-100`). A `.3dsx` has no program id, so
its title id is 0 and the file is `0000000000000000.txt`. The cheat engine keeps the loaded title id and returns
early on the same id, so a reset does not reload the file. Cheats run every 50,000,000 ticks
(`cheats.cpp:18`, about 0.19 s), not every frame. An enabled cheat needs the `*citra_enabled` line
(`gateway_cheat.cpp:470`); our writer adds it.

The Python layer takes `cheats=` (a file path or a list of Gateway code lines), works out the title id, and writes
the file under `<workdir>/sys/Azahar/cheats/` before boot. No host change. `retro_cheat_set` is a no-op in the core
(`citra_libretro.cpp:750-752`), so the host's bound `cheat_set` (`host/core.c:53-54`) stays unused.

### D8. Keyboard text is the console name

The core's software keyboard (`src/core/frontend/applets/swkbd.cpp:149-168`) answers every request with the
console user name from the CFG save, then validates it (`:122-139`). So setting the text means setting that name.
The CFG module reads its save file once, at service start (`hle/service/cfg/cfg.cpp:967-1023`, module at `:1049`).

`keyboard_text="..."` boots once (the core then writes a config file if there is none), patches block `0xA0000` of
`sys/Azahar/nand/data/000…0/sysdata/00010017/00000000/config` (UTF-16LE, 10 characters at most, zero padded, as in
`cfg.h:131-137`), then resets (D4) so the CFG module reads it again. The format was checked on a real config file:
block table from offset 4, entries `{u32 id, u32 offset, u16 size, u16 flags}`, block `0xA0000` size 28 holding
`AZAHAR`. One text per boot. Text the app's keyboard rejects (too long, empty when not allowed) leaves the app
waiting forever; the Python layer refuses empty text and more than 10 characters, and USING says the rest is up to
the app. This step needs reset, so it waits for L2.

### D9. Title info is a file parser

`title_info(path)` reads a `.3dsx` (44-byte header, SMDH at the offset the extended header gives) or an SMDH file,
and returns short title, long title, publisher (English entries) and the title id when the file has one. `.cia` and
`.3ds`/`.cci` NCCH are best effort: title id and product code from the NCCH header, titles from the ExeFS icon when
present. The test app's `.3dsx` was parsed by hand: SMDH at `0x22370`, size `0x36c0`, short title
`lazpy test app`. The emulator also shows it as `Emulator.title` (mGBA `Core.game_title`).

### D10. Lane boundaries over shared files

Three files are touched by more than one lane: `python/libazahar/_worker.py` (the op table at `:136-138`),
`python/libazahar/emulator.py`, `python/libazahar/_cli.py`. Lanes in the same wave edit different hunks of these.
Lanes never edit `python/libazahar/__init__.py` or USING section 20; the main loop adds exports and reference rows
at merge. Each lane adds its own USING section only.

## 3. Command line and API

Names follow libmgba-py and mGBA where one exists (cited from the gap table).

| Item | Python | CLI | Live verb | USING |
|---|---|---|---|---|
| 1101 | `emu.memory.domains()` returns `MemoryDomain(name, base, size)` list; `emu.memory.domain(name)` (mGBA `listMemoryBlocks`, `MemoryDomain:base/bound/size/name`) | `python -m libazahar run APP --domains` prints them | `live domains NAME` | 12a, new part "Domains" |
| 1102 | `emu.memory.search(value, width=4, domain=None, limit=10000)` returns `SearchResults`; `results.narrow("changed"\|"unchanged"\|"increased"\|"decreased"\|"equal", value=None)` (libmgba-py `Memory.search(value, type, flags, limit, old_results)`, `MemorySearchResult`) | none (search needs state between calls; use live) | `live search NAME VALUE [--width W] [--domain D]`, `live search NAME --narrow OP [VALUE]` | 12a, new part "Search" |
| 1103 | `emu.reset()` (libmgba-py `Core.reset`, mGBA `emu:reset`) | none | `live reset NAME [--shot]` | new 10b "Reset and in-memory states" |
| 1104 | `emu.save_raw_state() -> bytes`, `emu.load_raw_state(data)` (libmgba-py `Core.save_raw_state/load_raw_state`, mGBA `emu:saveStateBuffer/loadStateBuffer`) | none | none (live keeps file states) | 10b |
| 1105 | input item `Motion(accel=(x, y, z), gyro=(x, y, z))` in `emu.set_input` and `run(inputs=)`; `Emulator(motion=True)` (mGBA `setRotationCallbacks`, `readTiltX/Y`, `readGyroZ`) | input script 15-field line; `run --motion` | step `motion AX AY AZ GX GY GZ N` | new 6b "Motion" |
| 1106 | `Emulator(cheats=path_or_lines)` (libmgba-py `Core.autoload_cheats`, mGBA `cheatDevice`) | `run --cheats FILE` | `live start --cheats FILE` | new 14a "Cheats and keyboard text" |
| 1107 | `Emulator(keyboard_text="...")` | `run --keyboard-text TEXT` | `live start --keyboard-text TEXT` | 14a |
| 1109 | `libazahar.title_info(path) -> TitleInfo`; `emu.title` (libmgba-py `Core.game_title/game_code`, mGBA `emu:getGameTitle/getGameCode`) | `python -m libazahar info APP` | title in `session.json` and `live list` | 2a, new part "info" |
| 1110 | none | none | steps `until FILE TEXT N` (last step only), `drag X1 Y1 X2 Y2 N`; `live do --audio`; `live threads NAME` | 2b |

## 4. Files

| File | Lanes | Change |
|---|---|---|
| `python/libazahar/memory.py` | L1 | `domains`, `domain`, `search`, `SearchResults`, `MemoryDomain` |
| `python/libazahar/_worker.py` | L1, L2, L5 | new ops `probe` (L1), `reset`, `raw_save`, `raw_load` (L2); op table `:136-138` |
| `host/api.c` | L2 | `azh_reset` next to boot `:380-405` |
| `host/state.c` | L2 | `azh_state_mem_*` reusing `save_core` `:255`, `restore_core` `:456` |
| `host/azhost.h` | L2, L5 | ABI 7 then 8 (`:9`); decls near `:101-125`; input record `:30-40` (L5) |
| `host/azh_internal.h`, `host/libazhost.exports` | L2, L5 | new symbols; the Windows `.def` is made from the exports file (`host/Makefile:101-104`) |
| `python/libazahar/_abi.py`, `_host.py` | L2, L5 | ABI number `:53`, prototypes `:14-32` |
| `python/libazahar/emulator.py` | L2, L3, L5, L6 | `reset`, raw states (after `load_state` `:663`); `cheats=`, `title` (L3); `motion=` and the input hunk near `set_input` `:600` (L5); `keyboard_text=` (L6); `__init__` `:238` |
| `host/env.c` | L5 | answer `GET_SENSOR_INTERFACE` (`:230`) |
| `host/input.c` | L5 | sensor reads from the record |
| `python/libazahar/inputs.py` | L5 | `Motion` item; `apply_item` `:140`, `fold` `:158` |
| `python/libazahar/_cli.py` | L3, L5, L6 | `info` subcommand (L3), `run --cheats` (L3), `--motion` + 15-field script `parse_script` `:52` (L5), `--keyboard-text` (L6) |
| `python/libazahar/title.py` (new) | L3 | SMDH, 3DSX, NCCH parsing |
| `python/libazahar/_cheats.py` (new) | L3 | cheat file writer |
| `python/libazahar/_cfg.py` (new) | L6 | CFG save block reader and writer |
| `python/libazahar/_live_steps.py` | L4, L7 | `until`, `drag` (L4); `motion` step (L7); step verbs `:123-180` |
| `python/libazahar/_live_holder.py`, `live.py` | L4, L7 | `threads` (L4); `domains`, `search`, `reset`, start flags (L7); `_dispatch` `:489-494`, `_run_verb` `:774-818` |
| `testapp/source/main.c`, `control.c` | L3 | test hooks: a cheat target word, a keyboard request event, a motion log event |
| `docs/USING.md`, `docs/HOST-API.md` | all | own section each |
| `tests/python/test_p11_*.py`, `tests/host/test_abi7.c`, `test_motion.c` (new) | per lane | the lane's tests |

## 5. Lanes

Common rules (as phase 10):

- Builders are sonnet. Each lane has a brief from `docs/briefs/TEMPLATE.md`, its own worktree
  `.claude/worktrees/<lane>`, and a storage row in `docs/storage/in-use.tsv` for the worktree, its `runs/` folder and
  `/tmp/libazahar-py-<lane>-report.md`. About 100 tool calls per lane.
- Lanes commit on their branch. The main loop merges, adds the `__init__.py` exports and USING section 20 rows.
- Emulator runs on the Mac take the Mac lock (`sh tools/maclock.sh take <lane>`). PC runs take the PC lock
  (`D:/lazpy/p8/pc.lock`), keep at most 2 copies and check free RAM first (`docs/map/runners.md`).
- A host lane builds the Windows DLL on the PC (llvm-mingw, MSYS2 `bash -l`, tar over ssh) and runs the lane's
  tests there. A Python-only lane runs one PC smoke test.
- The test app is rebuilt with devkitARM r67.1 on the PC when L3 changes it; other lanes use the built copy.
- Every lane writes its planted faults first, shows them red, then fixes.

| Lane | Items | Model | Worktree | Starts | Waits for | Machine | Agent h |
|---|---|---|---|---|---|---|---|
| L1 `p11-mem` | 1101, 1102 | sonnet | `.claude/worktrees/p11-mem` | wave 1 | none | Mac + PC smoke | 2.0 |
| L2 `p11-host7` | 1103, 1104 | sonnet | `.claude/worktrees/p11-host7` | wave 1 | none | Mac + PC DLL | 2.5 |
| L3 `p11-boot` | 1109, 1106 + test app hooks | sonnet | `.claude/worktrees/p11-boot` | wave 1 | none | Mac + PC (test app build, smoke) | 1.5 |
| L4 `p11-live` | 1110 | sonnet | `.claude/worktrees/p11-live` | wave 1 | none | Mac + PC smoke | 1.5 |
| L5 `p11-motion` | 1105 | sonnet | `.claude/worktrees/p11-motion` | wave 2 | L2, L3 merged | Mac + PC DLL | 2.5 |
| L6 `p11-kbd` | 1107 | sonnet | `.claude/worktrees/p11-kbd` | wave 2 | L2, L3 merged | Mac + PC smoke | 1.0 |
| L7 `p11-live2` | live verbs for 1101-1107, 1109 | sonnet | `.claude/worktrees/p11-live2` | wave 3 | L1, L4, L5, L6 merged | Mac + PC smoke | 2.0 |
| R | as-built review | opus | read-only | after L7 | all | Mac | 1.0 |
| F | fixes from R | sonnet | `.claude/worktrees/p11-fix` | after R | R | Mac + PC | 1.0 |

Parallel: L1, L2, L3, L4 run at once (wave 1). The only overlap is one line each in the `_worker.py` op table,
which the main loop joins at merge. L5 and L6 run at once (wave 2): L5 owns the host, `inputs.py` and the input
hunks of `emulator.py` and `_cli.py`; L6 owns `_cfg.py` and the boot-argument hunks. Two PC lanes at once share the
PC lock; the second waits, it does not run a third copy.

First usable cut: after wave 1, a test harness user has domains, search, reset, raw states, cheats and title info.

### L1 `p11-mem`: memory domains and search (1101, 1102)

Anchors: `python/libazahar/memory.py` `Memory` `:45`, `read` `:81`, `write` `:90`, width views `:53`;
`python/libazahar/_worker.py` `_op_read` `:102-107`, op table `:136-138`; `python/libazahar/emulator.py`
`memory` `:361`, `_memory_request` `:367`; `AZH_MEM_MAX_LEN` in `_abi.py:75`.

Commits:
1. Worker op `probe`: walk the windows of D2 one byte per page, return `[(name, base, size)]`. Fake worker gets the
   same op (`tests/python/fakeworker.py`).
2. `Memory.domains()`, `Memory.domain(name)`, cache keyed on the frame count, dropped on run, load and reset.
3. `Memory.search` and `SearchResults.narrow`, chunked with overlap (D3); numpy path when installed.
4. `run --domains` in `_cli.py`; USING 12a parts "Domains" and "Search".

Planted REDs:
- The probe stops one page short, so the stack window `0x0FFFC000` + `0x4000` loses its last page.
- No chunk overlap: a 4-byte value placed across a chunk edge (fake memory) is not found.
- `narrow("changed")` compares against the first snapshot, not the last one.
- Search returns more than `limit` results without the cut flag.

Gate: `tests/python/test_p11_memory.py` green with fakes; one live test boots the test app, finds a known counter by
search, narrows it after 30 frames to one address that matches the ELF symbol; domain list includes heap and VRAM.
PC: the live test passes once.

### L2 `p11-host7`: reset and in-memory states (1103, 1104)

Anchors: `host/core.c:48` (`retro_reset` bound); `host/api.c:398-401` (boot guard), boot `:380-405`;
`host/env.c:80-96` (message in reset); `host/state.c` `save_core` `:255`, `write_meta` `:296`, `azh__state_save`
`:336`, `restore_core` `:456`, `restore_apply` `:482`; `host/azhost.h` ABI `:9`, errors `:13-16`, decls `:101-125`;
`host/libazhost.exports`; `python/libazahar/_abi.py:53`; `_host.py:14-32`; `emulator.py` `save_state` `:653`,
`load_state` `:663`.

Commits:
1. `azh_reset()` with the `in_reset` guard, counters kept, a `reset` log line. ABI 7.
2. `azh_state_mem_size`, `azh_state_mem_save`, `azh_state_mem_load` with the D5 header. No SD.
3. Exports, `.def`, `_abi.py`, `_host.py` prototypes, worker ops `reset`, `raw_save`, `raw_load`.
4. `Emulator.reset()`, `save_raw_state()`, `load_raw_state()`; `tests/host/test_abi7.c`; HOST-API.md; USING 10b.
5. PC: build the DLL, run the lane's tests with `LAZ_REQUIRE_EMULATOR=1`.

Planted REDs:
- `azh_reset` without the `in_reset` guard: a planted boot-time failure is not reported as a boot failure.
- Raw load does not restore the frame counters: the frame total after load differs from the file-state route.
- A raw state from another app (different SHA-256) is accepted.
- `load_raw_state` on a truncated buffer crashes instead of `AZH_E_STATE`.

Gate:
- Reset, then 120 frames, gives the same test app log lines (minus time) as a fresh boot run for 120 frames.
- 10 resets in a row: no crash, RSS growth under 50 MB.
- 100 raw save/load cycles: RSS growth under 20 MB.
- After `load_raw_state`, 60 frames give the same PNG hashes and log as after `load_state` of a file saved at the
  same frame.
- The determinism test is unchanged. Same gates on the PC DLL.

### L3 `p11-boot`: title info, cheat file, test app hooks (1109, 1106)

Anchors: `testapp/Makefile:16` (title), `:51-53` (SMDH); `testapp/source/main.c` `run_events` `:160`,
`put_event` `:51`; `testapp/source/control.c` (event parser); `python/libazahar/emulator.py` `__init__` `:238`,
`_boot` `:302`, SD path `:221`; `_cli.py` run parser `:430-440`. Core facts in D7 and D9.

Commits:
1. `title.py`: 3DSX + SMDH parser, NCCH best effort. `title_info`, `TitleInfo`, `Emulator.title`.
2. `info` subcommand in `_cli.py`. USING 2a part "info".
3. `_cheats.py`: write `{TITLEID:016X}.txt` with `*citra_enabled`; `Emulator(cheats=)`, `run --cheats`.
4. Test app hooks, all three at once so the app is rebuilt once: a global word the app logs every 30 frames (the
   cheat target), a `kbd` event that opens the software keyboard and logs the returned text, a `motion` event that
   logs accel and gyro. Rebuild on the PC with devkitARM r67.1; copy the `.3dsx` and ELF back.
5. USING 14a part "Cheats".

Planted REDs:
- The cheat file name uses lower-case hex.
- The SMDH offset is read from the wrong header field: title comes back empty.
- A cheat without the enabled line is written: the target word does not change.

Gate: `title_info(build/testapp.3dsx).short_title == "lazpy test app"`; a cheat that writes the target word shows
the new value in the app log within 60 frames; with no `cheats=`, no file is written. PC: same smoke.

### L4 `p11-live`: live batch parity (1110)

Anchors: `python/libazahar/_live_steps.py` `_Builder` `:93`, `touch` `:112`, `_step` `:123`, the verb chain
`:141-180` (unknown step error at `:180`); `_live_holder.py` `_dispatch` `:489-494`, `_do` `:667`, run call `:531`;
`live.py` `_run_verb` `:774-818`, `add_parser` `:862`; emulator `threads` `emulator.py:670`.

Commits:
1. Step `until FILE TEXT N`: run up to N frames and stop when the SD file holds TEXT (the existing stop rule).
   Allowed as the last step only.
2. Step `drag X1 Y1 X2 Y2 N`: touch moves in a straight line over N frames, then lifts.
3. `live do --audio` saves the segment's WAV next to its shots.
4. `live threads NAME` returns the thread list.
5. USING 2b rows.

Planted REDs:
- `drag` ends one pixel short of the end point.
- `until` in the middle of the step list is accepted.
- The WAV header size field counts the header.

Gate: `tests/python/test_p11_live_steps.py` with the fake holder; one live test drags across the test app's touch
area and the app log shows both end points; `until` stops on a test app log line. PC: one smoke.

### L5 `p11-motion`: gyro and accelerometer (1105), after L2 and L3

Anchors: `host/env.c:230` (sensor interface refused), switch `:198-243`; `host/input.c` (record reads, script
C-stick at `:263`); `host/azhost.h:30-40` (`AZH_INPUT_INTS` 9); `host/options-default.txt:34`;
`python/libazahar/inputs.py` `Held` `:77`, `apply_item` `:140`, `fold` `:158`; `_cli.py` `parse_script` `:52`;
`emulator.py` `set_input` `:600`. Core facts in D6.

Commits:
1. Host answers `GET_SENSOR_INTERFACE`; `get_sensor_input` reads the record; `set_sensor_state` returns true.
2. Record 9 to 15 ints, ABI 8; the script reader takes 7, 9 or 15 fields. `tests/host/test_motion.c`.
3. `Motion` input item, `Emulator(motion=True)` adds `citra_enable_motion=enabled`; `run --motion`.
4. USING 6b; HOST-API.md. PC DLL build and tests.

Planted REDs:
- Gyro returned in degrees per second (the core converts again): the app logs a value 57 times too big.
- Accel x and y swapped.
- Neutral accel z is 0, not -1000 milli-g.
- A 15-field script line with 14 fields is accepted.

Gate: with `motion=True` and a held `Motion`, the test app's `motion` event logs the values within rounding; with
no motion argument the determinism test is unchanged; a 9-field script still runs. Same on the PC DLL.

### L6 `p11-kbd`: software keyboard text (1107), after L2 and L3

Anchors: `python/libazahar/emulator.py` `__init__` `:238`, `_boot` `:302`; `_cli.py` run parser `:430-440`.
Core facts in D8 (`swkbd.cpp:122-168`, `cfg.cpp:967-1023`, `cfg.h:131-137`).

Commits:
1. `_cfg.py`: read the block table, find `0xA0000`, write UTF-16LE text zero padded to 10 characters.
2. `Emulator(keyboard_text=)`: boot, patch, reset (D4). Refuse empty text and more than 10 characters.
3. `run --keyboard-text`. USING 14a part "Keyboard text".

Planted REDs:
- Text not zero padded: `ASH` over `AZAHAR` reads back `ASHHAR`.
- 11 characters accepted.
- The reset is skipped: the app still gets `AZAHAR`.

Gate: the test app's `kbd` event logs the given text; a run without `keyboard_text` leaves the config file
byte-equal to the core's own. PC: one smoke (checks the NAND path on Windows).

### L7 `p11-live2`: live verbs for the new features, after L1, L4, L5, L6

Anchors: as L4, plus the new APIs.

Commits:
1. `live domains NAME`, `live search NAME ...` with results kept in the holder between calls.
2. `live reset NAME [--shot]`: starts a new recipe segment (`_live_holder.py` `_new_segment` `:305`), so the recipe
   replays it.
3. Step `motion AX AY AZ GX GY GZ N`; `live start --motion`, `--cheats FILE`, `--keyboard-text TEXT`.
4. Title in `session.json` and in `live list`. USING 2b rows.

Planted REDs:
- `live reset` does not start a segment: the recipe replay ends at the wrong frame.
- Search results are lost between two `live search` calls.
- `--cheats` is passed but the file is written after boot.

Gate: live test: start with `--cheats`, search, narrow, reset, then the recipe replays to the same PNG hashes.
PC: one smoke over ssh (`tests/live_ssh_check.py`).

## 6. End-to-end proof

One script, `tests/p11_e2e.py`, run on the Mac and on the PC, outputs to `runs/p11-e2e/<machine>/`:

1. `title_info` on the test app.
2. Boot with `cheats=` and `keyboard_text="LAZPY"`; check the cheat target word and the `kbd` event text in the log.
3. `domains()`, then `search` for the frame counter, narrow twice, check one address left.
4. `save_raw_state`, run 60 frames, shot A; `load_raw_state`, run 60 frames, shot B; A equals B.
5. `reset`, run 120 frames, compare the log with a fresh boot.
6. With `motion=True`, hold a tilt, check the `motion` event.
7. A live session doing the same in verbs, then `live recipe` replays to the same hashes.

## 7. Staging

1. Opus review of this plan, one loop, then rev 1.
2. Wave 1: L1, L2, L3, L4 in parallel. Merge in order L3, L1, L2, L4 (L3 first so later lanes get the new test app).
3. Wave 2: L5 and L6 in parallel.
4. Wave 3: L7.
5. R (opus as-built review), then F if it found something.
6. E2E on the Mac and the PC, full suite on both, close the phase item.

## 8. Risks

R1. JIT and breakpoints. The JIT turns `BKPT` into an exception that only the GDB stub serves
(`arm_dynarmic.cpp:99-106`), and `ENABLE_GDBSTUB` is refused for libretro builds (`CMakeLists.txt:109-111`,
`:165-179`). Caught early: breakpoints, watchpoints, registers and single step are out of this phase. Before the
core wave, a one-day spike tests two routes: the interpreter (`citra_use_cpu_jit=disabled`, an option that exists,
`core_settings.cpp:147`) with a per-instruction hook, and a planted `BKPT` plus instruction cache flush under the
JIT. The spike reports speed and whether a hit stops before the instruction runs.

R2. A core patch breaking state compatibility. Caught early: no core patch in this phase, so every phase 10 state
file still loads. The ABI bumps are host-only. Motion is off by default and adds no state. Gate 4 (determinism)
and the L2 file-vs-raw comparison catch a host change that alters emulation. For the later core wave, the plan
must load every kept state file (the test suite's and the live sessions') before and after the patch.

R3. Windows parity. Caught early: every host lane builds the DLL and runs its tests on the PC in the same lane, not
at the end. Python-only lanes run one PC smoke. Paths that differ on Windows are the cheat folder, the NAND
config path and file locking when the config is patched; L3 and L6 test those on the PC. The PC lock and the
two-copy limit keep wave 1 from overloading it.

R4. Reset under MoltenVK. `retro_reset` shuts down and recreates the renderer. Caught early: L2's first commit is
the 10-reset loop with an RSS bound; if the Vulkan device is lost, fall back to a host-side reboot (close the core
session and boot again in the same worker) behind the same `reset()` name, and record it.

R5. Movie replay on reset. Patch 0006 replays a movie on `retro_reset`. Caught: L2 tests reset with exact inputs
on and off and checks inputs given after reset are applied.

R6. Keyboard stall. The app waits forever on text its keyboard rejects. Caught: Python refuses empty and long text;
the run's frame timeout still ends a stuck run; USING says so.

R7. Search volume. The heap window is up to 128 MiB. Caught: L1 measures a full search on the test app and on one
large homebrew; if a full 4-byte search takes over 5 s, the default `domain=` becomes heap plus linear only.

R8. Cheat timing. Cheats apply every ~0.19 s, not every frame. Caught: the L3 gate waits 60 frames; USING says a
cheat needs that much time to show.

## 9. Open questions

Q1. Should `reset()` also clear the SD card back to the seed? Proposed: no, as on a real console. A test harness
user who wants a clean SD makes a new emulator.

Q2. Should raw states carry the SD after all, as an option? Proposed: not in phase 11; the file route already does.

Q3. Is 10 characters enough for keyboard text? The console name has room for 10. A longer route needs a core
patch to the keyboard applet; it would join the core wave if a requester needs it.

Q4. Phase number for the deferred host items (1113, 1114) versus the core wave (1108, 1111, 1112). Proposed:
host wave first (no rebuild), core wave second.

## 10. Out of this phase

- HOME button, registers, single step, breakpoints, watchpoints (core wave, D1).
- Right-eye image and mic from WAV (host wave, D1).
- Any core patch or core revision.
- Cheat editing at run time (the core reloads only on a new title id).
- Search over physical memory or the DSP's own memory.
- A memory map from `SET_MEMORY_MAPS` (D2).

## 11. Hours

| Part | Agent h |
|---|---|
| Plan + review + revision (opus) | 2.0 |
| L1 2.0, L2 2.5, L3 1.5, L4 1.5 | 7.5 |
| L5 2.5, L6 1.0 | 3.5 |
| L7 | 2.0 |
| R 1.0, F 1.0 | 2.0 |
| Total | 17.0 agent h, plus about 3 main-loop h (briefs, merges, PC runs, E2E) |

Booked to the phase item `1100-phase-11-feature-parity.md` (`hours:` key).

## 12. Where the claims were checked

Our code (this repo, at the phase 10 tip): `host/env.c:167` (memory maps only logged), `host/env.c:230`
(sensor interface refused, microphone at `:229`), `host/core.c:48` (`retro_reset` bound, no caller),
`host/input.c:174` (button ids 14 and 15, which hold L3/HOME, never sent), `host/api.c:398-401`,
`host/state.c:255/456`.

Core source: the pristine tree `dl/azahar-src/unpacked/azahar-unified-source-2126.2/` and the patched build tree
`dl/azahar-src/build-src/`. Checked there: `src/core/core.cpp:521-522` (cheat load), `src/core/cheats/cheats.cpp`,
`gateway_cheat.cpp:470`, `citra_libretro.cpp` (reset `:493-498`, memory maps `:309-367` sent from `:416`,
`retro_cheat_set` no-op `:750-752`), `src/input/input_factory.cpp:99-210`, `core_settings.cpp`,
`src/core/frontend/applets/swkbd.cpp`, `hle/service/cfg/cfg.cpp`, `cfg.h`, `arm_dynarmic.cpp`, `CMakeLists.txt`.
The research's line `environment.cpp:119` is only the wrapper; the map is built in `citra_libretro.cpp`.
