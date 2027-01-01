# The host library and `azhost`

For C users, and for anyone reading the Python layer's worker. The Python layer (`python/libazahar/`) calls this
library through `ctypes`; `docs/USING.md` is the guide to the Python side. The promise: the host and the Python layer
are one unit and ship together, so the layout and the Python-to-host calls are checked at load time and may change in a
1.x release (each change bumps `AZH_ABI_VERSION`, now 20); the C promise is at source level: the names, argument orders
and meanings of the `azh_*` functions and `AZH_*` constants in `host/azhost.h` do not change in 1.x, and struct
layouts may grow.

## Build

`make` builds `build/libazhost.dylib` and `build/azhost`. The header is `host/azhost.h`: its comments are the
reference, and this page does not restate struct fields. The library needs a libretro core (`LAZ_CORE` or the path you
pass to `azh_open`), MoltenVK, and the headers `tools/fetch.sh` puts in `vendor/`.

## The ABI version and the layout

`AZH_ABI_VERSION` is 20 (`host/azhost.h`). `azh_abi_layout_sized(out, size)` fills an `azh_layout` with the size of every
struct, the map's size and offsets, and one `fields[]` row (name, offset, size) per struct member. `size` is the caller's
own `sizeof(azh_layout)`: any other size is `AZH_E_ARG` with both sizes in the text, and nothing is written. A caller checks
the rows against its own view at load time, as `python/libazahar/_abi.py` does, and refuses a host whose layout differs.
The older `azh_abi_layout(out)` takes no size, so it writes only the 52 bytes before `fields[]`, with `n_fields` 0: a caller
built for an older release passes a shorter record, reads `abi` and `size_layout`, and refuses the host with its memory intact.
`build/azhost layout` prints the same rows (the full output is at the end of this page).

## Call order

`azh_open`, then `azh_set_option` (as many as you need), then `azh_boot`, then any of `azh_run`, `azh_shot`,
`azh_stats`, `azh_read`, `azh_write`, `azh_threads`, `azh_set_input`, `azh_audio_capture`, `azh_audio_info`, `azh_save_state`, `azh_load_state`, then `azh_close`.
`azh_error` and the two layout calls work at any time. One `azh_open` per process: the core and MoltenVK stay mapped after
`azh_close`, so a second open is refused (`AZH_E_ORDER`). The Python layer runs each Emulator in its own worker process
for this reason. Every function returns 0 or a negative `AZH_E_*` code; `azh_error()` returns the text of the last
error.

## The functions

| Function | What it does | Header |
|---|---|---|
| `azh_open` | loads the core, starts Vulkan, opens the log and the map file | `host/azhost.h` |
| `azh_close` | stops the core and closes the files | `host/azhost.h` |
| `azh_set_option` | sets one core option, after open and before boot; a later call for a key wins; an unknown key or value returns `AZH_E_ARG` | `host/azhost.h` |
| `azh_boot` | loads the app, and a savestate when one is given | `host/azhost.h` |
| `azh_run` | runs a batch of frames with input records, shots, stop rules and a watch list; fills an `azh_result` | `host/azhost.h` |
| `azh_shot` | saves the current frame of the chosen screens (top, bottom, right eye) as PNG or raw RGBA | `host/azhost.h` |
| `azh_save_state` | writes a savestate; returns the VBlanks the drain ran | `host/azhost.h` |
| `azh_load_state` | restores a savestate | `host/azhost.h` |
| `azh_state_mem_save` | (ABI 7, laz-1104) an in-memory state: `*buf_out` gets a malloc'ed buffer of `*len_out` bytes (a 104-byte header, then the core's state), `*k_out` the VBlanks the drain ran. No SD folder, no files. One drain per save | `host/azhost.h` |
| `azh_state_mem_free` | frees a buffer `azh_state_mem_save` returned (NULL is fine) | `host/azhost.h` |
| `azh_state_mem_load` | restores an in-memory state: the same app only (sha256 in the header; `LAZ_STATE_ANY_APP=1` overrides), the SD folder is not touched, the frame and vblank counters go back to the saved ones. A cut, damaged or foreign buffer returns `AZH_E_SAVESTATE` before anything changes; a failure inside the core ends the instance | `host/azhost.h` |
| `azh_read` | reads guest memory (our core; `AZH_E_NEEDS_LAZPY_CORE` on the stock core) | `host/azhost.h` |
| `azh_write` | writes guest memory (our core) | `host/azhost.h` |
| `azh_threads` | lists the guest's threads (our core, ABI 4); `*count` is the total even when it is above `max` | `host/azhost.h` |
| `azh_set_input` | sets the held input now | `host/azhost.h` |
| `azh_audio_capture` | (ABI 5) writes the core's audio to a file as raw interleaved 16-bit stereo; off by default; NULL stops it | `host/azhost.h` |
| `azh_audio_info` | (ABI 5) stereo frames written so far and the core's sample rate | `host/azhost.h` |
| `azh_reset` | (ABI 7) the core's own reset after boot; frame counters keep going; `AZH_E_BOOT` and a dead host when the reload fails | `host/azhost.h` |
| `azh_mem_probe` | (ABI 7, our core) a bitmap of which 4 KiB guest pages are mapped; unmapped pages are not logged | `host/azhost.h` |
| `azh_mic_feed` | (ABI 9) the microphone feed, raw 48 kHz mono s16le; given before `azh_boot` it makes the host answer the core's microphone request; after the boot it swaps the feed | `host/azhost.h` |
| `azh_mic_info` | (ABI 9) samples delivered, samples due by frame count, the sampling state and the live feed bytes | `host/azhost.h` |
| `azh_pictures` | (ABI 20) starts (and clears) or stops the count of new pictures per screen; `AZH_E_UNSUPPORTED` at a resolution factor without side-by-side stereo | `host/azhost.h` |
| `azh_pictures_read` | (ABI 20) the comparisons, the new pictures of each screen, the longest still stretch of each and its first frame, and the cuts | `host/azhost.h` |
| `azh_stats` | frames, wall and CPU time, peak memory, the core's name and version, whether it is our core | `host/azhost.h` |
| `azh_regs` | (ABI 10, core lazpy.4) the 84 words of a thread's registers (r0-r15, cpsr, VFP, fpscr, fpexc, then the tid the core read); `AZH_TID_STOPPED` names the stopped thread | `host/azhost.h` |
| `azh_set_reg` | (ABI 10, core lazpy.4) writes one register word by the index of `azh_regs`' array (0..82) | `host/azhost.h` |
| `azh_step` | (ABI 10, core lazpy.4) 1 to `AZH_STEP_MAX` single guest instructions of the stopped thread; the host counts as stopped afterwards | `host/azhost.h` |
| `azh_break` | (ABI 10, core lazpy.4, JIT only) adds, removes or clears a breakpoint (`AZH_DBG_*`); a hit ends the run with `AZH_STOP_BREAKPOINT` | `host/azhost.h` |
| `azh_watch` | (ABI 10, core lazpy.4) adds, removes or clears a data watchpoint (`AZH_WATCH_READ`, `_WRITE`, `_RW`); a hit ends the run with `AZH_STOP_WATCHPOINT` | `host/azhost.h` |
| `azh_camera` | (ABI 11, core lazpy.5) sets the picture of camera 0..2 from w x h RGB bytes, or clears it to black with NULL | `host/azhost.h` |
| `azh_nfc_place` | (ABI 11, core lazpy.5) puts a plain 540-byte NFC tag on the reader; it stays until `azh_nfc_remove` | `host/azhost.h` |
| `azh_nfc_remove` | (ABI 11, core lazpy.5) takes the tag off; returns no bytes | `host/azhost.h` |
| `azh_nfc_state` | (ABI 11, core lazpy.5) the reader's state (0..6) and whether a tag is on | `host/azhost.h` |
| `azh_nfc_read` | (ABI 11, core lazpy.5) the tag on the reader as the guest last left it (540 bytes) | `host/azhost.h` |
| `azh_events` | (ABI 11, core lazpy.5) a list of camera and tag changes the next `azh_run` applies at given frames | `host/azhost.h` |
| `azh_net_enable` | (ABI 11, core lazpy.5) switches local wireless on for this copy with a 6-byte address, or off with NULL | `host/azhost.h` |
| `azh_net_put` | (ABI 11, core lazpy.5) gives the app any number of wireless packets, before `azh_run` | `host/azhost.h` |
| `azh_net_take` | (ABI 11, core lazpy.5) the packets the last batch sent, each behind its batch frame; empties the buffer | `host/azhost.h` |
| `azh_net_state` | (ABI 11, core lazpy.5) open, open by the guest, connection status, node id | `host/azhost.h` |
| `azh_lid_set` | (ABI 12, core lazpy.6) closes or opens the lid, as the app is told | `host/azhost.h` |
| `azh_lid_get` | (ABI 12, core lazpy.6) 1 when the lid is open, 0 when closed | `host/azhost.h` |
| `azh_battery_set` | (ABI 12, core lazpy.6) sets the battery level, charging and adapter the app is told | `host/azhost.h` |
| `azh_battery_get` | (ABI 12, core lazpy.6) reads those three values | `host/azhost.h` |
| `azh_power_press` | (ABI 12, core lazpy.6) one press of POWER | `host/azhost.h` |
| `azh_voice_mask` | (ABI 12, core lazpy.6) mutes any of the 24 sound voices | `host/azhost.h` |
| `azh_voice_table` | (ABI 12, core lazpy.6) the state of the voices, one row of words each | `host/azhost.h` |
| `azh_tex_watch` | (ABI 12, core lazpy.6) starts or stops listing what each frame's draws use | `host/azhost.h` |
| `azh_tex_list` | (ABI 12, core lazpy.6) the textures and render targets of that list | `host/azhost.h` |
| `azh_read_phys` | (ABI 12, core lazpy.6) reads guest memory by physical address | `host/azhost.h` |
| `azh_slider` | (ABI 12, core lazpy.6) moves the 3D slider | `host/azhost.h` |
| `azh_steps` | (ABI 12, core lazpy.6) sets the step counter | `host/azhost.h` |
| `azh_cycles` | (ABI 12, core lazpy.6) the guest's CPU cycles so far | `host/azhost.h` |
| `azh_cheat_count` | (ABI 12, core lazpy.6) the number of loaded cheats | `host/azhost.h` |
| `azh_cheat_get` | (ABI 12, core lazpy.6) a cheat's name and switch | `host/azhost.h` |
| `azh_cheat_set` | (ABI 12, core lazpy.6) switches a cheat on or off | `host/azhost.h` |
| `azh_calls_watch` | (ABI 13, core lazpy.7) starts or stops the log of the calls the app makes to the system, in a ring file the host maps | `host/azhost.h` |
| `azh_draw_watch` | (ABI 13, core lazpy.7) starts or stops the list of each frame's draws, fills and copies | `host/azhost.h` |
| `azh_draw_list` | (ABI 13, core lazpy.7) the rows of that list | `host/azhost.h` |
| `azh_gpu_load` | (core lazpy.14) the command words and pixels of the last frame | `host/azhost.h` |
| `azh_cover_watch` | (ABI 14, core lazpy.9) starts or stops noting which code runs in an address range | `host/azhost.h` |
| `azh_cover_read` | (ABI 14, core lazpy.9) the marks of that range, one bit for each 4 bytes | `host/azhost.h` |
| `azh_busy` | (ABI 14, core lazpy.9) the ticks in which each processor core had something to run | `host/azhost.h` |
| `azh_card_work` | (ABI 20, core lazpy.17) opens, reads, writes and bytes of the file service: SD card, RomFS, the rest | `host/azhost.h` |
| `azh_thread_runs` | (ABI 20, core lazpy.17) each thread's last running tick and whether it may be scheduled | `host/azhost.h` |
| `azh_app_events` | (ABI 15, core lazpy.10) what happened to the app: started, ended, jumped, suspended, resumed, crashed | `host/azhost.h` |
| `azh_running` | (ABI 15, core lazpy.10) the program that runs now and its state | `host/azhost.h` |
| `azh_home_resume` | (ABI 15, core lazpy.10) goes back to the program that HOME holds | `host/azhost.h` |
| `azh_home_close` | (ABI 15, core lazpy.10) closes the program that HOME holds | `host/azhost.h` |
| `azh_net_mode` | (ABI 15, core lazpy.10) the guest's network: on, off or loopback | `host/azhost.h` |
| `azh_crash_quiet` | (ABI 15, not on Windows) sends the text of a crash of the host process to a file descriptor | `host/azhost.h` |
| `azh_past_set` | (ABI 16, core lazpy.13, JIT only) counts breakpoint hits, watched accesses and run slices, and stops at the one asked for | `host/azhost.h` |
| `azh_past_read` | (ABI 16, core lazpy.13) the status, the counted hits or the slices, as rows of 64-bit words | `host/azhost.h` |
| `azh_keyboard_answer` | (ABI 18, core lazpy.15) puts a scripted answer for the software keyboard in line | `host/azhost.h` |
| `azh_keyboard_clear` | (ABI 18, core lazpy.15) drops the waiting answers and the rows | `host/azhost.h` |
| `azh_keyboard_rows` | (ABI 18, core lazpy.15) what the app asked and what it got, one row for each time | `host/azhost.h` |
| `azh_keyboard_marks` | (ABI 18, core lazpy.15) reads or puts back the place in the line, for going back | `host/azhost.h` |
| `azh_sd_fault` | (ABI 18, core lazpy.15) makes the SD card full, locked or absent, or one write fail half way | `host/azhost.h` |
| `azh_sd_fault_state` | (ABI 18, core lazpy.15) the failure that is set now and what is left before it | `host/azhost.h` |
| `azh_hot` | (ABI 18, core lazpy.15, JIT only) starts, stops, clears, holds or resumes counting time by block of code | `host/azhost.h` |
| `azh_hot_read` | (ABI 18, core lazpy.15) the rows of that count | `host/azhost.h` |
| `azh_align` | (ABI 19, core lazpy.16) fills `azh_align_info`: `loads` and `stores` (64-bit atomics since boot at an address that does not divide by 8), then `addr`, `kind` (0 none, 1 load, 2 store) and guest `tid` of the first one | `host/azhost.h` |
| `azh_break_call` | (ABI 19, core lazpy.16, JIT only) `(op, kind, number, port)`: adds, removes or clears (`AZH_DBG_*`) a stop before a system call; `AZH_CALLSTOP_SVC` (`number` is the call), `_PORT`, `_PORT_WORD`, `_WORD` (`number` is the request's first command word). At most 8; a ninth, an unknown kind or a port that is not 1 to 11 printable ASCII is `AZH_E_ARG`. A hit ends the run with `AZH_STOP_CALL` (14, `"call"`), pc on the `svc`; the next run makes the call. A load or a reset empties the list and the host sends it again | `host/azhost.h` |
| `azh_cover_ran_watch` | (ABI 19, core lazpy.16) like `azh_cover_watch`, for the second table: the ARM instructions that ran, conditional ones other than branches left out | `host/azhost.h` |
| `azh_cover_ran_read` | (ABI 19, core lazpy.16) the marks of the second table, as `azh_cover_read` | `host/azhost.h` |
| `azh_abi_layout` | fills the head of the layout record (the sizes and offsets before `fields[]`), `n_fields` 0 | `host/azhost.h` |
| `azh_abi_layout_sized` | (ABI 11) fills the whole layout record, rows included, when `size` is this host's `sizeof(azh_layout)` | `host/azhost.h` |
| `azh_error` | the last error text | `host/azhost.h` |

## Errors

| Code | Name | Python class |
|---|---|---|
| 0 | `AZH_OK` | none |
| -1 | `AZH_E_ARG` | `ArgumentError` (a `ValueError`) |
| -2 | `AZH_E_ORDER` (call order) | `HostError` |
| -3 | `AZH_E_CORE` | `BootError` during start, else `HostError` |
| -4 | `AZH_E_BOOT` | `BootError` |
| -5 | `AZH_E_VULKAN` | `BootError` during start, else `HostError` |
| -6 | `AZH_E_IO` | `HostError` |
| -7 | `AZH_E_NOMEM` | `HostError` |
| -8 | `AZH_E_UNSUPPORTED` | `HostError` |
| -9 | `AZH_E_NEEDS_LAZPY_CORE` | `NeedsLazpyCore` |
| -10 | `AZH_E_SAVESTATE` | `StateError` |
| -11 | `AZH_E_UNMAPPED` | `GuestMemoryError` |

The stop reasons of a batch (`AZH_STOP_*`) are in `host/azhost.h` (the `AZH_STOP_*` enum); the Python names are in `docs/USING.md`
section 7.

## The map file

`azh_open` is given a path for the map file (`host.map` in an instance folder). It is a memory-mapped file that the
host writes and a reader may map read-only. It holds a header (magic `LAZMAP1`, version, a heartbeat counter that moves
every frame, the stop code and the stop message, the screen sizes, the frame and VBlank totals, the pid and the exit
code), then, at byte 4096, the pixels of the last raw shot (top 400x240 and bottom 320x240, RGBA), then, at byte
696320, a 4 MiB area for the watch rows. The Python layer reads it for the heartbeat (the no-progress timeout), for
`screens()` and for watch rows. Offsets are never hard-coded by callers: they come from `azhost layout` (the `map.*`
rows) or from the layout record.

## The `azhost` command

`azhost` runs the same calls from a shell. `azhost --help` (or `-h`), alone, prints the usage to stdout and exits with 0.
Any other first argument than `run` or `layout` prints it to stderr and exits with 2. This is that text
(`build/azhost usage 2>&1`):

```
UsageError: expected: azhost run <app> ...
usage: azhost run <app> --sys <dir> --out <dir> --frames N[,N2,...] [--shot f1,f2,...]
              [--opt key=value]... [--profile file] [--lazpy-profile file|none] [--core path] [--mvk path] [--state file]
              [--inputs file] [--sd-seed dir] [--stop-file rel --stop-text t [--stop-every k] [--stop-new]]
              [--debug-stop t] [--wall-limit-ms ms] [--raw-shot f] [--print-last-line rel] [--save file]
              [--mic raw48k-mono-s16le-file]
       azhost layout
```

Exit codes: the table in `docs/USING.md` section 3 is the reference (0 ok; 2 usage; 3 boot; 4 core; 5 Vulkan; 6 I/O;
7 the run needs our core; 8 unsupported; 9 a savestate failed; 10 the guest exited; 11 a guest error). On our core a
guest break ends that batch (`stop=guest_break`); `azhost` goes on to the next batch and to `--save`, and the exit code stays
0 if every batch ran. A guest exit or guest error prints that batch's summary line first
and then exits 10 or 11. On the stock core the process itself exits from inside the run, with no summary line for that
batch. A summary line per batch looks like `frames= wall= fps= shots= stop= first= last= vblanks= wall_ms_mean= batch=
msg=` (see `docs/USING.md` section 3); `msg=` is always last, so new keys go before it.
The default core of `azhost` is the one `LAZ_CORE` names, else the path in section 15 of `docs/USING.md`.

## ABI 6: exact inputs, fault stop

`azh_batch.exact_inputs` (0 or 1) makes the core write each pad entry just before the VBlank it is named for, so a
change lands on the frame the design predicts, not a frame or two later. `azh_batch.stop_on_fault` (0 or 1) arms the
core's CPU load and store fault hook; the first fault ends the batch with `stop=fault` and fills `azh_result.fault_*`
(`fault_frame`, `fault_count`, `fault_addr`, `fault_pc`, `fault_kind` 1 load or 2 store, `fault_size`). The `pc` is
approximate: it is the PC of the JIT block that faulted. Both flags need a lazpy.3 core (exports `lazpy_exact_inputs`
and `lazpy_fault`); on another core the batch is refused with `AZH_E_NEEDS_LAZPY_CORE`. An input record is 9 int32
fields: frame, buttons, touch x, y, down, circle x, y, C-stick x, y.

## ABI 7: reset and the page probe

`azh_reset()` calls the core's `retro_reset` (it shuts the system down, loads the app again and makes a new renderer).
It works only after a successful boot (`AZH_E_ORDER` otherwise). The old image is dropped first, so a shot before the
next frame returns `AZH_E_ORDER`; one frame later it works. The frame counters keep going and `host.log` gets a
`reset at frame N` line. The reload runs under the same guard as boot: a core message during it is a boot failure,
`azh_reset` returns `AZH_E_BOOT`, the phase becomes dead and every later call except `azh_close` returns
`AZH_E_ORDER`. The SD card is left as it is. The environment variable `LAZ_TEST_RESET_MESSAGE` (tests only) makes the
host feed the guard one message during the reload.

`azh_mem_probe(addr, pages, bitmap)` (our core only) tests one byte of each 4 KiB page from the page-aligned `addr`;
`bitmap` holds `(pages + 7) / 8` bytes and bit `i % 8` of byte `i / 8` is 1 when page `i` is mapped. `pages` is 1 to
`AZH_PROBE_MAX_PAGES` (1048576, the whole space) and the range may not pass 4 GiB. An unmapped page is a 0 bit and
writes nothing to `host.log`, so a full probe adds a few lines, not a million. Layout rows did not change in ABI 7.

## ABI 8: motion (laz-1105)

The input record grows from 9 to 15 int32 (`AZH_INPUT_INTS` 15): fields 9-11 are accel x, y, z in milli-g (1000 = 1 g,
3DS axes; limit 16000) and fields 12-14 gyro x, y, z in milli-degrees per second (limit 1000000). The neutral value is
accel `(0, 0, -1000)` and gyro 0; the host's held state starts there at `azh_open` (before ABI 8 a zeroed record
would have meant 0 g). The host answers the libretro `GET_SENSOR_INTERFACE` call (it was refused before): accel and
gyro on port 0 can be enabled, illuminance cannot. `get_sensor_input` returns accel in g and gyro in radians per
second (the core converts back to degrees itself) from a copy of the held state taken in the input-poll callback, the
moment the core latches the rest, so the values hold across a frame. The core asks only when the option
`citra_enable_motion` is `enabled`; the default profile has it disabled, so default runs keep the core's own motion.
The guest's accel is exact (milli-g times 512 / 1000, cast to s16); the guest's gyro is scaled by the core from the
wall clock, so it is not repeatable (docs/plans/phase-11.md D6): gate it by sign, non-zero and a band.

An `--inputs` script line of `azhost` has 7 fields (frame to circle y), 9 (plus the C-stick) or 15 (plus accel and
gyro); any other count is refused. Fields not given are neutral: C-stick 0, accel `(0, 0, -1000)`, gyro 0.

## ABI 9: the microphone (laz-1114)

Until ABI 9 the host refused the core's `GET_MICROPHONE_INTERFACE`. It now answers it only after `azh_mic_feed(path)`
ran (between `azh_open` and `azh_boot`; `azhost run ... --mic RAW`); with no feed nothing changes. The feed is raw
48000 Hz mono signed 16-bit little endian, an even size of at most `AZH_MIC_MAX_BYTES` (8 MiB, 87 s); the host copies it
(`azh_mic_feed(NULL)` or `""` is silence). The core also needs `citra_input_type=frontend` (the profile default is
`none`), which the caller sets.
- Pacing is by frame count, never by a clock: after n `retro_run` calls since the guest started sampling,
  `due(n) = floor(n * 13443408000 / 16756991)` samples (802.257 per frame) are available, and `read_mic(num)` returns
  `min(num, due - delivered)` samples of the feed, then zeros once the file ends. Two runs give the same samples.
- The core reads only 128 samples per `retro_run` and resamples them to the guest's rate, so the guest receives about
  87 samples per frame, about 6.3 times slower than real time (spike S3, `docs/reviews/p12-s3-report.md`). The
  host's pacing is dormant under this core (due always exceeds 128); a core change that reads more per frame wakes it.
- The cursor restarts at sample 0 at every `set_mic_state(true)` (also the guest's rate change), at `azh_boot` (with or
  without a state), `azh_reset`, `azh_load_state` and `azh_state_mem_load`. After a load the core reopens the mic
  between batches (the callbacks answer there too); a repeated interface request or `open_mic` is a reopen, not an error.
- `azh_mic_feed` after the boot swaps the feed and restarts the cursor; `AZH_E_ORDER` if no feed was given before the
  boot (the core asked for no mic). `azh_mic_info(&delivered, &due, &state, &bytes)`: `bytes` is the live feed
  allocation, 0 with no feed (the leak test reads it).
- Every callback runs on the thread that calls `retro_run`, so there is no lock.

## ABI 9: the right eye (laz-1113)

`AZH_SCREEN_RIGHT` is 4 and `AZH_SCREEN_ALL` is 7 (`screens` is a bit mask: TOP 1, BOTTOM 2, RIGHT 4). The host reads
`citra_render_3d` once, in `azh_boot`, with an allow-list: absent or `off` keeps the default crop, `side-by-side-full`
selects the stereo crop, and every other value (`side-by-side`, `anaglyph`, `interlaced`, `reverse-interlaced`,
`cardboard`) makes `azh_boot` return `AZH_E_ARG` naming the two allowed values, because those modes keep the frame size
and change only its pixels. Stereo needs `citra_resolution_factor=2` (refused with `AZH_E_ARG` otherwise); the frame is
then 800x960 and content fills rows 240 to 719 only (measured, `docs/reviews/p12-s2-report.md`):

| Screen | Rectangle in the frame (x, y, w, h) |
|---|---|
| left eye (`TOP`) | 0, 240, 400, 240 |
| right eye (`RIGHT`) | 400, 240, 400, 240 |
| bottom (`BOTTOM`) | 40, 480, 320, 240 (a second copy sits at x 440 and is not used) |

PNG shots add `<prefix>_right.png` (in a batch `shot_<frame>_right.png`). `RIGHT` without stereo is `AZH_E_ARG`.
A raw shot needs a 400x240 top rectangle, so it works at factor 1 and under stereo (left eye and bottom as before). A
raw shot of `RIGHT` alone copies the right eye into the map's top slot, so the map and `AZH_WATCH_AREA_OFF` stay put;
`RIGHT` together with `TOP` or `BOTTOM` in a raw shot is `AZH_E_ARG`. The host does no touch work under stereo: the core
reports a stale position for x >= 140 there (`mouse_tracker.cpp:74-81`), so the Python layer refuses touch. `azhost run`
adds the right PNG to each `--shot` when `--opt citra_render_3d=side-by-side-full` is on its command line. No function
was added: the new calls are the existing ones with the wider mask.

## ABI 10: registers, step, breakpoints, watchpoints (laz-1111, laz-1112; core lazpy.4)

The calls above (`azh_regs`, `azh_set_reg`, `azh_step`, `azh_break`, `azh_watch`) need a core that exports the matching
`lazpy_` functions; on another core they return `AZH_E_NEEDS_LAZPY_CORE`, and `azh_break` returns `AZH_E_UNSUPPORTED`
under the interpreter. A breakpoint, a watchpoint or a thread-switch end gives the new stop reasons 8 to 10
(`AZH_STOP_BREAKPOINT`, `AZH_STOP_WATCHPOINT`, `AZH_STOP_THREAD_SWITCH`) and fills the `stop_*` fields of `azh_result`;
the frames counted are the completed ones. While the host is stopped, `azh_save_state` is `AZH_E_ORDER` until the next
run, load or reset. Touch under stereo works in left-eye coordinates on lazpy.4 (the ABI 9 refusal is gone). The
state meta ABI stays 3. `docs/USING.md` section 12d is the Python view.

## ABI 11: camera and NFC tag, the event list, `frame_open` (laz-1600; core lazpy.5)

Six calls for the guest's cameras and NFC reader: `azh_camera`, `azh_nfc_place`, `azh_nfc_remove`, `azh_nfc_state`,
`azh_nfc_read` and `azh_events`. They need a core that exports all five of `lazpy_camera_frame`, `lazpy_nfc_place`,
`lazpy_nfc_remove`, `lazpy_nfc_state` and `lazpy_nfc_read`; the host decides by the exports, never by the version text
(a dev core may still call itself lazpy.4). A core with only some of the five is refused at `azh_open`
(`AZH_E_CORE`, "half-exported core").

**Order of checks**, the same in every call: not booted, `AZH_E_ORDER`; exports missing, `AZH_E_NEEDS_LAZPY_CORE`
"camera / nfc needs core lazpy.5"; a frame open (a debug stop left it, see `frame_open`), `AZH_E_ORDER` "a frame is open:
run on first"; the arguments, `AZH_E_ARG`; then the core. `azh_events` skips the open-frame step.

**Core codes**, frozen: -1 `AZH_E_ORDER`; -2 `AZH_E_ARG` "not a plain (unencrypted) tag file; this project has no keys"; -3 `AZH_E_ARG`; -4 `AZH_E_ORDER` "a tag is on the reader: nfc_remove() first"; -5 `AZH_E_ORDER` "no tag
on the reader"; any other code `AZH_E_CORE`.

**Arguments.** A camera is 0..2; a picture is w and h 1..`AZH_CAMERA_MAX_SIDE` (2048), `w*h*3` RGB bytes, rows top to
bottom; the host passes the bytes to the core, which copies them. A tag is exactly `AZH_NFC_TAG_BYTES` (540) bytes, and
`azh_nfc_read` takes a 540-byte buffer. `azh_nfc_remove` returns no bytes: read first.

**The event list.** `azh_events(ev, n)` stores a copy of the `azh_event` structs for the next `azh_run` only (a second
call replaces it, n 0 clears it); the data pointers belong to the caller, who keeps them alive until that `azh_run`
returns. Kinds: `AZH_EV_CAMERA` (cam, then w, h, len = w*h*3 and data, or data NULL for black), `AZH_EV_NFC_PLACE` (data,
len 540), `AZH_EV_NFC_REMOVE` (no data). Rules, checked by `azh_run` against its batch before anything changes
(`AZH_E_ARG`, the text starts "azh_run: event I:" with the index of the first bad one): at most `AZH_EVENTS_MAX` (10000)
events; `frame` in 1..the batch's frames and never falling (two events on one frame run in list order); the sum of all
`len` at most `AZH_EVENTS_MAX_BYTES` (64 MiB). An event at frame 1 while a frame is open is `AZH_E_ORDER` ("a frame is
open: run on first"). The host applies an event at the start of its frame, after that frame's inputs. A core error stops
the batch before that frame (`frames_run` counts the frames before it) with the code above and the text "frame N: <text>".
What was already done for frame N stays done: its input records are applied (a button they press is still held in the next batch), and so
are the events before the refused one, on frame N too (a tag taken off by one event stays off when the next one's tag is refused). The
wireless packets of the whole batch are lost.
The list is dropped however `azh_run` ends, and by `azh_close`, `azh_reset`, `azh_load_state` and `azh_state_mem_load`. A reset or
load that is refused (`AZH_E_ORDER`, a bad path, a damaged or foreign state) changes nothing: it keeps the list, the wireless
packets of the last batch and the wireless switch. A load that fails later, once the guest has run, drops the list and the packets.

**`azh_result.frame_open`** (int32, the last field, offset 364; the struct stays 368 bytes): 1 when the batch or step ended
inside a frame (a breakpoint, watchpoint or thread-switch stop), else 0. A step at a frame boundary gives 0. The host sets
it from its own open-frame flag, not from the core's step record. `AZH_MAX_FIELDS` is 256; the layout has 201 rows.
The state meta ABI stays 3.

### Local wireless (laz-1620; core lazpy.5)

Four calls: `azh_net_enable(mac)`, `azh_net_put(buf, len)`, `azh_net_take(buf, cap, &len)` and `azh_net_state(out[4])`. They need a
core that exports all four of `lazpy_net_enable`, `lazpy_net_take`, `lazpy_net_put` and `lazpy_net_state`; the host decides by the
exports, never by the version text. A core with only some of the four is refused at `azh_open` (`AZH_E_CORE`, "half-exported core").
The core keeps the packets the app sends in an outbox; after every finished frame the host empties it into a batch buffer, marks each
packet with its frame, and `azh_net_take` hands the lot over once per batch. The batch buffer is 8 MiB and is allocated by
`azh_net_enable`.

**Order of checks**: not booted, `AZH_E_ORDER`; exports missing, `AZH_E_NEEDS_LAZPY_CORE` "local wireless needs core lazpy.5"; for
`azh_net_enable` with an address and for `azh_net_put` only, a frame open, `AZH_E_ORDER` "a frame is open: run on first"; then the
call's own state and arguments (`azh_net_put` while wireless is off: `AZH_E_ORDER` "wireless is off"; then `AZH_E_ARG`); then the core.
`azh_net_enable(NULL)`, `azh_net_take` and `azh_net_state` work with a frame open: whole frames finished before a break have packets
to give.

**`azh_net_enable(mac)`**: after the boot, 6 bytes. The core's -2 (the app has wireless open already) is `AZH_E_ORDER` "the app
already has local wireless open: join before the app opens it"; the core's -1 is `AZH_E_ORDER`; no memory for the buffers is
`AZH_E_NOMEM` and wireless is off again. `azh_net_enable(NULL)` tells the core off, frees the buffers and is `AZH_OK` on any booted
core with the exports. `azh_reset`, `azh_close` and a state load that worked switch it off as well.

**`azh_net_put(buf, len)`**: any number of packets (0 is fine), before `azh_run`. The whole buffer is checked before the first packet
goes to the core (`AZH_E_ARG`, "azh_net_put: packet N: <why>", N the index of the first bad one); then one core call per packet. A
packet nobody is listening for is dropped and the call is still `AZH_OK`; any other core refusal is `AZH_E_CORE` "azh_net_put: the
core refused packet K (code C)". Packets 0 to K-1 are then already in, so do not repeat the call: they would arrive twice.

**`azh_net_take(buf, cap, &len)`**: gives, for each packet sent in the last batch, an i32 `frame` (the batch frame it was sent in,
little-endian) and then the packet. `*len` is the byte count (0 when wireless is off or nothing was sent) and the buffer is emptied. A
`cap` below the bytes waiting is `AZH_E_ARG` with `*len` the size needed and nothing lost. Every `azh_run` empties the buffer first,
also a call that is refused, and a failed batch leaves it empty; both state loads empty it too, unless the load is refused.

**`azh_net_state(out)`**: four int32 values: open, open by the guest, connection status, node id. It works whether or not
`azh_net_enable` was called.

**The packet**, little-endian, read and written byte by byte: `u32 size`, `u8 type`, `u8 channel`, `u8 src[6]`, `u8 dst[6]`,
`u16 zero` (20 bytes), then `size` data bytes. `size` is at most 4096, `type` is 0 to 5 and `zero` is 0.

**Limits.** At most 512 packets or 1 MiB sent by the app in one frame: more is `AZH_E_IO` "wireless: sent more than 512 packets or 1
MiB in frame N" and the batch ends. At most 8 MiB in one batch's buffer: more is `AZH_E_IO` "wireless: more than 8 MiB in one batch
by frame N"; N is the batch frame. A core that reports more bytes than the host's buffer holds is `AZH_E_CORE` "wireless: the core
reported B bytes in frame N, the buffer holds C", with nothing read. Each of these errors hides the stop reason of its own frame: `stop_reason` is 0
even when the guest also exited, broke or hit a breakpoint in that frame. `azh_step` leaves its frame open; the packets of that frame come
with the `azh_run` that finishes it.

**A copy with wireless on cannot be saved**, because a state does not hold the link: `azh_save_state` and `azh_state_mem_save` are
`AZH_E_ORDER` "wireless: switched on for this copy, and a state cannot hold the link: switch it off first", with nothing written. Only
the switch counts, never whether the app has wireless open. A state load that worked
(`azh_load_state`, `azh_state_mem_load`) switches wireless off, as a reset does: the link is not in a state, and the console address
the guest reads comes from the state. To go on, call `azh_net_enable(mac)` again after the load; it is `AZH_E_ORDER` when the
loaded state's app has wireless open already.

## ABI 12: system controls (laz-2500; core lazpy.6)

Sixteen calls: `azh_lid_set`, `azh_lid_get`, `azh_battery_set`, `azh_battery_get`, `azh_power_press`, `azh_voice_mask`,
`azh_voice_table`, `azh_tex_watch`, `azh_tex_list`, `azh_read_phys`, `azh_slider`, `azh_steps`, `azh_cycles`,
`azh_cheat_count`, `azh_cheat_get` and `azh_cheat_set`. They need core lazpy.6. The host decides by the core's exports,
never by the version text. The exports come in parts: lid and battery; POWER; voices; textures and physical memory;
drain; slider; steps; cycles; cheats. A core without a part gives `AZH_E_NEEDS_LAZPY_CORE` for that part's calls. A core
with only some exports of a part is refused at `azh_open` (`AZH_E_CORE`, "half-exported core").

**When.** After a successful `azh_boot`, between frames, on the thread that runs the frames. The host checks the boot. It
does not check the thread. While a frame is open (a debug stop left it, see `frame_open`), `azh_read_phys` and the eight
calls that change something are refused with `AZH_E_ORDER` "a frame is open: run on first", and nothing is kept:
`azh_lid_set`, `azh_battery_set`, `azh_power_press`, `azh_voice_mask`, `azh_tex_watch`, `azh_slider`, `azh_steps` and
`azh_cheat_set`. The calls that only read a value are let through.

**Order of checks**: not booted, `AZH_E_ORDER`; export missing, `AZH_E_NEEDS_LAZPY_CORE` "<call> needs core lazpy.6"; the
open frame, `AZH_E_ORDER`; the arguments, `AZH_E_ARG`; for `azh_tex_list` textures not watched, `AZH_E_ORDER`; then the
core.

**Returns.** `AZH_OK`, except: `azh_lid_get` returns 1 or 0, `azh_voice_table` and `azh_tex_list` the rows written,
`azh_cheat_count` the count. All return a negative `AZH_E_*` code on error.

**Core codes**: -1 `AZH_E_ORDER` (no running game or no such data: for the voice calls also a sound engine that is not
the high-level one); -3 `AZH_E_ARG`; -4 and -5 `AZH_E_ORDER`; -6 `AZH_E_ORDER` "the software renderer keeps no texture
list"; any other code `AZH_E_CORE`. For `azh_power_press` alone, -1 is "the app has not started its applet service yet"
and -3 is `AZH_E_ORDER` "the lid is closed"; its -4 is "a message to the app is still unread". In Python the
`AZH_E_ORDER` of these calls is a `StateError`.

### The calls

| Call | Arguments |
|---|---|
| `azh_lid_set(open)` | 0 closed, 1 open. The value it already has does nothing |
| `azh_lid_get()` | none |
| `azh_battery_set(level, charging, adapter)` | `level` 0..5, `charging` and `adapter` 0 or 1; -1 leaves that one. One bad value writes nothing |
| `azh_battery_get(out)` | `int32_t out[3]`: level, charging, adapter |
| `azh_power_press()` | none |
| `azh_voice_mask(muted)` | bit n mutes voice n, 0..23; a higher bit is `AZH_E_ARG`. The mask replaces the one before |
| `azh_voice_table(out, row_words, rows)` | `out` holds `row_words * rows` words; neither is 0 |
| `azh_tex_watch(on)` | 0 or 1; 1 again empties the list |
| `azh_tex_list(out, row_words, rows, &dropped)` | as for the voice table; `dropped` is not NULL |
| `azh_read_phys(addr, out, len)` | `len` above 0, all of it inside one region: VRAM, DSP RAM, FCRAM or the New 3DS extra RAM. Else `AZH_E_ARG`. What the GPU still holds of the range is written back first |
| `azh_slider(percent)` | 0..100, or -1 for the core option's value. The app sees the new value in the next frame |
| `azh_steps(total, per_hour)` | each -1 (the core's own) or more; `per_hour`, the steps of each past hour, is at most 65535 (more is the core's `AZH_E_ARG`) |
| `azh_cycles(&out)` | `uint64_t`: CPU cycles since boot, 268,111,856 a second |
| `azh_cheat_count()` | none |
| `azh_cheat_get(index, name, max, &on)` | `index` from 0 below the count; `name` gets at most `max - 1` bytes and a 0; `max` above 0; `on` 0 or 1 |
| `azh_cheat_set(index, on)` | `index` from 0 below the count and at most 4095; `on` 0 or 1. The cheat file is not written |

**The lid and POWER** change what the app is told. Frames go on while an app sleeps, because only the app waits. A closed
lid asks the app to sleep; opening it wakes the app; a HOME press waits while the lid is closed. After `azh_power_press`
an app booted without the core's HOME option is ordered to close. With the option it first gets the POWER click and, when
it has read it and no HOME Menu is there, the order to close.

**Rows.** Both calls write at most `rows` rows of `row_words` words of 32 bits. A longer row's rest is zero; a shorter row
is cut.

A voice row has 40 words, and there are 24 rows at most, in voice order, as they were at the end of the last audio frame.

| Word | Value |
|---|---|
| 0, 1 | enabled; sync count |
| 2, 3, 4 | the current buffer's format (0 PCM8, 1 PCM16, 2 ADPCM), mono or stereo (the DSP's own number), looping |
| 5..16 | gains, 3 mixes of 4, float bits |
| 17, 18 | rate multiplier, float bits; interpolation mode |
| 19..22 | sample number; buffer physical address; buffer length in samples; buffer id (0 = none) |
| 23 | buffers queued |
| 24..31 | the 16 ADPCM coefficients, two per word, the first in the low half |
| 32 | ADPCM yn1 (low half) and yn2 (high half), after the buffer was decoded |
| 33 | id of the buffer that ended last |
| 34..39 | zero |

Words 32 and 33 read 0 after a load until the voice decodes or finishes a buffer. A muted voice still plays; it is left
out of the mix.

A texture row has 16 words. Rows come in the order of first use. The list is that of the last frame that drew. It keeps
1024 rows; `dropped` counts the uses that found it full and their row not in it.

| Word | Value |
|---|---|
| 0 | kind: 0 2D texture, 1 cube face, 2 shadow, 3 colour target, 4 depth target |
| 1 | cube face 1..6 (+X -X +Y -Y +Z -Z); a shadow row may hold its binding + 1; else 0 |
| 2, 3, 4 | physical address, width, height |
| 5 | the PICA's format number: texture, colour or depth, by the kind |
| 6, 7, 8 | levels; stride in pixels; uses |
| 9 | bit 0: flipped |
| 10, 11 | targets, from the last draw: viewport left and bottom, width and height (low and high 16 bits); else 0 |
| 12..15 | zero |

### Loads, resets and states

What the caller set with `azh_battery_set`, `azh_slider`, `azh_steps`, `azh_voice_mask`, `azh_tex_watch` and
`azh_cheat_set` is sent again after an `azh_load_state`, `azh_state_mem_load` or `azh_reset` that worked. A value left at
-1, and a slider set back to -1, are not sent. A send the core refuses is a warning in `host.log`; the load still returns
`AZH_OK`. The lid and POWER are not sent again. `azh_close` forgets everything.

No struct, field or layout row was added, and the state meta ABI stays 3.

### Also changed

- **Loads drain first with the core's own drain** where it has one (lazpy.6). While the debugger holds a stop, a load is
  `AZH_E_SAVESTATE` "the guest is stopped: run on first". A drain that does not finish is "drain timed out", as before.
- **A write into the app's code takes effect at once** (`azh_write`, core lazpy.4 and later): the host drops the
  translated code of all cores, and breakpoints stay. The code range comes from the header of a `.3dsx`, `.cxi` or ELF
  file; for another file it is 0x00100000 to 0x04000000.
- **An encrypted app** gets the `AZH_E_BOOT` text "<file> is encrypted. libazahar runs unencrypted homebrew only."

### Tested

On the Mac, on a lazpy.6 core with this project's test apps (`tests/python/test_p25_live.py`, through the Python layer):
battery, slider and steps sent again after an in-memory load and a reset; a cheat switched off; the cycle count over 60
frames; a code write; lid close, sleep and wake, also from a saved state; an app that allows sleep late; POWER with and
without the HOME option; a muted voice; the texture and target list, and reads of physical memory. States written on
lazpy.5 and lazpy.6 load on the other. The slider and the battery reach the app in the next frame
(`tests/python/test_p26_live.py`). Not tested: voice mask, cheat and texture watch sent again, and `azh_load_state` for
the values sent again. `tests/python/test_p26_live.py`
also passed on one Windows PC. On Linux this version was built and run in GitHub's
CI only, and these tests did not run there (they need the app built from source; `STATUS.md`).

## ABI 13: the call log and the draw list (core lazpy.7)

Three calls, all off until asked for. They only read the guest and change no state file. `host/azhost.h` holds the one
description of the core's exports, the ring file and the row layouts; this section does not repeat the fields.

- `azh_calls_watch(path, mode)`: `mode` is `AZH_CALLS_OFF`, `AZH_CALLS_SERVICES` or `AZH_CALLS_ALL`. It makes the ring
  file at `path` (an `azh_call_head`, `AZH_CALL_ROWS` rows of `azh_call_row` and `AZH_CALL_THREADS` entries of
  `azh_call_thread`), and the core writes into it. `path` is not used with `AZH_CALLS_OFF`. A file that cannot be made
  is `AZH_E_IO`. **The log hides nothing**: the rows can hold a profile's user name, a friend code and file paths.
- `azh_draw_watch(on)`: starts or stops the draw list: 0 off, 1 the list and the command words, 3 (core lazpy.14) the
  pixels too.
- `azh_gpu_load(out, words)`: copies up to `AZH_GPU_LOAD_WORDS` words of the last frame's load (`AZH_LOAD_*`) and
  returns their number; `AZH_E_ORDER` without `azh_draw_watch`.
- `azh_draw_list(out, row_words, rows, dropped)`: copies the rows of the last frame as `azh_draw_row`
  (`AZH_DRAW_WORDS` words each), returns their count and sets `*dropped` to the rows the list could not hold. Without
  `azh_draw_watch(1)` it is `AZH_E_ORDER`.

The calls are for a booted host, on the emulation thread, between frames; a frame that a debug stop holds open is
refused with `AZH_E_ORDER`. A core without the export gives `AZH_E_NEEDS_LAZPY_CORE`. What was switched on is switched on
again after `azh_load_state`, `azh_state_mem_load` and `azh_reset`; the draw list is then empty and the log gets a mark
row. The worker's operations are `calls_watch`, `draw_watch`, `draw_list` and `gpu_load`.

No struct of the layout check changed; the state meta ABI stays 3.

**Tested** through the Python layer on a Mac and one Windows PC, with this
project's test app (`tests/python/test_p30_calls_live.py`, `test_p30_draws_live.py`). Those tests also pass on GitHub's Linux machine (software Vulkan). Not tried on a real 3DS.

## `azhost layout`

Taken 2026-12-03 from a build of ABI 6 (ABI 6 adds `batch.exact_inputs`, `batch.stop_on_fault`, the six `result.fault_*` rows, the stop reason `AZH_STOP_FAULT` and a 9-int input record with the C-stick in fields 7 and 8; the script reader of `azhost` read 7 fields then; ABI 8 reads 7, 9 or 15; the ABI 8 rows are below). Each row is `name offset size`.

<details>
<summary>The full output of <code>build/azhost layout</code> (165 lines)</summary>

```
abi=7
shot.frame 0 4
shot.screens 4 4
shot.format 8 4
shot.__size__ 0 12
batch.frames 0 4
batch.n_shots 4 4
batch.shots 8 768
batch.shot_dir 776 1024
batch.sd_file 1800 1024
batch.sd_text 2824 256
batch.sd_every 3080 4
batch.debug_text 3084 256
batch.wall_limit_ms 3340 4
batch.sd_from_end 3344 4
batch.n_watch 3348 4
batch.watch_every 3352 4
batch.watch 3356 256
watch.addr 0 4
watch.words 4 4
watch.__size__ 0 8
batch.exact_inputs 3612 4
batch.stop_on_fault 3616 4
batch.__size__ 0 3620
result.frames_run 0 8
result.first_frame 8 8
result.last_frame 16 8
result.stop_reason 24 4
result.shots_done 28 4
result.wall_s 32 8
result.vblanks 40 8
result.message 48 256
result.watch_rows 304 4
result.watch_status 308 4
result.fault_frame 312 8
result.fault_count 320 4
result.fault_addr 324 4
result.fault_pc 328 4
result.fault_kind 332 4
result.fault_size 336 4
result.__size__ 0 344
stats.frames 0 8
stats.wall_s 8 8
stats.user_s 16 8
stats.sys_s 24 8
stats.peak_rss 32 8
stats.core_name 40 64
stats.core_version 104 128
stats.is_lazpy_core 232 4
stats.__size__ 0 240
thread.tid 0 4
thread.pid 4 4
thread.status 8 4
thread.core 12 4
thread.priority 16 4
thread.flags 20 4
thread.pc 24 4
thread.lr 28 4
thread.sp 32 4
thread.cpsr 36 4
thread.__size__ 0 40
layout.abi 0 4
layout.size_batch 4 4
layout.size_result 8 4
layout.size_stats 12 4
layout.size_layout 16 4
layout.map_size 20 4
layout.map_px_off 24 4
layout.map_px_size 28 4
layout.off_heartbeat 32 4
layout.off_stop 36 4
layout.off_msg 40 4
layout.off_px_frame 44 4
layout.n_fields 48 4
layout.fields 52 7680
layout.__size__ 0 7732
map.magic 0 8
map.version 8 4
map.header_size 12 4
map.heartbeat 16 8
map.stop_code 24 4
map.msg_len 28 4
map.message 32 1024
map.dims 1056 16
map.px_frame 1072 8
map.frame_total 1080 8
map.vblanks_total 1088 8
map.msg_seq 1096 4
map.pid 1100 4
map.exit_code 1104 4
map.pixels 4096 691200
map.watch_rows 696320 4
map.watch_row_bytes 696324 4
map.watch_words 696328 4
map.watch_seq 696332 4
map.watch_first 696336 8
map.watch_data 696384 4194240
map.__size__ 0 4890624
const.AZH_OK 0 0
const.AZH_E_ARG -1 0
const.AZH_E_ORDER -2 0
const.AZH_E_CORE -3 0
const.AZH_E_BOOT -4 0
const.AZH_E_VULKAN -5 0
const.AZH_E_IO -6 0
const.AZH_E_NOMEM -7 0
const.AZH_E_UNSUPPORTED -8 0
const.AZH_E_NEEDS_LAZPY_CORE -9 0
const.AZH_E_SAVESTATE -10 0
const.AZH_E_UNMAPPED -11 0
const.AZH_EXIT_OK 0 0
const.AZH_EXIT_USAGE 2 0
const.AZH_EXIT_BOOT 3 0
const.AZH_EXIT_CORE 4 0
const.AZH_EXIT_VULKAN 5 0
const.AZH_EXIT_IO 6 0
const.AZH_EXIT_NEEDS_LAZPY 7 0
const.AZH_EXIT_UNSUPPORTED 8 0
const.AZH_EXIT_STATE 9 0
const.AZH_EXIT_GUEST_EXITED 10 0
const.AZH_EXIT_GUEST_ERROR 11 0
const.AZH_SCREEN_TOP 1 0
const.AZH_SCREEN_BOTTOM 2 0
const.AZH_SCREEN_BOTH 3 0
const.AZH_SCREEN_RIGHT 4 0
const.AZH_SCREEN_ALL 7 0
const.AZH_FMT_PNG 0 0
const.AZH_FMT_RAW 1 0
const.AZH_STOP_FRAMES 0 0
const.AZH_STOP_SD_TEXT 1 0
const.AZH_STOP_DEBUG_TEXT 2 0
const.AZH_STOP_GUEST_BREAK 3 0
const.AZH_STOP_GUEST_EXITED 4 0
const.AZH_STOP_GUEST_ERROR 5 0
const.AZH_STOP_WALL_LIMIT 6 0
const.AZH_STOP_FAULT 7 0
const.AZH_FAULT_LOAD 1 0
const.AZH_FAULT_STORE 2 0
const.AZH_IN_CSTICK_X 7 0
const.AZH_IN_CSTICK_Y 8 0
const.AZH_ABI_VERSION 9 0
const.AZH_STATE_META_ABI 3 0
const.AZH_THREAD_CURRENT 1 0
const.AZH_MAX_SHOTS 64 0
const.AZH_PATH_MAX 1024 0
const.AZH_INPUT_INTS 15 0
const.AZH_SCRIPT_INTS 7 0
const.AZH_IN_ACCEL_X 9 0
const.AZH_IN_ACCEL_Z 11 0
const.AZH_IN_GYRO_X 12 0
const.AZH_IN_GYRO_Z 14 0
const.AZH_ACCEL_NEUTRAL_Z -1000 0
const.AZH_IN_FRAME 0 0
const.AZH_IN_BUTTONS 1 0
const.AZH_IN_TOUCH_X 2 0
const.AZH_IN_TOUCH_Y 3 0
const.AZH_IN_TOUCH_DOWN 4 0
const.AZH_IN_CIRCLE_X 5 0
const.AZH_IN_CIRCLE_Y 6 0
const.AZH_MAX_INPUTS 1000000 0
const.AZH_BUTTONS_MASK 53247 0
const.AZH_CIRCLE_MAX 32767 0
const.AZH_SD_EVERY_DEFAULT 30 0
const.AZH_MSG_MAX 256 0
const.AZH_MAX_FIELDS 192 0
const.AZH_MEM_MAX_LEN 67108864 0
const.AZH_MAX_WATCH 32 0
const.AZH_WATCH_MAX_WORDS 256 0
const.AZH_WATCH_EVERY_MAX 100000 0
const.AZH_WATCH_AREA_OFF 696320 0
const.AZH_WATCH_AREA_BYTES 4194304 0
const.AZH_WATCH_HDR_BYTES 64 0
const.AZH_WATCH_ROW_HDR 16 0
```

</details>

## In-memory state header (laz-1104)

`host/rawstate.c` (pure) encodes and decodes the 104-byte header, little endian: `AZRS`, version u32 (`AZH_RAW_STATE_VERSION`, 1),
`k` u32, 0 u32, `frame_total` u64, `vblanks_total` u64, the app's sha256 (64 lowercase hex digits), payload length u64.
The payload length must be exactly the rest of the buffer. The header holds no `AZH_ABI_VERSION`, so a host ABI bump
does not refuse an old raw state; only the raw version and the core can. The app hash is taken once at boot and reused
by every save and load check.
