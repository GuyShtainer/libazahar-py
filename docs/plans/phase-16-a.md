# Phase 16 plan, part A: camera, NFC tags, small follow-ups, and the frame shared with part B

Written 2026-12-22 by the part A planner. Nothing was built or run for this plan. AZ = `dl/azahar-src/build-src/azahar-unified-source-2126.2/src`
(patches 0000-0020 applied). Marks: **[S]** read in source, **[M]** measured earlier, **[I]** inference. Lines move: every lane re-greps its
anchors first. The conditions of `docs/reviews/p16-ip-report.md` bind every lane.

## 0. The shared frame (part B builds inside this)

| Thing | Value | Part A takes | Free for part B |
|---|---|---|---|
| Core version | `lazpy.5`, ONE rebuild per platform | - | - |
| Patches | after 0020 | `0021-lazpy-camera`, `0022-lazpy-nfc` | **B1** `0023-lazpy-net`, **B2** `0024-lazpy-linux`, **B3** `0025` spare (SD fix, if it is in the core) |
| Core exports | 12 today | 5: `lazpy_camera_frame`, `lazpy_nfc_place`, `_remove`, `_state`, `_read` | **B4** `lazpy_net_*` |
| Host ABI | 10 -> **11**, once | 6 calls (section 4.3) and `azh_result.frame_open` | **B5** `azh_net_*`, plus any new struct of its own |
| Live protocol | 7 -> **8**, once | start key `camera`; ops `camera`, `nfc` | **B6** key/op name `wireless` (version 1 may only refuse it) |
| Test apps | `testapp/` hash stays pinned | new `testapp-camnfc/` | `testapp-uds/`, `testapp-sdopen/` |
| CI optional inputs | `probe_app old_core source_app` | adds `camnfc_app` | adds its own names |

Rules for the frame:
- **Numbers are bumped once, by part A's lanes H (ABI) and LV (protocol).** Part B adds its calls to ABI 11 and its key to protocol 8 without
  another bump. `azh_result` grows by `frame_open` only; part B adds nothing to that struct.
- `core/PIN*` `LAZPY_REV=5`, the version text in patch 0005 and `RELEASE_REV` belong to the core freeze (step B, main loop).
- The wireless spike's branch `p16-ws` also has a file called `0021-*`. It is throwaway: never merge it. The real one is 0023.
- Patches apply with fuzz 0. 0021-0025 all touch `citra_libretro/CMakeLists.txt` and `libretro.osx.def`. Each lane writes its patch on top of
  0020; the freeze re-makes the later ones on top of the earlier ones. All other code goes in new files to keep that mechanical.
- Old savestates must still load, and a lazpy.5 state must load on lazpy.4 when it holds no tag. So **no patch of part A changes a `serialize`**.

## 1. Exit gate of part A

1. A guest app receives the picture the script gave, exact to the pixel at 1:1 size, on the Mac and the PC (T1).
2. A guest app finds, reads and writes a synthetic tag, and the script gets the written bytes back (T7, T8).
3. Two equal runs with camera and NFC changes give the same log, screens and app memory (T4, T9).
4. A state taken in the middle of a capture, and one with a tag on the reader, load in a new process and go on as the unbroken run (T5, T10).
5. A live session that changed the picture and placed a tag replays from its recipe to the same last frame (T14).
6. An encrypted, short or long tag file is refused with a clear error; no path takes a key (T11).
7. Old states load on lazpy.5; `gate_f2`, `gate_c`, the golden run and the full suite are green on both machines.
8. Follow-ups of section 5 are built or dropped as written there. Items moved with Evidence, hours booked, one opus as-built review.
Not in this gate: push, release, `release-legal-audit` (all need Guy's word).

## 2. What a caller writes

### 2.1 Camera
```python
emu = Emulator(app, workdir, camera="room.png")                 # all three cameras
emu = Emulator(app, workdir, camera={"outer": "room.png", "inner": "face.png"})
emu.set_camera("other.png", which="outer")                      # from the next frame on; None = black
emu.run(600, camera=[(120, "b.png"), (300, None, "inner")])     # change before frame 120 / 300 of this batch
```
- `which`: `"all"` (default), `"outer"` (both outer lenses), `"outer_right"`, `"outer_left"`, `"inner"`. Core ids: 0 outer right, 1 inner, 2 outer left.
- A picture is a PNG path, a numpy `(H, W, 3|4)` uint8 array, or `(width, height, rgb_bytes)`. "Frames" are the `run(camera=[...])` list.
- PNG: 8-bit grey, grey+alpha, RGB, RGBA or palette, not interlaced; alpha is ignored. Size 1x1 to 2048x2048.
- The core fits the picture to the size the guest asked for: fill, keep the shape, cut the overhang equally (nearest pixel, whole numbers). Same
  size = pixels untouched. Then the guest's own flip, then RGB565 or YUV422.
- **The guest gets the picture that is set when its capture completes** (67 ms of guest time at the default 15 fps). Never the clock.
- The service mirrors the inner camera by default [S cam.cpp DriverInitialize]. USING says so, or people will report it as a bug.
- Lens effects (sepia and so on), exposure and noise filters do nothing. The computer's own camera is never opened.

### 2.2 NFC
```python
tag = make_test_tag(serial=1, name="lazpy")          # 540 bytes; path="t.bin" also writes the file
emu = Emulator(app, workdir, nfc=tag)                # on the reader from the start
emu.nfc_place(tag)                                   # bytes or a path; may be called before the guest searches
emu.nfc_wait_searching(max_frames=600)               # runs frame by frame until the guest searches; returns the frames run
emu.nfc_state()                                      # NfcState(state="searching", tag_on=False)
data = emu.nfc_read()                                # the tag's bytes as the guest last wrote them
data = emu.nfc_remove()                              # takes it off, returns the same bytes
emu.run(600, nfc=[(200, tag), (400, None)])
```
Two choices that differ from Azahar's own front ends, both closer to a real reader:
- **D1. A tag may be placed at any time.** Azahar refuses unless the guest is searching at that moment. `StartDetection` already picks up a tag
  that is in range [S nfc_device.cpp:227], so we set "in range" and the next scan finds it.
- **D2. The tag stays until `nfc_remove`.** Azahar takes it off by itself after 3 s of guest time without a call. That timer stands in for
  a hand; here the script is the hand. The timer stays for tags that are not ours (none can exist).
- **D3. The tag is passed as bytes and lives in the saved state.** It is stored in the service's existing `amiibo_filename` string as
  `lazpy-tag:` plus the 540 bytes. No format change, no host path in a state (IP condition 4), no copy to keep in step. The caller's file is never
  written; to keep a guest's changes, save the bytes from `nfc_read` / `nfc_remove`.
- State names: `off, ready, searching, found, removed, mounted, partly_mounted` (core 0..6 in that order).

### 2.3 CLI and live
| Where | Form |
|---|---|
| `run` | `--camera [WHICH=]FILE` (repeatable), `--camera-at FRAME:[WHICH=]FILE\|none`, `--nfc FILE`, `--nfc-at FRAME:FILE\|none`, `--nfc-out FILE` (tag bytes after the run) |
| new command | `python -m libazahar make-test-tag OUT [--serial N] [--name TEXT] [--character N] [--app-id N]` |
| `live start` | `--camera [WHICH=]FILE` (repeatable), copied into the session |
| `live camera NAME FILE\|none [--which W]` | from the next `do` on |
| `live nfc NAME place FILE` / `remove [--out F]` / `read --out F` / `state` | between `do` calls |

- `FRAME:` is the digits before the first colon, so `120:C:\pics\a.png` works on Windows.
- No live `nfc wait`: with D1 a tag may be placed at any time, and `state` between two `do` calls answers the rest.
- `status` gains `camera` (which lenses have a picture), `nfc` (state, tag_on).

### 2.4 Resets, states, recipes
| Event | Camera picture | Tag |
|---|---|---|
| `load_state`, in-memory load | unchanged: the script's current picture | the state's tag, or none; what was on the reader is gone |
| `Emulator(state=S, camera=P)` | P | the state's tag |
| `Emulator(state=S, nfc=T)` | - | T; refused if S already holds a tag |
| `reset()` | unchanged | none (a `nfc=` given at boot is not put back) |
| state from lazpy.4 or older | works | none |

Recipes replay both. The holder writes `# camera-at: FRAME WHICH PATH sha256=HEX` and `# nfc-at: FRAME PATH sha256=HEX` (or `none`), FRAME counted in
the segment (frames run + 1), and `live recipe` turns them into `--camera-at` / `--nfc-at`. A new segment (after a load or reset) opens with
the current pictures as `# camera:` lines; the tag comes back with the state. The changes are applied **inside the host's frame loop**, so the
replay is still one batch. Splitting it in Python would touch inputs, shots, watches and stops.

### 2.5 Misuse
| Mistake | Result (raised before anything changes) |
|---|---|
| Core older than lazpy.5, or the stock core | `NeedsLazpyCore`, "camera / nfc needs core lazpy.5" |
| Missing file, not a PNG, 16-bit or interlaced, over 2048, wrong array shape | `ArgumentError` naming the file and the fix; at boot, before the boot |
| Unknown `which`, one lens given twice at boot | `ArgumentError` listing the names |
| Event frame outside 1..frames, or not in rising order | `ArgumentError` before the batch |
| Tag not 540 bytes | `ArgumentError` "a tag file is 540 bytes, this has N" (no padding, no cutting) |
| 540 bytes, not the plain layout (an encrypted file included) | `ArgumentError` "not a plain (unencrypted) tag file; this project has no keys and cannot decrypt one" |
| `nfc_place` with a tag already on | `StateError` "a tag is on the reader: nfc_remove() first" |
| `nfc_remove` / `nfc_read` with none on | `StateError` "no tag on the reader" |
| `nfc_wait_searching` runs out | `StateError` with the last state; the frames stay run |
| Any of these after a debug stop left a frame open | `StateError` "a frame is open: run on first" |
| Same mistake inside a `run(...)` event list | the batch ends at that frame with the same error, text starts "frame N:" |
| Guest never opens the camera or reader | no error; `nfc_state()` says `off` |
| Guest writes no data back | `nfc_read` returns the tag as it was placed |
| Live holder older than protocol 8 | the usual "this session speaks protocol 7" refusal, exit 2 |

If `errors.py` has no fitting class for a row, use the nearest existing one; no new exception class.

## 3. The open facts, first

| # | Fact | Check | Pass | If it fails |
|---|---|---|---|---|
| F1 | State load during a capture | Reading done: events are saved by name; the queue is locked while a state loads, so the `ScheduleEvent` in `StartReceiving` is dropped and one completion event is left [S core_timing.cpp, cam.cpp:28-47]. **Run (lane A, on today's lazpy.4 core, blank camera):** save while the app waits for a frame, load in the same process and in a new one, 120 frames more | Frame counter goes on as in the unbroken run; no crash | C1 also cancels the receive on load and starts it again (~10 lines), T5 stays the proof |
| F2 | May a .3dsx open `cam:u` and `nfc:u`? | Reading done: no permission check exists (`sm/srv.cpp:144` is a TODO) [S]. **Run (lane A, same run):** the app logs the results of `camInit` and `nfcInit` | both 0 | Build the app as a `.cia` as well and test with that; +0.3 h in lane A |
| F3 | The tag timer after a restore | "remove amiibo event" is saved by name and re-bound [S nfc_device.cpp:49]. With D2 our tags have no timer, so nothing depends on it | T10: a tag is still there 400 frames after a restore | the timer guard is wrong; C2 fixes it |
| F4 | libctru's real names | **Done, pass:** all calls of section 4.5 exist in `/opt/devkitpro/libctru/include/3ds/services/{cam,nfc}.h` | - | - |
| F5 | Is the reader service there before the first frame? | Reading: the game loads in `retro_load_game` / context reset, before `retro_run` [S citra_libretro.cpp:541,689]. **Run (lane C2):** place a tag right after boot, before a frame | place returns 0, tag found by the guest | the host keeps the tag and places it after frame 1 (~15 lines in `guestdev.c`); the caller sees no change |
| F6 | An own PNG reader is needed | **Done:** `images.py:_decode_png` takes only the host's own PNG layout (one IDAT, RGBA, filter 0) [S images.py:71-100]; a user's PNG would be refused | - | lane G writes a general one |

F1 and F2 cost one lane-A run before any core work. Neither can stop the phase.

## 4. Changes by layer

### 4.1 Core patch 0021-lazpy-camera (lane C1, ~230 lines, most in a new file)
- New `citra_libretro/lazpy_camera.{h,cpp}` (GPLv2+, header comment as in `lazpy_debug.cpp`):
  - `static Picture g_pic[3]` (rgb bytes, w, h) behind no lock: written only between `retro_run` calls, read on the emulation thread (below).
  - `class LazpyCamera : public Camera::CameraInterface` keeps size, format and flip; `ReceiveFrame()` fits, flips, converts. Interface:
    AZ `core/frontend/camera/interface.h`. No picture = the same bytes as `BlankCamera` (0x8000 per u16 in YUV, 0 in RGB).
  - YUV layout per pixel pair: `Y0 | U<<8`, `Y1 | V<<8`, U and V averaged over the pair, Rec.601 in whole numbers. Model: `citra_qt/camera/camera_util.cpp:174-206`.
    Write the arithmetic new; do not copy the tables.
  - `LazpyCameraFactory` (`Create`, `CreatePreview`), config string = camera id.
  - `extern "C" int lazpy_camera_frame(uint32_t cam, const uint8_t* rgb, uint32_t w, uint32_t h)`: 0 ok, -3 bad argument; `rgb == NULL` clears.
- `citra_libretro.cpp:80 retro_init`: `Camera::RegisterFactory("lazpy", ...)`; `:105 retro_deinit`: clear the pictures.
- `core_settings.cpp` `ParseLazpyOptions` (~:1277): `Settings::values.camera_name[i] = "lazpy"`, `camera_config[i] = to_string(i)`, flip 0. No new core option. This also
  ends today's "Unknown camera" ERROR line.
- `core/hle/service/cam/cam.cpp`:
  - `StartReceiving` (~:191): `std::launch::async` -> `std::launch::deferred`. The picture is then read on the emulation thread at the completion event, not
    on a second thread at an unknown moment. This is what makes runs repeat. `CancelReceiving`'s `.wait()` just runs it and drops the result.
  - `LoadCameraImplementation` (~:1174-1177): `contexts[0]` -> `contexts[camera.current_context]`. Today a state load with context B active comes back with
    A's size, and the guest gets a wrong-size frame.
- `CMakeLists.txt:17-18`, `libretro.osx.def:29-40`, a "Modified by libazahar-py" notice in each file touched for the first time.

### 4.2 Core patch 0022-lazpy-nfc (lane C2, ~180 lines)
- `core/hle/service/nfc/nfc_device.cpp`:
  - Constant prefix `lazpy-tag:`; helper `LazpyTag(const std::string&)` -> pointer to the 540 bytes, or null unless the size is prefix + 540.
  - `LoadAmiibo` (:55): no usable `lazpy-tag:` string -> log and return false. **The file route and both non-plain branches (:97-110) go**, so nothing opens a
    file or invents a tag. Then `memcpy` to `tag.file`, `IsAmiiboValid`, state TagFound, events, `EncodedDataToNfcData`, as today.
  - New `LazpyPlace(bytes)`: -4 when `is_tag_in_range`; -2 when not valid; else set the string and `is_tag_in_range`; if the state is SearchingForTag call
    `LoadAmiibo`. In every other state it waits for `StartDetection` (:227).
  - `StartDetection` (:227): if the load fails, clear `is_tag_in_range` and the string.
  - `RescheduleTagRemoveEvent` (:1104): return early for our tag (D2).
  - `Flush` (:258): for our tag copy `tag.file` into the string instead of opening a file (:301). Without the prefix return `ResultOperationFailed`.
  - Random filler (~:630, ~:819, ~:875, ~:923, `AutoSeededRandomPool`): zeros instead, so a guest that writes a short block still gives equal runs.
- New `citra_libretro/lazpy_nfc.cpp`, all four take `Kernel().GetHLELock()` and get the module by `sm.GetService<Service::NFC::Module::Interface>("nfc:u")` as
  `citra_qt.cpp:3037` does; `try/catch` as in `lazpy_read_memory`:
  - `lazpy_nfc_place(const uint8_t*, uint32_t len)`, `lazpy_nfc_remove(void)`, `lazpy_nfc_state(uint32_t out[2])` (device state, tag on),
    `lazpy_nfc_read(uint8_t*, uint32_t len)`. Codes: 0 ok, -1 not running, -2 not a plain tag, -3 bad argument or size, -4 tag already on, -5 none on.
- `nfc.cpp:690-706` / `nfc.h:46`: one accessor for the device. `CMakeLists.txt`, `.def`, notices as above.
- Patch 0008 (no key loading) is not touched. Nothing named after the trademark in our files, exports or log lines.

**Export lists to extend, both patches (17 names):** `tests/gate_f2.py:255`, `tools/release_check.py:73`, `.github/workflows/core-win64.yml:280`, `core/README.md` patch
table (two rows; its Pin paragraph still says `LAZPY_REV=3`, fix it), `docs/map/runners.md` export line. Lane C2 does all of them for both patches.

### 4.3 Host, ABI 11 (lane H)
- `host/azhost.h:10` -> 11 with its history line; `AZH_STATE_META_ABI` stays 3. New calls, with the doc-comment style of ABI 10:
```c
int azh_camera(int32_t cam, const uint8_t *rgb, int32_t w, int32_t h);       /* NULL = black */
int azh_nfc_place(const uint8_t *tag, int32_t len);
int azh_nfc_remove(void);
int azh_nfc_state(int32_t out[2]);
int azh_nfc_read(uint8_t *out, int32_t len);
typedef struct { int32_t frame, kind, cam, w, h, len; const uint8_t *data; } azh_event;   /* kind 1 camera, 2 place, 3 remove */
int azh_events(const azh_event *ev, int32_t n);    /* for the next batch only; the caller keeps the data alive */
```
- New `host/guestdev.c` (~220 lines): binds the 5 exports like `host/dbg.c` (`azh__dbg_bind`: none 0, all 1, some -1 -> `AZH_E_CORE` in `host/core.c:112`), the
  `gate()` pattern (ORDER before boot, `AZH_E_NEEDS_LAZPY_CORE` on an older core), core codes -> messages of section 2.5, the event list.
- All six refuse with `AZH_E_ORDER` while `azh__dbg_midframe()` is 1.
- `run.c` `run_frames` (:429), after `apply_inputs(c, i)`: `rc = azh__events_at(i)`; an error ends the batch before that frame, text "frame N: ...". The list is checked
  whole at the start of the batch (frame range, order, sizes; at most 10000 events and 64 MiB) and dropped when the batch ends, on reset, load and close.
- `azh_result.frame_open` (int32, last field): 1 when the batch or step ended inside a frame; set beside `azh__dbg_fill_result(out)` (`run.c:486` and the step path).
- `libazhost.exports` (+6), layout table near `api.c:107`, `Makefile` (Mac and Windows source lists, :61, :130), `docs/HOST-API.md`.
- Pinned numbers: `tests/host/test_abi10.c:32` (`== 10` -> `>= 10`), new `test_abi11.c`, `tests/python/test_raw_state.py:44`, `test_memory.py:185` (new
  `size_result`), `test_abi.py:47`, `test_reset_probe.py:39`, `tests/test_version.c:23` (+lazpy.5 sample), `tests/p11_e2e.py:423` (accept lazpy.4 or later).
- `azhost_main.c`: no new flags. The Python CLI is the user's route; the C one exists for gates that do not need these.

### 4.4 Python and live
| File | Change | Lane |
|---|---|---|
| new `_picture_in.py` | general PNG reader (filters 0-4, several IDAT, bounded unpack), arrays, `(w,h,bytes)` -> RGB; `which` names -> camera ids | G |
| new `nfc.py` | `make_test_tag`, `check_tag` (size, plain layout), `NfcState`, state names. Pure, no emulator | N |
| `_abi.py:68`, `:266`, `_host.py:34-56`, `_worker.py` (`_op_start`, ops table :234, batch op) | ABI 11, 6 signatures, events in the batch op, `frame_open` | P |
| `emulator.py` | `camera=`, `nfc=` (:272-340), `set_camera`, `nfc_*` beside `set_mic` (:887), `run(camera=, nfc=)` (:509), `frame_open` replaces the guess for trailing releases | P |
| `__init__.py`, `results.py` | exports, `RunResult.frame_open` | P |
| `_cli.py` `_run_once` :~250, `command_run`, parser :~569; `_live_recipe.py` `_argv`, `_trim`, `_hash_caveat` | the `run` flags, `make-test-tag`, recipe lines -> flags. **`_trim` keeps every `#` line: drop `*-at` lines past the last frame** | Q |
| `_live_proto.py:22`, `live.py` (:222, :300-321, :1066, :1208), `_live_holder.py` (:300-318, :383-416, :650, :1118) | protocol 8, start key, two ops, copies `<session>/camera/<sha12>.png` and `<session>/nfc/<sha12>.bin`, recipe lines, status | LV |

- `make_test_tag(path=None, *, serial=1, name="lazpy", character_id=..., app_id=None, app_data=b"")`. Our own serial number format, signature, salt and
  password zero, owner block zero. The default character number is a made-up test value; the lane must **not** look up real ones to compare.
  Constants and field order: IP-safe format facts in `docs/reviews/p16-nfc-report.md` and AZ `nfc_types.h:293-322`, `amiibo_crypto.cpp:21-70`.
- `.gitignore`: `*.bin`, `*.nfc` (check with `git ls-files` that nothing tracked matches).
- **Docs:** USING new sections 12e "Camera" and 12f "NFC tags" (the IP report's text word for word, plus D1-D3), 2a, 2b, 10, 10a, 19, 20; README legal line from the IP report;
  STATUS.md. No release note yet (that comes with a release). The trademark appears once in USING and once in README, nowhere else. No word on dumping, decrypting or downloading a tag.

### 4.5 Test app: a new `testapp-camnfc/` (lane A)
Not `testapp-probe`: its loop busy-waits 15 ms a frame and its tests pin its timing and ring layout; a blocking camera wait would change both.
- Copy the probe's Makefile (74 lines, new name and title). `sdmc:/camnfc/control.txt` (`key=value`) read once; log `sdmc:/camnfc/log.txt` opened once at start and kept
  open (item 530: a new file may not open after a restore). A global `g_camnfc` (magic, version, init results, counters, last CRC-32, reader state) for
  reads by ELF symbol.
- `mode=camera`: `cam=0|1|2`, `size=ctr|ds|qqvga`, `fmt=rgb565|yuv`, `ctx=a|b`, `flip=default|none`. camInit, CAMU_SetSize, _SetOutputFormat, _SetTrimming(false), _GetMaxBytes,
  _SetTransferBytes, _Activate, _ClearBuffer, _StartCapture, then a loop of _SetReceiving + wait (1 s limit). Per frame: count, bytes, CRC-32, four corner
  pixels. RGB565 is drawn on the top screen. `ctx=b` sets A to another size and calls CAMU_SwitchContext.
- `mode=nfc`: nfcInit(NFC_OpType_NFCTag), nfcStartScanning, then a small state loop: found -> nfcGetTagInfo -> nfcLoadAmiiboData -> settings -> app data. A = open or create the
  app area with **our own test id** and write 0xD8 pattern bytes, then nfcUpdateStoredAmiiboData; B = nfcResetTagScanState and scan again. Every result is logged.
  Never copy the devkitPro example: it carries a commercial game's id.
- Top `Makefile` target `testapp-camnfc` (beside :163) and `.PHONY`; `conftest.py` fixture `camnfc_app` after `probe_app` (:173) and its name in `CORE_FIXTURES`.

## 5. Small follow-ups
| Item | Verdict | What and why |
|---|---|---|
| `RAM_PER_COPY_GB` (1510) | **Build** | 0.6 -> 0.9: free RAM fell about 0.9 GB per session in the measured run. `_live_win.py:21`, docstring :113, USING:944, one test with a faked reading. Four copies then need 5.6 GB; the PC's agreed limit (3 copies with 8 GB free) still fits. |
| Open frame in the ABI (1500) | **Build** | `frame_open` in ABI 11. `_live_holder.py:140 _open_frame` guesses "stopped and 0 frames", which is wrong when a stop comes after whole frames. ABI is bumped anyway. |
| Live CI run red on "NOT A PASS" | **Drop** | The job is `continue-on-error` on purpose (software Vulkan fails known tests), so a red run would come every time and stop meaning anything. The RESULT line stays the thing to read. |

## 6. Test plan
Machine: Mac under the Mac lock, then the PC under the PC lock, for every live row. "Red" = the planted fault that must fail the test. Each plant is made, seen red, removed.

| # | Behaviour | Input | Tool and pass | Red |
|---|---|---|---|---|
| T1 | The picture arrives, exact at 1:1 | app `cam=0 size=ctr fmt=rgb565`; 400x240 PNG with every pixel different, made in the test | live test: guest CRC = CRC of the picture converted by the test's own code | swap R and B in the core |
| T2 | YUV, fitting and cropping | `size=ds fmt=yuv`; 800x200 picture in four flat colours | live: logged corner values = values worked out by hand in the test (+-0) | swap U and V |
| T3 | Each lens its own picture; inner is mirrored by default | three colours + `cam=1 flip=default`, then `flip=none` | live: CRC of the mirrored, then of the plain picture | ignore the camera id |
| T4 | Mid-run change lands on a fixed frame and repeats | `run(300, camera=[(120, B)])`, twice, and once as 119 + `set_camera` + 181 | live: three logs equal; first B frame number equal | `launch::async` back **plus** a 5 ms sleep in the host after the event |
| T5 | State in mid-capture, context B active | T1 picture, `ctx=b`; save at a frame where the app is waiting; load in the same process and by `state=` | live: next 120 frames' log = unbroken run | `contexts[0]` back |
| T6 | Picture reader | PNGs made in the test: each filter, two IDATs, palette, grey; and bad ones: 16-bit, interlaced, cut short, 3000 wide, 1 GB unpack | fast pytest: exact pixels, or the right `ArgumentError` | treat filter 4 as filter 2 |
| T7 | Tag found and read; placed **before** the guest scans, and while it scans | `make_test_tag(serial=7)` by `nfc=` and by `nfc_place` after `nfc_wait_searching` | live: logged serial, name; state `mounted` | place only when searching |
| T8 | Guest writes, script reads back; caller's file untouched | press A in the app | live: `nfc_read()` holds the pattern and write count +1; the file's sha256 is unchanged | Flush returns ok without copying |
| T9 | Two equal runs are equal, dates and filler included | T8 twice | live: tag bytes, log and screens equal | random filler back |
| T10 | Tag through a state, and no timer | save with the tag mounted; new process; run 400 frames with no NFC call, then read | live: still there, same bytes. `reset()`: none on | timer back |
| T11 | Bad tags are refused, by the core too | 539, 541, 572 bytes; a valid tag with one check byte flipped; random 540 bytes | fast: Python refuses; live: the same through `azh_nfc_place` straight (section 2.5 text), reader still empty | restore the keyless branch |
| T12 | Generator | `make_test_tag` | fast: 540 bytes, all check rules of the format, signature, salt and password zero, same input same bytes | wrong check byte |
| T13 | Host calls and event list | C: events out of order, past the batch, bad size, 64 MiB limit; fake core with none, all and 3 of 5 exports | `make test-host`, `make check` | skip the order check |
| T14 | Live session and its recipe | start `--camera A`, do 60, `camera B`, `nfc place`, do 120, `nfc remove --out`, do 30, `recipe`; run the printed command | live: last shot and SD log equal; the same with a load-state in the middle (second segment) | write FRAME one too low |
| T15 | Older holder or core | protocol 7 holder stand-in; lazpy.4 core | fast + live: refusals of 2.5 | drop the `require` |
| T16 | `frame_open` | breakpoint after 3 whole frames, and one in the first frame | live (test app, ELF): 1 and `frames` 3 / 0; the held button lets go once | always 0 |
| T17 | RAM check | faked free 4.6 and 4.8 GB with 2 copies held | fast: refused, allowed | 0.6 back |
| T18 | No key route, no path in a state | the T10 state file; `strings` of the core | the state holds neither the home folder nor the tag's file name; `gate_f2.py --only keyblob,symbols` | store a path |
| T19 | Old states and old results | fixture states of lazpy.3 and .4; golden runs of phases 11-13 | existing gates | - |

New live files: `test_p16_camera_live.py`, `test_p16_nfc_live.py`, `test_p16_live_live.py`. **In the same change:** `camnfc_app` in `LAZ_OPTIONAL_INPUTS` of
`test-windows-live.yml:80` and `macos-live.yml:52`; one line per file in `tests/data/allowed-skips/winlive.txt` (and `fast.txt`, `w7.txt` if the fast tier shows them).
States made by T5 and T10 go into the save-state library with their recipe (name, what they show, app and core they fit).

**Size.** One input per code path: three camera shapes (1:1, fitted + YUV, mirrored) are three branches in the core, and one state row covers both
the event and the context bug. Not tested, on purpose: every size preset (same code, other numbers), both ports at once (stereo capture; one line in
USING says it is untested), trimming (Azahar's code, untouched), effects (none exist). Edge-heavy? Only T6 and T11, both fast tests on input that
comes from outside. Too narrow? Real apps poll in other ways than ours; T7's two orders are the best cheap cover. No pass here says anything about a real console.

## 7. Lanes
All build lanes are Sonnet, own worktree `.claude/worktrees/p16-<lane>`, never `git stash`, never push, under ~100 calls, report to `/tmp/libazahar-py-p16-<lane>-report.md`.
Hours are agent time, taken from like lanes in `docs/hours.tsv` (test app 0.25-0.65, core patch 0.46-1.27, host 0.47-2.52, Python 0.25-0.55, live 0.18-0.22, e2e 0.35-0.42).

| Lane | Job | Wave | Waits for | Emulator | Hours |
|---|---|---|---|---|---|
| A | `testapp-camnfc/`, fixture, Makefile, skip lists, then F1 and F2 on the lazpy.4 core | 1 | - | Mac, short | 0.6 |
| C1 | patch 0021, dev core, T1-T5 by hand with a small ctypes script | 1 | app from A for its live part | Mac | 1.0 + first build |
| N | `nfc.py`, T12, T11's fast half | 1 | - | no | 0.3 |
| G | `_picture_in.py`, T6 | 1 | - | no | 0.3 |
| K | `RAM_PER_COPY_GB`, T17 | 1 | - | no | 0.1 |
| H | host ABI 11, T13, pinned numbers | 1 | signatures of 4.1-4.3 (frozen here) | fake core only | 1.2 |
| C2 | patch 0022, export lists, F5 | 2 | C1 (same dev tree), N | Mac | 1.0 |
| P | `emulator.py`, worker, bindings, `frame_open`; live tests T1-T5, T7-T11, T16 | 3 | H, G, N merged; C2's dev core | Mac | 0.8 |
| Q | CLI, `make-test-tag`, recipe side, USING 2a, 12e, 12f, README lines | 4 | P merged | Mac, short | 0.5 |
| LV | protocol 8, T14, T15, USING 2b | 4 | P merged; Q's flag names (2.3, frozen here) | Mac | 0.5 |
| E | PC run of all live rows, e2e `--phase 16` golden, plants not yet shown red | 5 | step B | PC | 0.6 |
| R | one opus as-built review (part A and B together if they end together) | 6 | E | no | 0.3 |
| F | fixes; opus re-check only after a blocker | 7 | R | both | 0.4 |
| **Sum** | | | | | **7.6** (range 6-11; host and core lanes have run to twice their guess) |

Main loop: merges and wiring ~1.5 h, step B ~1.5 h, records ~0.5 h. At most 6 lanes run at once (wave 1), so part B keeps 6 of the 12 cheap slots.

**Gate per lane.** A: `make testapp-camnfc`, the F1/F2 script, `python3 -I tools/skips_check.py`. C1/C2: patch applies on a clean 0000-0020(0021) tree with fuzz 0, dev
build, live rows, `tests/gate_f2.py --only keyblob,symbols`, a lazpy.4 state loads. H: `make check && make && make test-version && make test-host`, `make win64` if the cross
compiler is there. N, G, K, P, Q, LV: `nice -n 10 python3 -m pytest -q -m "not slow"` on the files they touch, then their live files with
`LAZ_REQUIRE_EMULATOR=1 LAZ_CORE=<dev core>`. All: `python3 -I tools/docs_check.py` when docs changed. Full suite once per wave, by the main loop.

**Dev core.** `runs/p9/devcore-mac` belongs to the wireless spike now. Part A builds its own tree `runs/p16/devcore-a` with the recipe in `docs/map/runners.md`
(`LAZ_CORE_LTO=OFF`, ~27 min once, ~1 GB, then `cmake --build ... --target citra_libretro -j 4`). So both parts' core lanes can run side by side. C1 owns it, then
C2, then it is read-only for P, Q and LV. Row in `docs/storage/in-use.tsv`; deleted through ClearCache after step B.

**Mac lock.** All Mac emulator runs and core builds share `tools/maclock.sh`, also with part B. Take it per run, not per lane. Expect about 1 h of waiting
in waves 1-3 on top of the lane hours [I].

**Shared files and who wires them**
| File | Lanes | Rule |
|---|---|---|
| `emulator.py`, `_worker.py`, `_host.py`, `_abi.py` | P; part B; the SD lane has `emulator.py` open now | SD lane merges first, then P, then part B |
| `azhost.h`, `run.c`, `core.c`, `libazhost.exports`, `Makefile` | H; part B | H first; part B adds to ABI 11 |
| `_live_holder.py` | LV (also swaps `_open_frame` for `frame_open`) | only LV |
| `.gitignore`, `__init__.py`, `conftest.py`, top `Makefile` test-app lines, skip lists, both live workflows | A, N, G, P, part B | lane hands over the lines, the main loop wires them at merge |
| `docs/USING.md` | K (one table cell), Q, LV, SD lane | separate sections; merge in that order |
| Export lists of 4.2 | C2; part B adds its own names | C2 first |

**Merge order:** SD lane -> K, N, G, A -> C1 -> H -> C2 -> P -> Q -> LV -> (part B's core patches) -> step B -> E -> R -> F.
P, Q and LV do not wait for step B: they test on the dev core.

**Step B, the one core rebuild (main loop).** Starts only when 0021, 0022 **and** every part B core patch are merged, and the notice fix (item 1660) is in.
1. Freeze: re-make 0023-0025 on top of 0022; patch 0005 text and `LAZPY_REV=5` in `core/PIN` and `core/PIN-nokeys`; `core/README.md`; NOTICES again with `tools/mknotices.py`.
2. Mac, main tree: `nice -n 10 sh tools/build-core.sh --build` (30-45 min [M phase 13]). PC beside it: `LAZ_VARIANT=r5 sh tools/pc/devcore-win64.sh src|configure|build` in a new folder.
3. Gates on both: `gate_f2`, `gate_c`, fixture states of lazpy.3 and .4 load, golden runs of phases 11-13, then the full suite.
   **A refused old state is a stop for Guy**, not something to work around.
4. `core-win64.yml` needs a push: not in this phase without Guy's word. If part B is late, step B waits; part A stays usable on the dev core.

## 8. Risks
| Risk | Sign | Answer |
|---|---|---|
| Deferred capture runs inside the timing callback and slows a frame | VGA at 30 fps drops the frame rate | convert is a few ms at most [I]; C1 measures it; if over 2 ms, keep the converted picture until picture, size or format changes |
| D1/D2 hide an app bug that only shows with a tag taken away quickly | - | `nfc_remove` at any frame, also in `run(nfc=...)`; USING says how |
| Guest code compares the tag's stored owner data and refuses a zero one | T7 fails on settings | use the core's own default owner block, which the IP report allows |
| Hidden state size change | old states fail in step B | no `serialize` is touched; C1 and C2 each load a lazpy.4 state before they hand back |
| fuzz-0 conflicts between A's and B's patches | step B fails to apply | both keep code in own files; the freeze is one person's job |
| Two parts wait on each other for one rebuild | step B slips | dev cores carry all testing until then |

## 9. Choices made, cheap to flip
D1 place at any time; D2 no timer; D3 the tag lives in the state. Mirrored inner camera as the service does it. Live CI stays green (section 5).
No C-host flags for camera or NFC. No live `nfc wait`. Stereo capture unproven and said so.

## 10. What stays unproven
Emulator only: no real reader, lens or console. No commercial software was or will be tried. Lens effects, exposure, trimming and stereo capture.
CI proof on GitHub (needs a push). Linux (part B).
