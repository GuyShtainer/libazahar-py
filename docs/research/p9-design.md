# Phase 9 core design (laz-902b)

Desk work, 2026-12-03, against the unpacked Azahar 2126.2 source. Here, S means
`dl/azahar-src/build-src/azahar-unified-source-2126.2/src` in the main checkout. Host paths are relative to this repo.
The public shapes are in `docs/research/p9-api.md` (laz-902a). This file covers how the core and host do the work.
Each claim is marked **read** (seen in the source at that line) or **inference** (not yet proven by a run).

New patches: 0012 (X1 exact inputs), 0013 (L1 leak fix, chosen by leak9), 0014 (E1 fault hook) and 0015 (E2 svc 0x11).
The 0005 version suffix becomes `lazpy.3` with `LAZPY_REV=3`. ABI goes from 5 to 6. `AZH_STATE_META_ABI` stays 3. No
patch changes the savestate archive.

## Anchor check (stop rule)

Five plan anchors do not match the code. None of them breaks a decision.

| Plan anchor | Real place | Effect |
|---|---|---|
| `hid.cpp:276-279` pad `index_reset_ticks`; `:309-312` signals | `S/core/hle/service/hid/hid.cpp:273-276` and `:310-311` (read) | Offset of about 3 lines only |
| `docs/map/runners.md:106` export list | `docs/map/runners.md:124-125` (read) | Line moved |
| Export lists (plan's set) | The plan's set misses `tools/build-core-win64.sh:182`, a hard `-eq 4` count of `lazpy_` exports (read) | Must become 6, or the Windows build fails |
| E3 "add the exit row in `host/env.c:43-64`" | `env.c:43-64` is the **stock-core** exit path. On our core, `host/msg.c:79,89` returns `AZH_ACT_EXITED`/`AZH_ACT_ERROR` and never reaches it (read) | E3 moves to the CLI (see E3). It needs no host C field |
| X1 "(b) write at VBlank" | Holds as (b'). The hook must run **before** `S/video_core/gpu.cpp:490` (PDC0), not inside `EndFrame` (read) | See X1 |

## X1: exact inputs, rule (b')

### What happens today (read)

- `retro_run` loops `RunLoop` until a frame is submitted (`S/citra_libretro/citra_libretro.cpp:295-316`). VBlank N
  therefore happens inside `retro_run` N, while the host's held record is N.
- `GPU::VBlankCallback` (`S/video_core/gpu.cpp:488-497`) fires PDC0 (`:490`) and PDC1 (`:491`), then `SwapBuffers`
  (`:494`). This leads to `RendererBase::EndFrame` (`S/video_core/renderer_base.cpp:43-48`), then
  `EmuWindow_LibRetro::PollEvents` (`S/citra_libretro/emu_window/libretro_window.cpp:194-224`), which calls
  `LibRetro::PollInput` (`:204`, which calls `input_poll_cb`, `S/citra_libretro/environment.cpp:54-56`) and updates
  touch (`:208-224`). The callback reschedules itself at `:497`.
- The pad is not written at VBlank. HID's `UpdatePadCallback` (`hid.cpp:144-320`) runs on its own CoreTiming event
  (`pad_update_ticks`, rescheduled at `:320`). It reads the input devices, which call `CheckInput` → `input_state_cb`
  (`environment.cpp:220-221`) live. So a pad entry written before this frame's PDC0 can hold either the previous
  record or the current one, depending on phase. That is the drift X1 fixes.
- IR_RST (C-stick, ZL/ZR) runs on its own period (`S/core/hle/service/ir/ir_rst.cpp:70-144`, reschedule `:144`),
  only after the app calls `Initialize` (`:154-170`).
- Touch updates only in `PollEvents` (after PDC0), so stock touch is one frame behind the buttons.

### Rule (b')

A pad entry holding record N is written at a single place: immediately **before** the VBlank N interrupt that
signals PDC0. A guest that reads after it waits for VBlank N sees N, whatever its phase.

Core work, patch 0012:

1. `S/video_core/gpu.h/.cpp`: add a global `void (*VideoCore::g_vblank_hook)()`. It is a free global, not a GPU
   member, because the GPU is rebuilt at each `System::Init` (`S/core/core.cpp:651`; the renderer is created in
   `GPU::Impl`, `S/video_core/gpu_impl.h:33,43`). Call it at the top of `GPU::VBlankCallback`, before `gpu.cpp:490`.
2. `hid.cpp`: split the body of `UpdatePadCallback` (`:147-311`, from the device-reload check to the two signals)
   into `Module::WritePadEntry()`. The callback becomes `WritePadEntry(); ScheduleEvent(...)`, which is byte-identical
   in behaviour when exact mode is off.
3. `ir_rst.cpp`: split `UpdateCallback`'s body (`:70-141`) into `IR_RST::WriteEntry()` the same way.
4. `S/core/core_timing.h/.cpp`: add `bool Timing::IsEventScheduled(const TimingEventType*)`, which scans each
   timer's `event_queue` (`core_timing.h:216`). Nothing is stored, so the archive does not change and the answer is
   correct after a load. The hook uses it to write IR_RST only when the app has initialised it.
5. Frontend (`citra_libretro.cpp` + `environment.cpp`): export `int lazpy_exact_inputs(int on)`. It returns the
   previous mode, or -1 (and refuses) while a movie plays or records, because the movie hooks at `hid.cpp:163,243`
   and `ir_rst.cpp:90,102` would see a different write count. The hook, in exact mode:
   - queries `input_state_cb` for the fixed id set (joypad ids, analog index 0/1 x/y, pointer x/y/pressed) into a
     static latch. It must **not** call `input_poll_cb`, because the host counts polls as VBlanks;
   - runs the touch tracker block (moved out of `PollEvents`; `PollEvents` skips it in exact mode, so it runs once a
     frame);
   - calls `hid->WritePadEntry()`, first setting `circle_pad_old_x/y` (`hid.h:373`) to the new value so the
     average is the new value;
   - calls `ir_rst->WriteEntry()` if its event is scheduled.
   While exact mode is on, `CheckInput` returns from the latch, so the periodic HID and IR events that still run in
   between write the same record again.
6. The latch and the flag are frontend statics, so they survive `Shutdown(true)`/`Init` in a load
   (`core.cpp:961,964`).

Host work: the flag is per batch (`azh_batch.exact_inputs`). The host turns it on at batch start and off at batch
end. Save and load drains (`citra_libretro.cpp:686-709`) run with it off, so states are the same as stock. VBlanks
that fire during a drain latch whatever record is held (inference: harmless, the drain does not advance the record).

### Effects (document in USING)

- **Ring index.** The periodic event keeps running, so about 4.9 pad entries are written per frame instead of
  about 3.9 (read: the period is 234 Hz, `hid.h:342`, which is about 3.9 per 59.8 Hz frame, plus 1 from the hook). `index_reset_ticks` (`hid.cpp:273-276`; touch
  `:304-306`; IR `ir_rst.cpp:137-138`) changes more often. At most two writes share a CoreTiming tick (the hook and a
  periodic event at the same tick). A same-tick check in libctru would compare equal ticks only when the entry index
  is the same, which cannot happen (inference). There is one extra `event_pad_or_touch` signal per frame
  (`hid.cpp:310-311`).
- **Circle averaging.** Stock rounds (`hid.cpp:227-231`, max 0x9A) and averages the last 3 values (`:232-241`).
  The step from old to new therefore ramps through (new + 2·old)/3 and (2·new + old)/3. In exact mode the old values
  are flushed, so the step is immediate. **Not equivalent:** during a ramp the values differ, not only their timing.
  The C-stick truncates (`ir_rst.cpp:98-100`, max 0x9C) in both modes. The deadzone and `analog_function` apply the
  same way in both.
- **Touch** loses its one-frame lag in exact mode.
- **Equivalence.** When `exact_inputs=False`, the code path is stock apart from one null-pointer check per VBlank.
  It stays bit-exact with lazpy.2 (to be proven by 904's A/B digest). When `exact_inputs=True`, the result is
  deterministic per record, but it is **not** the stock timing. Movies stay refused.

### Fallback (decision rule)

If 904's probe shows a guest read between the hook and PDC0 that still sees N-1, or if the split changes the
`exact_inputs=False` digest, fall back to (a). That means: write at the top of `retro_run`, before `RunLoop`, with
the same `WritePadEntry` split, and document a one-frame early bound. Nothing found in the reading forces the
fallback.

## Item 1: every place a new `lazpy_*` export goes

There are two new exports, `lazpy_exact_inputs` (0012) and `lazpy_fault` (0014), so 6 `lazpy_` names in total.
E2 adds no export.

| Place | What to change |
|---|---|
| `libretro.osx.def` via the patch that adds the symbol (as 0006 did for `_lazpy_movie_play` and 0009 for `_lazpy_threads`) | `_lazpy_exact_inputs`, `_lazpy_fault` |
| `tools/build-core-win64.sh:181-182` | The `.def` is made from the osx one at `:181`. Change the `-eq 4` count at `:182` to 6 (missing from the plan) |
| `.github/workflows/core-win64.yml:280` | Export tuple |
| `tools/release_check.py:69` | `EXPORT_EXTRA` (exact set check at `:295`) |
| `tests/gate_f2.py:255` | `LAZPY_EXTRA` (the message at `:318` uses `len`, no edit) |
| `tests/python/test_threads_live.py:96` | Export list |
| `docs/map/runners.md:124-125` | Export line |
| `host/mem.c:42-44` + `:122` | Optional `dlsym` of both. The "needs lazpy" message names lazpy.3 |
| `host/pins.h:9-11` | Add `-lazpy.3` |
| Patch 0000 notice (`:7`, `:36`) | New changed-file lines: `gpu.h/.cpp`, `hid.h/.cpp`, `ir_rst.h/.cpp`, `core_timing.h/.cpp`, `memory.h/.cpp`, `svc.cpp`, frontend files |
| `core/README.md:24-27` | Patch table rows 0012-0015 |
| `STATUS.md:29,69` | Patch count, export count |
| Revision pins | `core/PIN:8`, `core/PIN-nokeys:13`, `tests/test_version.c:21-27`, `tests/fetch_fallback.sh:14-15`, `tools/fetch.sh:64,68` (`lazpy.3`) |
| `tests/gate_f2_pe.py` | No name list, no edit |

## Item 2: ABI 6

| Header (`host/azhost.h`) | Change |
|---|---|
| `:9` | `AZH_ABI_VERSION 6` |
| `:23-24` stop enum | `AZH_STOP_FAULT 7` |
| `:28-35` | `AZH_INPUT_INTS 9`; `AZH_IN_CSTICK_X 7`, `AZH_IN_CSTICK_Y 8` (-32767..32767) |
| new | `AZH_FAULT_LOAD 1`, `AZH_FAULT_STORE 2` |
| `:59-70` `azh_batch` | Append `int32_t exact_inputs; int32_t stop_on_fault;` |
| `:72-77` `azh_result` | Append `int64_t fault_frame; int32_t fault_count; uint32_t fault_addr, fault_pc; int32_t fault_kind, fault_size;` |
| `:103` `azh_set_input` | Takes 9 ints (C6) |

Also:
- `host/api.c:183` layout rows for every new field and constant.
- The stop-name arrays at `host/run.c:352` and `host/azhost_main.c:565` gain "fault".
- `azh_held` gains `cstick_x/y`. `host/input.c:125` `query_analog` answers index 1 (today it returns 0 for it).
- The script reader (`azhost_main.c:415-471`, `input.c:243`) keeps 7 fields and fills 7-8 with 0 (C5).
- `_abi.py` mirrors all of it, and the ABI check refuses 5.
- `AZH_STATE_META_ABI` stays 3. `host/state.c` (`:305`, `:415`) does not store the held record (read: no `held` use
  in state.c), so the new input fields do not reach the meta.

## Item 3: E1 at `UnmappedAccess`

Read:
- `S/core/memory.cpp:569-579`, `UnmappedAccess` (fmt + `LOG_ERROR` + GDB hook; declared in `memory.h:710`).
- Callers:
  - `Read<T>` at `:626`, where `is_optional` covers code fetch via `Read32OrNullopt` (`:1078`);
  - `Write` at `:721`;
  - `WriteExclusive` at `:776`.
- The JIT reaches these through `S/core/arm/dynarmic/arm_dynarmic.cpp:40-62`. `GetPC` (`memory.cpp:169-170`) goes to
  `GetRunningCore().GetPC()`, which is `jit->Regs()[15]`.

Patch 0014:
- Add `void (*fault_hook)(VAddr, u32 pc, int kind, int size)` in `memory.h`, null by default.
- Call it at `:626` (only `!is_optional`, so code fetches are excluded), `:721` and `:776`.
- The frontend hook keeps only the first `{addr, pc, kind, size}` and a count, in statics, with no allocation.
- Export `int lazpy_fault(int arm, struct lazpy_fault* out)`. `struct lazpy_fault` is
  `{uint32_t addr, pc, kind, size, count;}`. The function returns the count, copies the first record if `out` is
  non-null, clears the record, and sets armed to `arm`.

Cost:
- Zero on mapped accesses: the hook sits only on the unmapped branch, which already formats and logs a string.
- **HLE paths:** single-value HLE reads and writes (svc out-pointers through `Read32`/`Write32`) go through the same
  `Read`/`Write` and are counted too. The HLE block paths (`memory.cpp:191,250,856,1169,1228`) only `LOG_ERROR` and
  stay out. USING should say "CPU loads and stores, plus single-word kernel accesses".
- **PC is approximate:** under the JIT, `Regs()[15]` inside a memory callback is the block's PC (or the last one
  synced), not always the exact faulting instruction (inference; 904 measures it).

Host: after each `retro_run`, call `lazpy_fault(1, &f)` and record the frame. Under `stop_on_fault`, stop with
`AZH_STOP_FAULT` at the end of that frame.

## Item 4: E2's value

- `S/core/hle/kernel/svc.cpp:2258` has `0x11` as `nullptr`. `CallSVC` (`:2439-2460`) logs "unimplemented" and
  returns.
- Patch 0015 adds `u32 SVC::GetCurrentProcessorNumber() { return system.GetRunningCore().GetID(); }`
  (`S/core/arm/arm_interface.h:204` `GetID`) and the entry `{0x11, &SVC::Wrap<&SVC::GetCurrentProcessorNumber, 0x11>,
  "GetCurrentProcessorNumber", <cost>}` (the table has 4 fields, as `svc.cpp:2281` shows).
- `WrapPass` (`svc_wrapper.h:268-280`) puts a non-void return in r0, as it does for `GetSystemTick` (`svc.cpp:2281`).
  If the wrapper rejects a `u32` return, use `void` + `SetReg(0, id)`.
- **Value:** 0 for app-core threads and 2 for threads made on core 2, when the core models them. With a single
  emulated app core, every app thread reads 0 (inference, matches real hardware for core-0 threads).

## Item 5: E3 exit-watch constraints

Read:
- On our core, exit and error come back as `AZH_ACT_EXITED`/`AZH_ACT_ERROR` (`host/msg.c:79,89`).
- `run_frames` (`host/run.c:368-405`) calls `azh__watch_row` after the exit frame's `retro_run`, then
  `azh__watch_finish` (`host/mem.c:227-239`, final row at `:233-235`). Those rows read through `core_read`
  (`mem.c:184-217`).
- `ExitProcess` (`svc.cpp:582-584`) → `TerminateProcess` (`S/core/hle/kernel/process.cpp:119-134`) marks the process
  Exited, stops its threads, calls `Exit()` (`:280-289`, frees no memory) and erases it from `process_list`.
- Memory is freed only in `~Process` (`:691-702`).

Inference: the exit row reads live memory, because the kernel's current-process reference keeps the `Process`
alive until the next process load.

Constraints:
1. The row is taken after the frame in which the exit svc ran, not at the svc. Writes in that frame after
   `ExitProcess` cannot happen (its threads have stopped).
2. Values are trusted only if 904's test (a variable written just before exit) reads back. If it reads 0 or fails, the
   fallback is a core hook at the start of `TerminateProcess` (`process.cpp:119`) that snapshots the watch ranges.
3. The CLI must fill its new top-level `watch` key on exit 10 (C4) and keep `result` null.
4. The stock core gives no rows (its exit goes through `env.c:43-64` and the worker exits 10). `--watch` there is
   refused with NeedsLazpyCore (exit 13).
5. 3DP's complaint (`3DPlatinum/tools/emu/lazpy/boot.py:9-10`) is a `memory.read` **after** exit on a closed
   Emulator. That stays an error. The answer is `--watch`.

## Item 6: L1 rung 1, Windows leak candidates

PC baseline (lane leak9 8e127c6, `runs/p9/906/baseline.txt` in the main checkout): 2.10 handles per `load_state`
over 60 loads. By type: Semaphore +126, Event +2, Thread +1, the rest flat. That is about 2 semaphores per load. In
winpthreads, one `pthread_cond` holds 2 semaphores (cited by the coordinator). So the leak is about **one condition
variable per load**, with no thread and no Win32 event.

A load is `retro_unserialize` (`citra_libretro.cpp:743-759`) → `LoadStateBuffer` (`S/core/savestate.cpp:281-321`) →
`System::serialize` (`core.cpp:932`) → `Shutdown(true)` (`:961`, body `:766`, `!is_deserializing` block `:777`) →
`Init` (`:964`, body `:571`).

Ranked:

1. **A condition variable is destroyed while busy, so winpthreads keeps its semaphores.** libstdc++'s
   `~condition_variable` ignores an EBUSY from `pthread_cond_destroy`, and winpthreads then leaves both semaphores
   open. This happens only on Windows, which fits a leak seen only on the PC. Flat threads mean the owners **are**
   destroyed, which favours a failure at destroy over a leaked object. Owners rebuilt at every `Init`:
   - **Renderer stack**, recreated each `Init` (`core.cpp:651`, `gpu_impl.h:43`):
     - Vulkan Scheduler `event_cv` + worker (`vk_scheduler.h:208-209`);
     - MasterSemaphore cvs (`vk_master_semaphore.h:99-101`);
     - PresentWindow (`vk_present_window.h:91-98`);
     - PipelineCache's 2 ThreadWorkers (`vk_pipeline_cache.h:150-151`; `thread_worker.h:112-119`, whose member order
       joins threads before the cvs die);
     - disk-cache `append_worker` (`vk_shader_disk_cache.h:304`);
     - per-pipeline `AsyncHandle` cv (`vk_graphics_pipeline.h:39`).
     A pipeline still compiling at Shutdown is the likeliest busy cv.
   - **IPC Recorder** `shared_mutex` (`recorder.h:126`, made at `kernel.cpp:43` once per Init). A winpthreads rwlock
     holds one cv and two mutexes, which matches "1 cv per load".
2. **A thread-less object holding exactly one cv leaks each `Init`.**
   - A `Timing::Timer`'s `ts_queue` (`MPSCQueue`, `core_timing.h:220`; `threadsafe_queue.h:136-137,144-186`), kept
     by the raw `current_timer` pointer that boost serializes (`core_timing.h:308-316`, `ar & current_timer` at
     `:312`). Against it: if all timers leaked it would be 4-8 semaphores a load, not 2, unless only the current one
     leaks.
   - NWM_UDS's `MPSCQueue` (`nwm_uds.h:638`), kept by the session cycle `connected_sessions`
     (`hle_ipc.h:86,113`) ↔ `hle_handler` (`server_session.h:80`). Ranked lower: FS_USER (`fs_user.h:762`, which
     has a thread) would leak by the same cycle, but threads are flat, and the test app never opens UDS.
3. **Per-load promise/future or `Common::Event` handoffs.** None found on the load path. `http_c.h:325,328` (per
   context) and `dlp_base.h:431` (`binary_semaphore`) are made only when the app uses them.

Discriminator for leak9:
- Rung 2 (Mac `leaks`) sees class 2 (leaked objects and cycles) but cannot see class 1. A clean Mac run points to
  class 1.
- Rung 3 (PC `CreateSemaphore` stack log, about 60 loads) names the creating frame for either class. Check first
  whether the stacks end in `vk_*`/`thread_worker` or `recorder`.
- A cheap A/B: the same 60 loads with the software renderer. If the semaphores go flat, it is the renderer stack.

## What each lane needs

- **core9:**
  - patch 0012: the gpu hook, the `WritePadEntry`/`WriteEntry` split, `IsEventScheduled`, the latch,
    `lazpy_exact_inputs`, and the movie refusal;
  - patch 0014 (fault hook, `lazpy_fault`) and patch 0015 (svc 0x11);
  - the 0005 suffix `lazpy.3`;
  - the `.def` names, `build-core-win64.sh:182` to 6, the workflow tuple, and the notice lines;
  - the revision pins listed in item 1.
- **host9:**
  - ABI 6 (item 2), C-stick in `azh_held`/`query_analog`, and the per-frame `lazpy_fault` poll + `AZH_STOP_FAULT`;
  - the optional `dlsym` of the new names, NeedsLazpyCore on lazpy.1/lazpy.2, and `-lazpy.3` in `pins.h`;
  - in Python and the CLI: the `watch` key on exit 10, `--elf`/`--watch`, and `images.stats` (p9-api.md);
  - the export lists in `release_check.py`, `gate_f2.py`, `test_threads_live.py` and `runners.md`.
- **leak9:** the ranked candidates above, rung 2 then rung 3, the software-renderer A/B, and the fix as patch 0013.
- **probeapp:**
  - pad reads at 0, 8 and 15 ms after VBlank wait, plus an IR_RST (C-stick) read at 20 ms;
  - a circle step (to show the ramp versus no ramp);
  - an unmapped store inside a named function (E1 addr/pc);
  - the svc 0x11 value from the main thread and from a core-2 thread;
  - a watch-able variable written just before `ExitProcess` (E3).
