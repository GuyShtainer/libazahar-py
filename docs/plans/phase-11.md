# Phase 11: feature parity

Status: rev 1 (after the one opus review, `docs/reviews/phase-11-plan-review.md`, verdict go-with-fixes). Rev 1 is
the green light. Item: `docs/status/lazpy/1-in-progress/1100-phase-11-feature-parity.md`. Steps: laz-1101 ..
laz-1114 (`docs/status/lazpy/4-not-started/`).

Phase 11 closes the most-wanted gaps against libmgba-py and mGBA scripting, from the inventory in
`docs/research/feature-gap.md` (132 features, "Top 15 gaps to build, ranked"). It builds nine of the fourteen steps
with no core patch and no core rebuild. The five that need a core patch or a spike move to later phases (D1).

## Rev 1 changes

| Finding | What changed | Where |
|---|---|---|
| B1 gyro scaled by host frame time | accel gated exactly, gyro by sign and a band; gyro documented as not repeatable; a core-wave item to pin the scale | D6, L5a/L5b gates, section 6 step 6, section 10 |
| M1 two copies of every counter | search for a unique word the test app writes; the counter search expects the two known addresses | L1 gate, L3a, section 6 step 3 |
| M2 probe floods host.log | quiet host probe `azh_mem_probe` in ABI 7; a log-size test | D2, L2a, L1 gate |
| M3 size-then-save drains twice | one call into a host-owned buffer, plus a free call; reports the VBlanks the drain ran | D5, L2b |
| M4 dangling VkImage after reset | reset clears the image state; a shot before the next frame is refused | D4, L2a |
| M5 cheats and name stay in the workdir | our files carry a marker and are removed or restored when the argument is absent; a same-workdir gate | D7, D8, L3b gate |
| M6 keyboard text with `state=` | refused together; patch before boot when the file exists; second boot for a fresh workdir; patch in place | D8, L3b |
| M7 exit gate 4 had no baseline | test app hooks opt-in; golden digests recorded from phase 10 before wave 1 | section 1 gate 4, section 7 step 0, L3a |
| M8 merge is not deploy | deploy steps D1-D4 by the main loop: DLL from main on the PC, layout check, restage the live install, test app copies, CI skip rule | section 5 "Deploy steps", section 7 |
| M9 recipes cannot replay the new inputs | recipe header keys for cheats, keyboard text, motion; 15-field columns; a reset segment snapshots the SD | L7a, L7b |
| M10 no load policy | load policy section; `maclock.sh wait`; load-scaled timeouts; timing and RSS gates only under load 10 or on the PC | section 5 "Load policy", R7 |
| M11 L2 and L5 too big | L2 split into L2a and L2b, L5 into L5a and L5b, in sequence; PC builds moved out of lanes into deploy steps | section 5 table |
| m1 `AZH_E_STATE` | now `AZH_E_SAVESTATE` (-10) | D5, L2b |
| m2 Makefile path | root `Makefile:102-104` | section 4 |
| m3 ranks off by one | research ranks used | D1 |
| m4 who recreates the renderer | `do_load_game` and `System::Load`, not the first loop | D4 |
| m5 C reader takes 7 fields only | both readers specified for 15; neutral accel in all three places | D6, L5a, L5b |
| m6 exact inputs miss motion | the host serves sensor values from a copy taken at input poll | D6, L5a |
| m7 raw header used the ABI number | own `AZH_RAW_STATE_VERSION` | D5, L2b |
| m8 app hashed on every save | hash cached at boot | D5, L2b |
| m9 test_abi7.c cannot link api.c | raw header codec in a pure module in `TEST_SRC` and `WIN_TEST_SRC` | L2b |
| m10 no live protocol version | protocol number in session.json and status; mismatch says restart | L4 |
| m11 domain details | named runs, alias windows dropped, IO/VRAM/DSP out of default search, stock core refused | D2, D3, L1 |
| m12 cache drop on reset | L1 wires it (L2a merges before L1 starts) | L1 |
| m13 L5 and L6 share hunks | cheats and keyboard text are one lane (L3b); motion's boot argument lands later, in sequence | section 5 table |
| m14 failed reset | host phase DEAD, later calls `AZH_E_ORDER` | D4, L2a |
| m15 cheats with `state=` and reset | both gated; the cheat address comes from the ELF | D7, L3b |
| m16 test app must enable sensors | in L3a | L3a |
| m17 HOME reason overstated | HOME becomes a host-wave spike (swap mode Hold) | D1, item 1108 |
| m18 silent drops | phase 12 and core-wave list with reasons; the main loop retitles the phase item and adds a line to the handoff's waiting section | section 10 |
| m19 item files lack reasons | written into 1108 and 1111-1114 "Lessons and notes" | D1 |
| m20 main-loop estimate low | 6 h | section 11 |
| m21 wave 1 queues on one Mac lock | lanes code on fakes first; emulator gates queue; PC-able gates go to the PC in deploy steps | section 5 "Load policy" |
| m22 storage rows for E2E | `runs/p11-e2e/` row in the commit that creates it | section 6 |

## 0. Reading list (builders read only their lane's rows)

| What | Where | Why |
|---|---|---|
| The gap table and ranks | `docs/research/feature-gap.md`, summary + "Top 15" + the area table of your lane | names, costs, sources |
| The review | `docs/reviews/phase-11-plan-review.md`, the findings your lane names | why rev 1 says what it says |
| Rules | `docs/map/rules.md` | private words, storage rows, worktrees, push check |
| Commands | `docs/map/runners.md` | Mac lock, PC lock, PC copy limits, load rule |
| Phase 10 plan, sections 1, 5, 8 | `docs/plans/phase-10.md` | lane format and how risks are written |
| Host ABI and the C API | `host/azhost.h`, `docs/HOST-API.md` | every host lane |
| The Python API | `docs/USING.md` sections 2a, 2b, 10, 12a, 20 | every lane |
| Brief template | `docs/briefs/TEMPLATE.md` | the main loop writes each brief from it |

## 1. Exit gate

Phase 11 closes when all of these hold, on the Mac and on the Windows PC:

1. Each built feature has a Python API, a CLI form where section 3 says so, a live verb where it says so, a USING.md
   section, and an entry in USING section 20.
2. Each lane's planted faults turn its tests red, and the fixed code turns them green (section 5).
3. The full suite passes with `LAZ_REQUIRE_EMULATOR=1` on the Mac and on the PC, run from main after deploy D4.
4. Default runs do not change. Before wave 1 the main loop records golden digests (log lines minus time, PNG
   hashes) of a default test-app run from the phase 10 build and the phase 10 test app (section 7 step 0). A new
   test, `tests/python/test_p11_golden.py`, runs the same default run on the new build with the new test app and
   must match them. This works because every new test-app hook is opt-in (L3a).
5. The end-to-end proof (section 6) passes on both machines and its outputs are kept under `runs/p11-e2e/`.
6. The core stays at its phase 10 revision. No new core patch is merged in this phase.
7. Host ABI is 8 (7 for reset, the quiet probe and raw states, 8 for motion). An old Python refuses the new host
   and a new Python refuses an old host, with the existing clear error.
8. The PC live install runs the ABI 8 DLL and the phase 11 code (deploy D4), and the requester was told.
9. One opus as-built review has run. Its blockers are fixed.

## 2. Design decisions

### D1. What is in, what is deferred

Value is the research rank (`docs/research/feature-gap.md`, "Top 15"; rank 1, live memory, is laz-1008 and done)
and how many test harness users asked. Cost counts a core patch heavily: a core patch means a core rebuild on the
Mac (about 27 minutes under the Mac lock), a rebuild on the PC, a new core revision, state compatibility checks,
and a release audit before it ships (`docs/map/runners.md`, `docs/map/rules.md`).

In phase 11 (no core patch):

| Item | Rank | Feature | Where the work is | Why now |
|---|---|---|---|---|
| laz-1101 | 2 | memory domains | host probe (ABI 7) + Python | enables search; cheap |
| laz-1102 | 3 | memory search | Python | the top ask from scripting users |
| laz-1103 | 4 | reset | host (ABI 7) + Python | `retro_reset` is already bound |
| laz-1104 | 5 | in-memory states | host (ABI 7) + Python | fast branch-and-retry loops |
| laz-1105 | 6 | gyro and accelerometer | host (ABI 8) + Python | core already has a libretro motion device |
| laz-1106 | 7 | cheat file | Python | core already loads cheat files |
| laz-1107 | 8 | software keyboard text | Python | the core's keyboard answers with the console name, which we can set |
| laz-1109 | 10 | title info | Python | pure file parsing |
| laz-1110 | 11 | live batch parity | Python | small live gaps users hit |

Deferred (each reason is also written in the item's "Lessons and notes"):

| Item | Rank | Feature | Why deferred | When |
|---|---|---|---|---|
| laz-1108 | 9 | HOME button | Home and the screen-swap toggle are both on L3 (`citra_libretro.cpp:210-211`, `:258-290`). A host-only route may work: swap mode `Hold` (today `Toggle`, `host/options-default.txt:23`) plus a one-frame press, with the swapped frame dropped from crops. What HOME does under HLE with no Home Menu installed is not known. Needs a spike first. | Host wave (phase 12), spike first |
| laz-1111 | 12 | registers + single step | Needs a core patch to read and write the live CPU context (patch 0009 only copies thread pc/lr/sp/cpsr). Step needs the CPU loop to stop after one instruction under the JIT. | Core wave (phase 13), after a spike |
| laz-1112 | 13 | breakpoints + watchpoints | The JIT hands `BKPT` only to the GDB stub, and the GDB stub cannot build for libretro. A host hook needs a core patch and a spike (interpreter route, or patched code plus cache flush). | Core wave, after a spike |
| laz-1113 | 14 | right-eye image | Needs a spike on the side-by-side layout and its crop. No requester asked. | Host wave (phase 12) |
| laz-1114 | 15 | mic from WAV | The host refuses the microphone interface; feeding samples needs a timing design. No requester asked. | Host wave (phase 12) |

1111 and 1112 go together into one core revision with the gyro scale pin (D6) so the rebuild, state check and
release audit are paid once.

### D2. Memory domains come from a quiet probe, not from the core's memory map

The research says the core already sends a memory map and only the host must keep it. That is wrong for our use.
The core sends `SET_MEMORY_MAPS` once, at game load (`citra_libretro.cpp:416`, built in `setup_memory_maps`
`:309-367`), and our logs show only two descriptors: the stack window at `0x0FFFC000` (length `0x4000`) and VRAM at
`0x1F000000` (`docs/research/spike-2-real-scene.md:54`). The app image and the heap are mapped after load. Phase 3
already declined this route (`docs/plans/phase-3.md:478`).

So domains are found by probing. A normal read of an unmapped page fails through `mem_fail` (`host/mem.c:142-157`)
to `azh_fail`, which writes an ERROR line, so a page-by-page probe with `azh_read` would write about 150k lines.
L2a adds `azh_mem_probe(uint32_t addr, uint32_t pages, uint8_t *bitmap)` to `host/mem.c`. It calls the bound
`lazpy_read_memory` one byte per 4 KiB page and sets one bit per mapped page. A `-2` (unmapped) is the expected
answer there and is not logged. Only an unexpected code is logged, once per call. No core change: patch 0001
already returns `-2` per unmapped page (`citra_libretro.cpp:785-812`, `LazpyCheckRange`).

The windows come from `src/core/memory.h:188-255`: process image `0x00100000`, heap `0x08000000`, shared memory
`0x10000000`, linear `0x14000000`, New 3DS extra `0x1E800000`, VRAM `0x1F000000`, DSP `0x1FF00000`, config
`0x1FF80000`, shared page `0x1FF81000`, TLS `0x1FF82000`. The new linear window `0x30000000` aliases linear, so the
probe skips it (and the old linear alias of FCRAM). Each run of mapped pages is one domain, named by window plus a
suffix when one window holds several runs (`heap`, `heap.2`; the stack run inside the heap window is named
`stack`). Domains need the lazpy core; on the stock core `domains()` raises `NeedsLazpyCore`, as `Memory` does
today (`python/libazahar/memory.py:45`). The result is cached per frame count and dropped on run, load and reset.

### D3. Search is plain Python over chunked reads

`Memory.search` reads each domain in chunks of at most `AZH_MEM_MAX_LEN` (`host/azhost.h:47`, 64 MiB) with an
overlap of `width - 1` bytes, so a value that straddles two chunks is found once. Matching uses `bytes.find` in a
loop, or numpy when it is installed (numpy stays optional, `pyproject.toml`). Narrowing (`changed`, `unchanged`,
`increased`, `decreased`, `equal`) re-reads only the result addresses and compares with the last snapshot. A result
list has a limit (default 10000, mGBA's `limit` argument) and a `truncated` flag.

The default search covers the process image, heap, stack, shared memory, linear and TLS. VRAM, DSP, config and
the shared page are left out: a VRAM read flushes the rasterizer, and the others are IO-like. A caller can name
them with `domain=`. Each call reports `bytes_scanned`; search cost is judged by bytes, not seconds (R7).

### D4. Reset is the core's reset, with the boot guard and a clean image state

`host/core.c:48` loads `retro_reset` and nothing calls it (grep finds no caller; `host/api.c` calls only
`context_reset`). The core's `retro_reset` (`citra_libretro.cpp:525-530` in the patched tree) shuts the system
down, then `do_load_game` and `System::Load` load the game again and recreate the renderer (`:395-453`);
`first_run_loop` only registers the core thread id (`:301-303`). That path sends the same environment calls as
boot, so `azh_reset()` sets `azh_g.in_reset` around it, as boot does at `host/api.c:398-401`, and a boot-time
message failure is caught the same way (`host/env.c:80-96`).

The old renderer's image is freed by the shutdown, while the host still holds it (`host/vk.c:108-121` sets
`vk.img` and `img_valid`). So `azh_reset()` clears `img_valid` and the readback state first. A shot asked for
before the next frame returns `AZH_E_ORDER`. If the reload fails (`game_loaded` false), the host sets its phase to
DEAD and every later call returns `AZH_E_ORDER`; Python raises `BootError` from `reset()`.

The frame counters keep going (a reset is not a new session) and the run log gets a `reset` line. The SD card is
left as it is. A movie loaded with patch 0006 replays from its start, as on boot. The worker waits for reset with
the boot timeout (`boot_timeout`, default 300 s, `emulator.py:238`), not the per-call timeout, because it is a boot.

### D5. In-memory states: one serialize, a host-owned buffer, no SD

`retro_serialize_size` drains async work, runs VBlanks, serializes and caches the result
(`citra_libretro.cpp:724-742`); `save_core` (`host/state.c:255`) relies on that. Two host calls (size, then save)
would drain twice and let the guest run in between. So the API is one call that serializes once into a buffer the
host owns, and one call that frees it:

- `int azh_state_mem_save(void **buf, size_t *len, int32_t *frames_run)`: the blob plus a small header;
  `frames_run` is the VBlanks the drain ran, as the file route reports.
- `void azh_state_mem_free(void *buf)`.
- `int azh_state_mem_load(const void *buf, size_t len)`: uses `restore_core` (`host/state.c:456`) on a buffer the
  caller owns.

The header has its own version, `AZH_RAW_STATE_VERSION 1`, next to `AZH_STATE_META_ABI` (`host/azhost.h:11`), so
the ABI bump to 8 does not refuse raw bytes saved under ABI 7. It holds: magic, raw version, frame total, vblank
count, the app's SHA-256 and the core version. The app is hashed once at boot and the hash is cached (today
`write_meta`, `host/state.c:296`, hashes on every save). The header codec is a pure module, `host/rawstate.c`, so
the host unit tests can link it.

Raw states do not snapshot or restore the SD card. A raw state loaded after the app wrote to the SD gives the old
RAM with the new SD; USING says this plainly. A save drains, so guest time advances by `frames_run`; USING says
that too. States are about 160 to 200 KB (measured on `runs/d-pytest/*.state`), so the pipe carries them as bytes.
A raw state from another app, another core version or a bad buffer is refused with `AZH_E_SAVESTATE` (-10,
`host/azhost.h:13-16`).

### D6. Motion goes through the libretro sensor interface, off by default; gyro is not repeatable

The core reads motion from a libretro motion device (`src/input/input_factory.cpp:99-210`), only when the option
`citra_enable_motion` is enabled (`core_settings.cpp:1115-1126`). Our default profile has it disabled
(`host/options-default.txt:34`), and the host refuses `GET_SENSOR_INTERFACE` (`host/env.c:230`). So default runs
use the core's emulated motion and stay exactly as they are.

When a run passes `motion=True` (or any `Motion` input), Python adds `citra_enable_motion=enabled`, and the host
answers `GET_SENSOR_INTERFACE`. The input record grows from 9 to 15 ints (`host/azhost.h:30-40`): accel x, y, z in
milli-g and gyro x, y, z in milli-degrees per second. The core converts gyro from radians per second, so the host
returns radians per second. The neutral value is accel `(0, 0, -1000)` and gyro zero. It is set in three places:
Python `Held` (`inputs.py:77`), the C script reader, and the host's initial held record (today zeroed by the memset
at `host/input.c:108`, which would mean 0 g).

Two readers take 15 fields: the C script reader (today 7 fields only, `host/azhost.h:31`, `host/input.c:257-279`)
and Python `parse_script` (7 or 9 today, `_cli.py:52`). Both keep their current forms.

Exact inputs do not latch sensors (`environment.cpp:220-280` covers joypad, analog and pointer). The host serves
sensor values from a copy it takes in its input-poll callback, the same moment the core latches the rest, so they
hold across a frame.

Gyro is not repeatable. HID multiplies gyro by `GetLastFrameTimeScale()` (`hle/service/hid/hid.cpp:403-409`),
which comes from the wall clock (`core/perf_stats.cpp:104-106`, `:194-198`). A headless run is not at 60 Hz and
its speed varies under load, so the guest sees a different gyro value each run. Accel has no such scale (coef 512,
`hid.cpp:86`, cast to s16 at `:351-360`). So: accel is gated exactly (input milli-g times 512 / 1000, cast to s16);
gyro is gated by sign, non-zero, and a band of 0.2x to 5x the 60 Hz value, which still catches the 57x
degrees-for-radians fault. USING and the recipe notes say gyro replays only roughly. A core-wave item pins the scale
to 1.0 when exact inputs are on (section 10).

### D7. Cheats are a file placed before boot, removed when not asked for

The core loads `{cheats dir}/{title id as 16 upper-case hex digits}.txt` when the game loads
(`src/core/core.cpp:515-522`, file name in `src/core/cheats/cheats.cpp:81-104`, `CheatsDir` from
`common/file_util.cpp:1028`). A `.3dsx` has no program id, so its title id is 0 and the file is
`0000000000000000.txt`. The cheat engine keeps the loaded title id and returns early on the same id, so a reset does
not reload an edited file. A state load reconnects the engine (`core.cpp:996`). Cheats run every 50,000,000 ticks
(`cheats.cpp:18`, about 0.19 s), not every frame. An enabled cheat needs the `*citra_enabled` line
(`gateway_cheat.cpp:470`); our writer adds it.

The Python layer takes `cheats=` (a file path or a list of Gateway code lines), works out the title id, and writes
the file under `<workdir>/sys/Azahar/cheats/` before boot, with a first comment line `* libazahar-py cheats` as
our marker. `<workdir>/sys/` is kept between runs (`emulator.py:219-231`), so when `cheats=None` Python removes a
cheat file that carries our marker, and leaves (and warns about) one that does not. No host change.
`retro_cheat_set` is a no-op in the core (`citra_libretro.cpp:750-752`), so the bound `cheat_set`
(`host/core.c:53-54`) stays unused.

### D8. Keyboard text is the console name, patched in place

The core's software keyboard (`src/core/frontend/applets/swkbd.cpp:149-168`) answers every request with the
console user name from the CFG save, then validates it (`:122-139`). So setting the text means setting that name.
The CFG module reads its save once, at service start (`hle/service/cfg/cfg.cpp:967-1023`, module at `:1049`), and
every savestate carries the CFG buffer (`cfg.cpp:45-52`), so a loaded state brings its own name back.

- `keyboard_text` with `state=` is refused with a clear `ArgumentError` (the state's name would win).
- When `sys/Azahar/nand/data/000…0/sysdata/00010017/00000000/config` exists, Python patches block `0xA0000` before
  boot (UTF-16LE, 10 characters at most, zero padded, `cfg.h:131-137`). No reset needed.
- In a fresh workdir the file does not exist yet. Python boots once, closes, patches the file the core wrote, and
  boots again. No dependency on reset.
- The block is patched in place. The file is never deleted to regenerate it: `FormatConfig` (`cfg.cpp:927-960`)
  draws a new random console id.
- The original block is saved next to the file (`config.lazpy-orig`). When `keyboard_text=None`, Python restores it
  if it exists, so a later default run sees `AZAHAR` again.

The format was checked on a real config file: block table from offset 4, entries `{u32 id, u32 offset, u16 size,
u16 flags}`, block `0xA0000` size 28 holding `AZAHAR`. One text per boot. Text the app's keyboard rejects leaves the
app waiting; Python refuses empty text and more than 10 characters, the run's frame timeout ends a stuck run, and
USING says the rest is up to the app.

### D9. Title info is a file parser

`title_info(path)` reads a `.3dsx` (44-byte header, SMDH at the offset the extended header gives) or an SMDH file,
and returns short title, long title, publisher (English entries) and the title id when the file has one. `.cia` and
`.3ds`/`.cci` NCCH are best effort: title id and product code from the NCCH header, titles from the ExeFS icon when
present. The test app's `.3dsx` was parsed by hand: SMDH at `0x22370`, size `0x36c0`, short title
`lazpy test app`. The emulator also shows it as `Emulator.title` (mGBA `Core.game_title`).

### D10. Lane boundaries over shared files

Shared files: `python/libazahar/_worker.py` (op table `:136-138`), `emulator.py`, `_cli.py`, the live files. The
lane table orders the lanes so that no two lanes running at once edit the same hunk. A one-line join in the op
table is done by the main loop at merge. Lanes never edit `python/libazahar/__init__.py` or USING section 20; the
main loop adds exports and reference rows at merge. Each lane adds its own USING section only.

## 3. Command line and API

Names follow libmgba-py and mGBA where one exists (cited from the gap table).

| Item | Python | CLI | Live verb | USING |
|---|---|---|---|---|
| 1101 | `emu.memory.domains()` returns `MemoryDomain(name, base, size)` list; `emu.memory.domain(name)` (mGBA `listMemoryBlocks`, `MemoryDomain:base/bound/size/name`) | `python -m libazahar run APP --domains` prints them | `live domains NAME` | 12a, new part "Domains" |
| 1102 | `emu.memory.search(value, width=4, domain=None, limit=10000)` returns `SearchResults` (`.addresses`, `.truncated`, `.bytes_scanned`); `results.narrow("changed"\|"unchanged"\|"increased"\|"decreased"\|"equal", value=None)` (libmgba-py `Memory.search(value, type, flags, limit, old_results)`, `MemorySearchResult`) | none (search keeps state between calls; use live) | `live search NAME VALUE [--width W] [--domain D]`, `live search NAME --narrow OP [VALUE]` | 12a, new part "Search" |
| 1103 | `emu.reset()` (libmgba-py `Core.reset`, mGBA `emu:reset`) | none | `live reset NAME [--shot]` | new 10b "Reset and in-memory states" |
| 1104 | `emu.save_raw_state() -> bytes`, `emu.load_raw_state(data)` (libmgba-py `Core.save_raw_state/load_raw_state`, mGBA `emu:saveStateBuffer/loadStateBuffer`) | none | none (live keeps file states) | 10b |
| 1105 | input item `Motion(accel=(x, y, z), gyro=(x, y, z))` in `emu.set_input` and `run(inputs=)`; `Emulator(motion=True)` (mGBA `setRotationCallbacks`, `readTiltX/Y`, `readGyroZ`) | input script 15-field line; `run --motion` | step `motion AX AY AZ GX GY GZ N`; `live start --motion` | new 6b "Motion" |
| 1106 | `Emulator(cheats=path_or_lines)` (libmgba-py `Core.autoload_cheats`, mGBA `cheatDevice`) | `run --cheats FILE` | `live start --cheats FILE` | new 14a "Cheats and keyboard text" |
| 1107 | `Emulator(keyboard_text="...")` | `run --keyboard-text TEXT` | `live start --keyboard-text TEXT` | 14a |
| 1109 | `libazahar.title_info(path) -> TitleInfo`; `emu.title` (libmgba-py `Core.game_title/game_code`, mGBA `emu:getGameTitle/getGameCode`) | `python -m libazahar info APP` | title in `session.json` and `live list` | 2a, new part "info" |
| 1110 | none | none | steps `until FILE TEXT N` (last step only), `drag X1 Y1 X2 Y2 N`; `live do --audio`; `live threads NAME` | 2b |

## 4. Files

| File | Lanes | Change |
|---|---|---|
| `host/mem.c` | L2a | `azh_mem_probe` (quiet) |
| `host/api.c` | L2a | `azh_reset` next to boot `:380-405`; DEAD phase on a failed reload |
| `host/vk.c` | L2a | clear `img_valid` and readback state on reset |
| `host/state.c`, `host/rawstate.c` (new, pure) | L2b | `azh_state_mem_save/free/load` reusing `save_core` `:255`, `restore_core` `:456`; header codec; cached app hash |
| `host/azhost.h` | L2a, L2b, L5a | ABI 7 (L2a), 8 (L5a) at `:9`; `AZH_RAW_STATE_VERSION` (L2b); decls near `:101-125`; record `:30-40` (L5a) |
| `host/azh_internal.h`, `host/libazhost.exports` | L2a, L2b, L5a | new symbols; the Windows `.def` is made from the exports file (root `Makefile:102-104`) |
| root `Makefile` | L2b | `host/rawstate.c` into `TEST_SRC` (`:56`) and `WIN_TEST_SRC` (`:119`) |
| `host/env.c`, `host/input.c`, `host/azhost_main.c`, `host/run.c` | L5a | sensor interface (`env.c:230`); 15-int record, reader, neutral accel (`input.c:108`, `:174`, `:257-279`) |
| `python/libazahar/_abi.py`, `_host.py` | L2a, L2b, L5b | ABI number `:53`, record size `:58`, prototypes `:14-32` |
| `python/libazahar/_worker.py` | L2a, L2b, L1 | ops `reset`, `probe` (L2a), `raw_save`, `raw_load` (L2b); op table `:136-138` |
| `python/libazahar/memory.py` | L1 | `domains`, `domain`, `search`, `SearchResults`, `MemoryDomain` |
| `python/libazahar/emulator.py` | L2a, L2b, L1, L3a, L3b, L5b | `reset` (L2a); raw states after `load_state` `:663` (L2b); cache drop (L1); `title` (L3a); `cheats=`, `keyboard_text=` in `__init__` `:238`, `_boot` `:302` (L3b); `motion=` and the input hunk near `set_input` `:600` (L5b) |
| `python/libazahar/title.py` (new) | L3a | SMDH, 3DSX, NCCH parsing |
| `python/libazahar/_cheats.py`, `_cfg.py` (new) | L3b | cheat file writer and remover; CFG block reader, patcher, restorer |
| `python/libazahar/inputs.py` | L5b | `Motion` item, neutral accel in `Held` `:77`; `apply_item` `:140`, `fold` `:158`, `:189` |
| `python/libazahar/_cli.py` | L3a, L3b, L5b | `info` (L3a); `run --cheats`, `--keyboard-text` (L3b); `--motion`, 15-field `parse_script` `:52` (L5b) |
| `python/libazahar/_live_steps.py` | L4, L5b, L7b | `until`, `drag` (L4); positional `Held` fix (L5b); `motion` step (L7b); verbs `:123-180` |
| `python/libazahar/_live_holder.py`, `live.py`, `_live_recipe.py` | L4, L7a, L7b | protocol number, `threads` (L4); `domains`, `search`, `reset` (L7a); start flags and recipe keys (L7b); `_dispatch` `:489-494`, `_new_segment` `:305`, `_run_verb` `:774-818` |
| `testapp/source/main.c`, `control.c` | L3a | opt-in hooks (control keys `cheatword`, `kbd`, `motion`) |
| `tools/maclock.sh`, `tests/maclock_test.sh` | main loop, step 0 | `wait LANE MAX_S` subcommand |
| `docs/USING.md`, `docs/HOST-API.md` | all | own section each |
| `tests/python/test_p11_*.py`, `tests/host/test_abi7.c`, `test_rawstate.c`, `test_motion.c` (new) | per lane | the lane's tests |

## 5. Lanes

Common rules (as phase 10):

- Builders are sonnet. Each lane has a brief from `docs/briefs/TEMPLATE.md`, its own worktree
  `.claude/worktrees/<lane>`, and a storage row in `docs/storage/in-use.tsv` for the worktree, its `runs/` folder and
  `/tmp/libazahar-py-<lane>-report.md`. About 100 tool calls per lane. A split lane (L2a/L2b, L5a/L5b) reuses its
  worktree with a fresh brief after the first part merges.
- Lanes commit on their branch. The main loop merges, adds the `__init__.py` exports and USING section 20 rows.
- Lanes do not build the Windows DLL or touch the PC live install. The deploy steps below do that from main. A lane
  whose code is Windows-sensitive (paths, file locks) names the PC test the deploy step must run.
- Every lane writes its planted faults first, shows them red, then fixes.

### Load policy (the Mac sits near load 90 from other sessions)

- Lanes write and test against the fakes first (`tests/python/fakeworker.py`, `fakeholder.py`, `fakeemu.py`); the
  emulator gates come last, in one batch.
- Emulator runs take the Mac lock. `tools/maclock.sh take` exits 1 when the lock is held, so step 0 adds
  `maclock.sh wait LANE MAX_S`, which retries every 30 s up to MAX_S (default 3600) and then exits 1. Lanes use
  `wait`, so four wave 1 lanes queue instead of failing. Expect wave 1's emulator gates to run in sequence.
- Timeouts in lane tests scale by the 1-minute load: factor `max(1, load / 8)`, capped at 10, read once per test
  session in `tests/python/conftest.py`. Reset waits use `boot_timeout` (D4).
- Timing and RSS gates (L2a reset loop, L2b raw loop, R7 search bytes per second) run only when the 1-minute load
  is under 10 (`docs/map/runners.md`), or on the PC in the deploy step. A lane on a loaded Mac marks them
  "deferred to deploy" in its report; the deploy step runs them on the PC and they stay part of the lane's gate.
- The PC keeps its rules: the PC lock (`D:/lazpy/p8/pc.lock`), at most 2 copies, free RAM checked first, one job at
  a time (`docs/map/runners.md`).

### Deploy steps (main loop, after merges)

Each deploy step runs from merged main and is gated before the next wave starts.

- D1, after L3a merges: build the test app on the Mac (`make testapp`, `docs/map/runners.md:11`); copy
  `build/testapp.3dsx` and its ELF into the Mac worktrees of the next wave and to the PC lane folders. Tests that need
  the new hooks skip with the reason "test app without phase 11 hooks" when the hooks' control keys are not
  answered, so CI (which fetches the released test app, `.github/workflows/macos-live.yml:32`,
  `test-windows-live.yml:50`, `tools/fetch.sh --testapp`) stays green. The fetch pin moves to a test app with the
  hooks at the phase release, not before.
- D2, after L2b merges (ABI 7): on the PC, build the DLL from main (llvm-mingw, MSYS2 `bash -l`, tar over ssh), run
  the layout check (`check_layout`, `python/libazahar/_abi.py:241`) as its gate, run the wave 1-2 tests that need the
  emulator with `LAZ_REQUIRE_EMULATOR=1`, and run the deferred timing and RSS gates. Then restage the PC live install
  (`tools/win/stage_live.py stage`, then `install` through the locked-install route in `runs/p8/bin/pc`, as the
  handoff records for phase 10) and tell the requester the new DLL hash and that ABI 7 needs the matching Python.
- D3, after L5b merges (ABI 8): the same as D2 for ABI 8, plus the motion tests on the PC.
- D4, after F merges: the same as D2, final. Then the full suite on both machines and the E2E proof.

| Lane | Items | Model | Worktree | Wave | Waits for | Machine | Agent h |
|---|---|---|---|---|---|---|---|
| L2a `p11-host7` part 1 | 1103 reset, 1101 quiet probe | sonnet | `.claude/worktrees/p11-host7` | 1 | step 0 | Mac | 1.5 |
| L3a `p11-app` | 1109 title info, test app hooks | sonnet | `.claude/worktrees/p11-app` | 1 | step 0 | Mac | 1.5 |
| L4 `p11-live` | 1110, live protocol number | sonnet | `.claude/worktrees/p11-live` | 1 | step 0 | Mac | 1.5 |
| L1 `p11-mem` | 1101 domains, 1102 search | sonnet | `.claude/worktrees/p11-mem` | 2 | L2a merged | Mac | 2.0 |
| L2b `p11-host7` part 2 | 1104 raw states | sonnet | `.claude/worktrees/p11-host7` | 2 | L2a merged | Mac | 1.5 |
| L3b `p11-bootx` | 1106 cheats, 1107 keyboard text | sonnet | `.claude/worktrees/p11-bootx` | 2 | L3a merged, D1 | Mac | 1.5 |
| L5a `p11-motion` part 1 | 1105 host side | sonnet | `.claude/worktrees/p11-motion` | 3 | D2 | Mac | 1.5 |
| L7a `p11-live2` part 1 | live verbs domains, search, reset, title | sonnet | `.claude/worktrees/p11-live2` | 3 | L1, L4, L3b merged | Mac | 1.5 |
| L5b `p11-motion` part 2 | 1105 Python and CLI | sonnet | `.claude/worktrees/p11-motion` | 4 | L5a merged | Mac | 1.5 |
| L7b `p11-live2` part 2 | motion step, start flags, recipe keys | sonnet | `.claude/worktrees/p11-live2` | 5 | L5b, L7a merged, D3 | Mac | 1.0 |
| R | as-built review | opus | read-only | after L7b | all | Mac | 1.0 |
| F | fixes from R | sonnet | `.claude/worktrees/p11-fix` | after R | R | Mac | 1.0 |

Parallel sets (no shared hunks): wave 1 L2a + L3a + L4; wave 2 L1 + L2b + L3b (L1 edits `memory.py` and the cache
drop, L2b the raw methods after `load_state`, L3b `__init__`/`_boot`/`_cli` run flags; the op-table lines are
joined at merge); wave 3 L5a + L7a (host C files versus live files). L5b and L7b run alone: L5b edits
`_live_steps.py`, `emulator.py` boot args and `_cli.py`, which L7b then builds on. The Mac lock serializes emulator
gates in every wave (load policy). No lane needs the PC; deploy steps D2-D4 do.

First usable cut: after wave 2 and D2, a test harness user has reset, domains, search, raw states, cheats,
keyboard text and title info, on the Mac and in the PC live install's batch API.

### L2a `p11-host7` part 1: reset and the quiet probe (1103, 1101 probe)

Anchors: `host/core.c:48` (`retro_reset` bound); `host/api.c:398-401` (boot guard), boot `:380-405`;
`host/env.c:80-96` (message in reset); `host/vk.c:108-121` (`img_valid`); `host/mem.c:142-157` (`mem_fail`),
`azh__mem_bind` `:44-81`; `host/azhost.h` ABI `:9`, decls `:101-125`; `host/libazhost.exports`;
`python/libazahar/_abi.py:53`; `_host.py:14-32`; `_worker.py:136-138`; `emulator.py:663`.

Commits:
1. `azh_reset()`: clear image state, `in_reset` guard, counters kept, `reset` log line, DEAD phase on a failed reload.
2. `azh_mem_probe(addr, pages, bitmap)`, quiet on `-2`. ABI 7, exports, `_abi.py`, `_host.py`.
3. Worker ops `reset` (waits `boot_timeout`) and `probe`; `Emulator.reset()`; fake worker ops.
4. `tests/host/test_abi7.c` (ABI number, exports list), HOST-API.md, USING 10b part "Reset".

Planted REDs:
- `azh_reset` without the `in_reset` guard: a planted boot-time failure is not reported as a boot failure.
- `img_valid` not cleared: a shot right after reset is not refused (it must return `AZH_E_ORDER`).
- The probe logs each unmapped page: host.log grows by more than 20 lines over a full-window probe.
- A failed reload leaves the phase RUNNING.

Gate: reset, then 120 frames, gives the same test app log lines (minus time) as a fresh boot for 120 frames; a shot
right after reset raises `HostError` (code `AZH_E_ORDER`), a shot after one frame works; a full probe adds under 20 lines to host.log and
finds the heap and stack. Timing/RSS: 10 resets, RSS growth under 50 MB (load rule; else deferred to D2).

### L3a `p11-app`: title info and the test app hooks (1109)

Anchors: `testapp/Makefile:16` (title), `:51-53` (SMDH); `testapp/source/main.c` `g_record` `:25`,
`g_heap_record` `:26`, `put_event` `:51`, `run_events` `:160`; `testapp/source/control.c` key parser (`draw` `:53`,
`stencil` `:76`); `_cli.py` subparsers `:427-456`; `emulator.py:238`.

Commits:
1. `title.py`: 3DSX + SMDH parser, NCCH best effort. `title_info`, `TitleInfo`, `Emulator.title`.
2. `info` subcommand. USING 2a part "info".
3. Test app hooks, all opt-in by control key so a default run is byte-equal to phase 10:
   - `cheatword`: a global `g_cheat_word` initialised to `0x1A2B3C4D` (a value no record field holds), logged every
     30 frames; L3b's cheat writes it and L1's search finds it once. Its address comes from the ELF.
   - `kbd`: opens the software keyboard once and logs the returned text.
   - `motion`: calls `HIDUSER_EnableAccelerometer` and `HIDUSER_EnableGyroscope`, then logs raw accel and gyro
     every 10 frames.
   Build with `make testapp` on the Mac.

Planted REDs:
- The SMDH offset read from the wrong header field: title empty.
- A hook active without its control key: the golden test (`test_p11_golden.py`) fails.
- The motion hook without the enable calls: logged values stay zero.

Gate: `title_info(build/testapp.3dsx).short_title == "lazpy test app"`; each hook logs when its key is set and the
golden test passes with no key. D1 copies the app.

### L4 `p11-live`: live batch parity (1110)

Anchors: `python/libazahar/_live_steps.py` `_Builder` `:93`, `touch` `:112`, `_step` `:123`, verbs `:141-180`
(unknown step error `:180`); `_live_holder.py` `_dispatch` `:489-494`, `_do` `:667`, run call `:531`; `live.py`
`_run_verb` `:774-818`, `add_parser` `:862`; `emulator.py` `threads` `:670`.

Commits:
1. Step `until FILE TEXT N`: run up to N frames and stop when the SD file holds TEXT (the existing stop rule).
   Last step only.
2. Step `drag X1 Y1 X2 Y2 N`: touch moves in a straight line over N frames, then lifts.
3. `live do --audio` saves the segment's WAV next to its shots; `live threads NAME`.
4. Live protocol number: `LIVE_PROTOCOL = 2` in session.json and the status reply; a client that sees a lower
   number on an op it needs says "restart the session: it runs older code". USING 2b rows.

Planted REDs:
- `drag` ends one pixel short of the end point.
- `until` in the middle of the step list is accepted.
- The WAV header size field counts the header.
- A session with protocol 1 gets "unknown op" instead of the restart message.

Gate: `tests/python/test_p11_live_steps.py` with the fake holder; one live test drags across the test app's touch
area and the app log shows both end points; `until` stops on a test app log line.

### L1 `p11-mem`: memory domains and search (1101, 1102), after L2a

Anchors: `python/libazahar/memory.py` `Memory` `:45`, `read` `:81`, `write` `:90`, width views `:53`;
`emulator.py` `memory` `:361`, `_memory_request` `:367`, `run` `:377`, `load_state` `:663`, `reset` (L2a);
`_abi.py:75` (`AZH_MEM_MAX_LEN`); D2 and D3.

Commits:
1. `Memory.domains()`, `Memory.domain(name)` from the `probe` op: window list, alias skip, run naming, stock core
   refused; cache dropped on run, load and reset.
2. `Memory.search` and `SearchResults.narrow`, chunked with overlap; default domains per D3; numpy path.
3. `run --domains`; USING 12a parts "Domains" and "Search".

Planted REDs:
- The probe walk stops one page short: the stack run `0x0FFFC000` + `0x4000` loses its last page.
- No chunk overlap: a 4-byte value across a chunk edge (fake memory) is not found.
- `narrow("changed")` compares with the first snapshot, not the last one.
- More than `limit` results without `truncated`.
- The cache survives a reset: `domains()` after reset returns the stale list (fake).

Gate: with the `cheatword` hook, a search for `0x1A2B3C4D` gives exactly one address, equal to the ELF symbol
`g_cheat_word`. A search for the frame counter, narrowed twice over 30 frames, gives exactly the set
{`&g_record.frame` from the ELF, the heap copy at the address the test app logs at start}. The domain list includes
heap and VRAM, and has no alias duplicates. A full default search adds under 20 lines to host.log.

### L2b `p11-host7` part 2: in-memory states (1104), after L2a

Anchors: `host/state.c` `save_core` `:255`, `write_meta` `:296`, `azh__state_save` `:336`, `restore_core` `:456`,
`restore_apply` `:482`; `host/azhost.h:11` (`AZH_STATE_META_ABI`), `:13-16` (errors); root `Makefile:56`, `:119`;
`emulator.py` `save_state` `:653`, `load_state` `:663`; D5.

Commits:
1. `host/rawstate.c` (pure): header encode/decode, `AZH_RAW_STATE_VERSION 1`; `tests/host/test_rawstate.c`; into
   `TEST_SRC` and `WIN_TEST_SRC`.
2. App hash cached at boot; `write_meta` uses the cache.
3. `azh_state_mem_save(void **, size_t *, int32_t *)`, `azh_state_mem_free`, `azh_state_mem_load`; exports.
4. Worker ops `raw_save`, `raw_load`; `Emulator.save_raw_state()`, `load_raw_state()`; HOST-API.md; USING 10b part
   "In-memory states" (no SD, a save drains).

Planted REDs:
- Raw load does not restore the frame counters: the frame total after load differs from the file-state route.
- A raw state from another app (different SHA-256) is accepted.
- A truncated buffer crashes instead of `AZH_E_SAVESTATE`.
- The header stores `AZH_ABI_VERSION`: a test that bumps the ABI constant refuses an old raw state.
- The save drains twice (a size call before the save): `frames_run` differs from the file route at the same frame.

Gate: after `load_raw_state`, 60 frames give the same PNG hashes and log as after `load_state` of a file saved at
the same frame; `frames_run` equals the file route's. Timing/RSS: 100 raw save/load cycles, RSS growth under 20 MB
(load rule; else deferred to D2).

### L3b `p11-bootx`: cheat file and keyboard text (1106, 1107), after L3a and D1

Anchors: `emulator.py` SD path `:219-231`, `__init__` `:238`, `_boot` `:302`; `_cli.py` run parser `:430-440`;
D7 and D8.

Commits:
1. `_cheats.py`: write `{TITLEID:016X}.txt` with our marker and `*citra_enabled`; remove our file when
   `cheats=None`, warn on a foreign one. `Emulator(cheats=)`, `run --cheats`.
2. `_cfg.py`: block table reader, in-place patch of `0xA0000`, save and restore of the original block.
3. `Emulator(keyboard_text=)`: refuse with `state=`; patch before boot when the file exists; boot, close, patch,
   boot for a fresh workdir; restore when `None`. `run --keyboard-text`.
4. USING 14a.

Planted REDs:
- The cheat file name in lower-case hex.
- A cheat without the enabled line: the target word does not change.
- `cheats=None` leaves our old file: the same-workdir gate fails.
- Text not zero padded: `ASH` over `AZAHAR` reads back `ASHHAR`.
- 11 characters accepted; `keyboard_text` with `state=` accepted.
- The config file deleted and regenerated: the console id changes.

Gate:
- A cheat that writes `g_cheat_word` (address from the ELF) shows the new value in the log within 60 frames.
- The same cheat with `state=` (a state saved before the cheat existed) also applies within 60 frames after load.
- After `reset()` an edited cheat file is not reread; the old cheat stays (documented core behaviour).
- The `kbd` hook logs the given text, in a fresh workdir and in a reused one.
- Same-workdir gate, for each feature: run with it, then run without it in the same workdir; log and PNG hashes
  equal a clean default run, and the console id is unchanged.
- Windows-sensitive: the cheat folder and the NAND config path. D2 runs both gates on the PC.

### L5a `p11-motion` part 1: host side (1105), after D2

Anchors: `host/env.c:230` (sensor refused), switch `:198-243`; `host/input.c:108` (memset), `:174`, `:257-279`
(script reader); `host/azhost.h:30-40` (`AZH_INPUT_INTS` 9), `:31`; `host/azhost_main.c`; `host/run.c`;
`host/options-default.txt:34`; D6.

Commits:
1. Host answers `GET_SENSOR_INTERFACE`; `set_sensor_state` returns true; `get_sensor_input` reads a copy taken in
   input poll.
2. Record 9 to 15 ints, ABI 8; neutral accel z -1000 in the initial held record; the C script reader takes 7, 9 or
   15 fields; the api.c constant rows.
3. `tests/host/test_motion.c`; HOST-API.md.

Planted REDs:
- Gyro returned in degrees per second (the core converts again).
- Accel x and y swapped.
- Neutral accel z is 0 in the initial record.
- A 14-field script line accepted.

Gate: host unit tests green; `azhost --inputs` with a 15-field script and `citra_enable_motion=enabled` makes the
`motion` hook log accel exactly (milli-g times 512 / 1000, s16) and gyro with the right sign, non-zero, within
0.2x-5x of the 60 Hz value; a 7-field script runs as before.

### L7a `p11-live2` part 1: live verbs for domains, search, reset, title, after L1, L4, L3b

Anchors: `_live_holder.py` `_dispatch` `:489-494`, `_new_segment` `:305`, `_peek` `:599-617`; `live.py`
`_run_verb` `:774-818`, `add_parser` `:862`; `_live_recipe.py`.

Commits:
1. `live domains NAME`; `live search NAME ...` with results kept in the holder between calls.
2. `live reset NAME [--shot]`: snapshots the SD the way a state segment does, then starts a new recipe segment that
   replays from that snapshot; `--shot` takes the shot after one frame (D4).
3. Title in `session.json` and in `live list`. USING 2b rows.

Planted REDs:
- `live reset` does not start a segment: the recipe replay ends at the wrong frame.
- The reset segment has no SD snapshot: a replay after the app wrote a file differs.
- Search results lost between two `live search` calls.

Gate: a live session searches, narrows and resets; `live recipe` replays to the same PNG hashes, including across
the reset.

### L5b `p11-motion` part 2: Python and CLI (1105), after L5a

Anchors: `_abi.py:58` (record size); `inputs.py` `Held` `:77`, `apply_item` `:140`, `fold` `:158`, `:189`;
`_cli.py` `parse_script` `:52`; `emulator.py` `set_input` `:600`, `__init__` `:238`; `_live_steps.py` (positional
`Held`).

Commits:
1. `Motion` item, neutral accel in `Held`, record packing to 15 ints.
2. `Emulator(motion=True)` adds `citra_enable_motion=enabled`; `run --motion`; `parse_script` takes 15 fields.
3. Fix positional `Held` use in `_live_steps.py`. USING 6b (with "gyro is scaled by host frame time and is not
   repeatable").

Planted REDs:
- Neutral accel z 0 in `Held`.
- A 9-field script line packed with motion garbage instead of neutral.
- `motion=True` without the option: the core keeps its emulated motion.

Gate: with `motion=True` and a held `Motion`, the hook logs accel exactly and gyro by sign and band; with no
motion argument the golden test passes; a 9-field script still runs.

### L7b `p11-live2` part 2: motion step, start flags, recipe keys, after L5b, L7a, D3

Anchors: `_live_steps.py` verbs `:123-180`; `_live_holder.py:305` (`_new_segment` header keys and column line);
`_live_recipe.py` (replay argv); `live.py` `_run_verb` start branch `:777-783`.

Commits:
1. Step `motion AX AY AZ GX GY GZ N`.
2. `live start --motion`, `--cheats FILE`, `--keyboard-text TEXT`.
3. Recipe header keys `motion`, `cheats` (the file copied into the session folder), `keyboard-text`; columns widened
   to the 15-field record; `_live_recipe.py` turns them into replay argv. The drain note says gyro replays roughly.

Planted REDs:
- `--cheats` passed but the file written after boot.
- The recipe drops `keyboard-text`: the replay's `kbd` log differs.
- Columns stay 9 wide: a motion row replays as neutral.

Gate: start with `--cheats` and `--keyboard-text`, hold a motion step, then `live recipe` replays to the same PNG
hashes and the same accel log lines; gyro lines match by sign.

## 6. End-to-end proof

One script, `tests/p11_e2e.py`, run on the Mac and on the PC after D4. Outputs go to `runs/p11-e2e/<machine>/`; the
commit that first creates the folder adds its row to `docs/storage/in-use.tsv` (size, keep until the phase 11
release, then delete).

1. `title_info` on the test app.
2. Boot with `cheats=` and `keyboard_text="LAZPY"`; check `g_cheat_word` and the `kbd` text in the log.
3. `domains()`, then `search` for `g_cheat_word`'s new value: one address, equal to the ELF symbol. Search the frame
   counter and narrow twice: exactly the two known addresses.
4. `save_raw_state`, run 60 frames, shot A; `load_raw_state`, run 60 frames, shot B; A equals B.
5. `reset`, run 120 frames, compare the log with a fresh boot.
6. With `motion=True`, hold a tilt: accel logged exactly, gyro by sign and band.
7. A live session doing the same in verbs, then `live recipe` replays to the same hashes.
8. A default run in the same workdir afterwards matches the golden digests.

## 7. Staging

0. Before wave 1 (main loop): record the golden digests from the phase 10 build and test app into
   `tests/data/p11-golden.json`; add `maclock.sh wait` with its test; write the briefs.
1. Wave 1: L2a, L3a, L4. Merge L3a first, then D1.
2. Wave 2: L1, L2b, L3b. Then D2 (ABI 7 to the PC live install).
3. Wave 3: L5a, L7a.
4. Wave 4: L5b. Then D3 (ABI 8).
5. Wave 5: L7b.
6. R (opus as-built review), then F if it found something. Then D4, the full suite on both machines, E2E, close
   the phase item.

## 8. Risks

R1. JIT and breakpoints. The JIT turns `BKPT` into an exception that only the GDB stub serves
(`arm_dynarmic.cpp:99-106`), and `ENABLE_GDBSTUB` is refused for libretro builds (`CMakeLists.txt:109-111`,
`:165-179`). Caught early: breakpoints, watchpoints, registers and single step are out of this phase. Before the
core wave, a one-day spike tests two routes: the interpreter (`citra_use_cpu_jit=disabled`, an option that exists,
`core_settings.cpp:147`) with a per-instruction hook, and a planted `BKPT` plus instruction cache flush under the
JIT. The spike reports speed and whether a hit stops before the instruction runs.

R2. A core patch breaking state compatibility. Caught early: no core patch in this phase, so every phase 10 state
file still loads. The ABI bumps are host-only; raw states carry their own version (D5). Motion is off by default.
Exit gate 4 (golden digests) and the L2b file-versus-raw comparison catch a host change that alters emulation. For
the core wave, the plan must load every kept state file (the test suite's and the live sessions') before and after
the patch.

R3. Windows parity. Caught early: deploy steps D2-D4 build the DLL from main on the PC and run the emulator tests
there before the next wave starts, with the layout check as the first gate. Paths that differ on Windows (the cheat
folder, the NAND config path, file locking during the patch) have named PC gates in L3b, run in D2. The PC lock
and the two-copy limit keep it from overloading.

R4. Reset under MoltenVK. `retro_reset` destroys and recreates the renderer. Caught early: L2a's first commit is the
reset with the image state cleared and the shot-after-reset test; the 10-reset RSS loop runs in L2a or D2. If the
Vulkan device is lost, fall back to a host-side reboot (close the core session and boot again in the same worker)
behind the same `reset()` name, and record it.

R5. Movie replay on reset. Patch 0006 replays a movie on `retro_reset`. Caught: L2a tests reset with exact inputs
on and off and checks inputs given after reset are applied.

R6. Keyboard stall. The app waits forever on text its keyboard rejects. Caught: Python refuses empty and long text;
the run's frame timeout ends a stuck run; USING says so.

R7. Search volume. The heap window is up to 128 MiB. Caught: L1 reports `bytes_scanned` and bytes per second for a
full default search on the test app; under the load rule (or on the PC in D2) it must exceed 50 MB/s. If not, the
default domains shrink to heap plus linear, and USING says so.

R8. Cheat timing. Cheats apply every ~0.19 s, not every frame. Caught: the L3b gate waits 60 frames; USING says a
cheat needs that much time to show.

R9. Gyro not repeatable (B1). Caught by design: gates check gyro by sign and band only; recipes say so; the core
wave pins the scale.

R10. Leftover files in reused workdirs (cheats, console name). Caught: the same-workdir gates in L3b and E2E step 8.

## 9. Open questions

Q1. Should `reset()` also clear the SD card back to the seed? Proposed: no, as on a real console. A test harness
user who wants a clean SD makes a new emulator.

Q2. Should raw states carry the SD after all, as an option? Proposed: not in phase 11; the file route already does.

Q3. Is 10 characters enough for keyboard text? The console name has room for 10. A longer route needs a core patch
to the keyboard applet; it would join the core wave if a requester needs it.

Q4. Phase order: host wave (phase 12: HOME spike, right eye, mic) before the core wave (phase 13: registers, step,
breakpoints, gyro pin). Proposed: yes, the host wave needs no rebuild.

## 10. Out of this phase

Deferred to phase 12 (host wave, no core rebuild):

- laz-1108 HOME button: a spike on swap mode `Hold` plus a one-frame press; HLE behaviour with no Home Menu unknown.
- laz-1113 right-eye image: a spike on the side-by-side layout and a new crop; no requester asked.
- laz-1114 mic from WAV: the host must answer the microphone interface and pace samples; no requester asked.
- Disassembly helper (research "follows" list, S Python): useful with registers, so it waits for them; Python only,
  so it can join phase 12 if asked.

Deferred to phase 13 (core wave, one rebuild and one release audit):

- laz-1111 registers + single step, laz-1112 breakpoints and watchpoints: core patch, spike first (R1).
- Gyro scale pin: a patch that makes `GetLastFrameTimeScale()` 1.0 for HID when exact inputs are on (B1). The main
  loop files it as a new step under the core wave.

Further out, not planned (from the research's list after rank 15):

- Camera still image: needs a core patch to feed the camera service; no requester.
- Local wireless between copies: a large core feature (UDS networking between processes); no requester.
- GDB stub: cannot build for libretro (`CMakeLists.txt:109-111`); breakpoints in phase 13 cover the need.
- `.ctm` movies (laz-833): the host already has its own exact-input recipes; `.ctm` interchange has no requester.
- NFC / amiibo: needs a core patch and amiibo data we cannot ship; no requester.
- IPC log: needs a core hook in the service layer; a debugging extra with no requester.

Also out: any core patch or core revision; cheat editing at run time (the core rereads only on a new title id);
search over physical memory or the DSP's own memory; a memory map from `SET_MEMORY_MAPS` (D2).

The phase item's title still promises mic, 3D eye and HOME. The main loop retitles
`1100-phase-11-feature-parity.md` to match this section and adds one line to the handoff's waiting section naming the
deferrals, in the same commit as rev 1.

## 11. Hours

| Part | Agent h |
|---|---|
| Plan, review, rev 1 (opus) | 2.5 |
| Wave 1: L2a 1.5, L3a 1.5, L4 1.5 | 4.5 |
| Wave 2: L1 2.0, L2b 1.5, L3b 1.5 | 5.0 |
| Waves 3-5: L5a 1.5, L7a 1.5, L5b 1.5, L7b 1.0 | 5.5 |
| R 1.0, F 1.0 | 2.0 |
| Total | 19.5 agent h, plus about 6 main-loop h (step 0, briefs, nine merges, D1-D4 on the PC, E2E on two machines) |

Booked to the phase item `1100-phase-11-feature-parity.md` (`hours:` key).

## 12. Where the claims were checked

Our code (this repo, at the phase 10 tip): `host/env.c:167` (memory maps only logged), `host/env.c:230` (sensor
interface refused, microphone at `:229`), `host/core.c:48` (`retro_reset` bound, no caller), `host/input.c:174`
(button ids 14 and 15, which hold L3/HOME, never sent), `host/api.c:398-401`, `host/state.c:255/456`,
`host/vk.c:108-121`, `host/mem.c:142-157`, `host/azhost.h:9-16`, root `Makefile:56`, `:102-104`, `:119`,
`testapp/source/main.c:25-26`, `testapp/source/control.c:53`, `:76`, `tools/maclock.sh` (take exits 1 when held),
`tools/win/stage_live.py` (stage and install).

Core source: the pristine tree `dl/azahar-src/unpacked/azahar-unified-source-2126.2/` and the patched build tree
`dl/azahar-src/build-src/azahar-unified-source-2126.2/`. Checked there: `src/core/core.cpp:515-522` (cheat load),
`src/core/cheats/cheats.cpp`, `gateway_cheat.cpp:470`, `citra_libretro.cpp` (reset, memory maps `:309-367` sent
from `:416`, `retro_cheat_set` no-op, `LazpyCheckRange` `:785-812`), `src/input/input_factory.cpp:99-210`,
`core_settings.cpp`, `src/core/frontend/applets/swkbd.cpp`, `hle/service/cfg/cfg.cpp` (including `serialize`
`:45-52`), `cfg.h`, `hle/service/hid/hid.cpp:403-409` (gyro scale), `arm_dynarmic.cpp`, `CMakeLists.txt`,
`environment.cpp:220-280` (exact-input latch). The research's line `environment.cpp:119` is only the wrapper; the
map is built in `citra_libretro.cpp`.
