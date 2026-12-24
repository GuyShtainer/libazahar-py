# Phase 20 plan: everyday scripting (callbacks, freeze, keys, video, small signals)

| Rev | Date | By | What |
|---|---|---|---|
| 1 | 2026-12-24 | planner (opus) | first plan |
| 2 | 2026-12-24 | planner (opus) | the one revision after `docs/reviews/p20-review.md`: all 28 findings taken, interface final (section 2), tests cut to what each one alone proves (section 5). **Green light** |

Item laz-2000. Source: `docs/plans/roadmap-2.md` (phase 20 entry, sections 2, 3.1, 3.2). **[C]** = checked by reading or measuring, **[I]** = inferred.
**Exit gate:** the section 5 rows pass on the machines they name (Mac, and Windows where the system can change the result), and a run with no callback sends the worker exactly what 1.6.0 sent.
**All of it is Python.** No host C change, no core patch, no ABI bump. CLI and live sessions stay as they are until phase 26. The roadmap has the CLI's `doctor` as the one exception.
`EMU` below is `python/libazahar/emulator.py` (1,308 lines at 18ca47c6). `docs/STATUS.md` and `CHANGELOG` do not exist [C]: the real files are `STATUS.md` and `docs/release-notes/`.

## 1. Public calls
All new arguments default to today's behaviour. All are methods of `Emulator`; a closed emulator raises `HostError` as today.

**Callbacks.** Each returns a `Hook` with `.remove()` (safe to call twice; also a context manager). They run in the caller's thread, between two frames.
- `on_frame(fn, *, every=1)`: `fn(frame_total)` after each frame whose absolute number is a multiple of `every` (1..100000). Not called for a frame left open, or the frame in which the guest exits or crashes.
- `on_stop(fn)`: `fn(result)` once, after a run whose `stopped_by` is not `"frames"`; also just before a `GuestError` that carries a result is raised. Not after `step()`, and not when the run raised without a result.
- `on_log(fn, *, every=30)`: `fn(line)` for each whole new line of `host.log`, checked every `every` frames and at the end of the run. The host's own `batch frames=` and `audio capture to` lines are left out.
  Default log level is `info` (`host/log.c:15`, :50 [C]). The app's own debug prints are debug level [I: absent from logs on disk; row V2 shows it], so they need `LAZ_LOG_LEVEL=debug` set before the boot. USING says so.
- `on_save_written(fn, *, every=30)`: `fn(name)` for each SD file that is new or has another size or time since the last check. `name` is relative with `/`, as `stop_file` is. Deleted files are not reported.
  Changes made between runs (by the script) are not reported: the base list is taken at the start of each run. On Windows the size comes from an open handle, as in `host/match.c:154-163`, because a plain `stat` is stale while the guest holds the file [C].
- `stop_run()`: asks the current run to end at this cut; `stopped_by == "callback"`. Outside a callback, and in `on_stop`: `StateError`.

| Odd case | What happens |
|---|---|
| exception in a callback | it leaves `run()` unchanged. The frames run stay run, the held keys are right, the emulator is usable. That run's `RunResult` is lost |
| `run`, `run_until`, `run_frame`, `step`, `load_state`, `load_raw_state`, `reset`, `nfc_wait_searching`, `record`, `Recording.stop` in a callback | `StateError("... inside a callback: ...")`, nothing runs |
| memory, `press`, `set_input`, `screens`, `shot`, `regs`, breakpoint lists, camera, NFC, `save_state`, `save_raw_state` in a callback | allowed. New held keys count from the next frame; a later `inputs=` item of the run still wins for its part. If a save runs k > 0 frames, frame numbers jump by k (k was 0 in 833 saves, review finding 5) |
| `close()` in a callback | takes effect when the callback returns: `stopped_by == "closed"`, the result is returned, then the emulator closes |
| hook added or removed in a callback | counts from the next cut |
| several hooks at one cut | low `order` first, then the order they were added, over a copy of the list |
| one of them raises | the later `at_cut` calls of that cut are skipped. Every `run_ended` and a wanted `close()` still happen. The first exception is the one raised |
| exception in `on_stop` before a `GuestError` | it is raised instead; the `GuestError` is its `__context__` |
| Ctrl-C while frames run | `KeyboardInterrupt` leaves `run()`. As today, only `close()` is useful after it [I]. The sound of that run is dropped |
| the run stops early | hooks due at the last whole frame are called, then the log and save checks, then `on_stop` |
| a copy in a `Wireless` link | joining with a hook, freeze or recording, or adding one while joined: `StateError` |

**Freeze.** `freeze(target, value, *, size=4)` returns a `Hook`; `unfreeze(target=None)` removes one (`ArgumentError` if there is none) or all. `target`: address, symbol or `NAME+OFFSET`.
`value`: an int that fits `size` (1, 2, 4, 8), or `bytes`. A second freeze of the same address replaces the first. Needs our core.
- Written at the call and again before every frame. It is **per frame, not per instruction**: the app can change the value and read its own change inside a frame. After a run, memory shows what the app wrote last.
- Unmapped address: `GuestMemoryError` at the call. If it is unmapped later (after a `reset`, before the app allocates it), the write is skipped and starts again once it is mapped.
- **Breakpoints:** while a frame is open nothing is written. The call only reads the range (to find a bad address). The next run finishes the open frame alone, then writes. A freeze write does not trip a watchpoint: the hook is in the
  CPU's load and store path only (patch 0020), and our write uses `WriteBlock` (patch 0001) [C text; row V2 shows it]. The app's own store to that address still does.
- A freeze on **code** may have no effect: our write does not clear translated code (`roadmap-2.md:125-126`). Memory the GPU has cached is safe: `WriteBlock` drops the cached copy [C].
- Freezes survive `load_state` and `reset`. A frozen word costs one cut and one write per frame (about 0.114 ms, `docs/research/speed-table-e.md:17` [C], plus the write).

**Keys.** `press(*keys)`, `release(*keys)`, property `keys` (`Buttons`, what is held now). A key is a `Buttons` value or a name: `"A"`, `"A+B"`, any case. `release()` with nothing lets go of all buttons; touch, pads and motion stay.
`press()` with nothing, or an unknown name: `ArgumentError` that lists the names. `HOME` needs `home=True`, as today.

**Recording.** `record(path, *, screens="both", every=1, audio=True, ffmpeg=None, timeout=30.0)` returns a `Recording`: `path`, `audio_path` (or None), `frames`, `stop()` (safe twice), context manager. It starts at the call.
- `screens`: `"both"` (400x480, bottom centred at x=40), `"top"`, `"bottom"`. Left eye only. `every`: absolute multiples. Its default, 1 or 2, comes from phase 19's row M3 (`docs/plans/phase-19.md`, sections 3 and 7).
- `.mp4 .mkv .mov .webm` need the user's ffmpeg: `ffmpeg=`, else `LAZ_FFMPEG`, else `PATH` (our own search, so Windows never takes one from the current folder). None found: `HostError` at the call, before anything starts; the text
  names the `.png` way. `.png` needs nothing: an animated PNG plus `<name>.wav` beside it. Other suffix, bad `every`, missing folder: `ArgumentError`. An existing file is replaced only when the recording finishes.
- **Sound stays in step with the picture.** The core gives no samples while the app's sound is off (`docs/USING.md:741` [C]), so the recorder puts silence there, and also for frames run by `step()`, for a save's extra frames and for a run whose
  sound was lost. A silent app gives a silent WAV and an mp4 with a silent sound stream. Rate: the core's; 32728 Hz if no run told it.
- Every captured frame is kept: if the encoder is slow, the run waits. **Dead ffmpeg:** the next cut raises `HostError` with its exit code and last error lines. **Stuck ffmpeg:** no frame taken for `timeout` seconds → ffmpeg is killed, same error.
  **Finishing** (ffmpeg's last flush, then the pass that joins the sound) has the same limit each, counted from the last growth of the output file.
  In all three the recording ends, the unfinished file is removed, and the emulator goes on working.
- `close()`, a guest exit, a crash or an exception while recording: the file is finished with the frames so far; the worker is always stopped, also when the encoder fails. An error from the block is not hidden by one from `stop()`.
- A second `record()` while one runs: `StateError`. A frame left open is captured when it completes. A killed script can leave the temporary file, the WAV and the stderr file behind.

**Small signals.**
- `Emulator(username=None, birthday=None)`. `username` is the same 0xA0000 field as `keyboard_text` (`_cfg.py`), so both together: `ArgumentError`. `birthday=(month, day)`, a real date (29 February is fine). With `state=`: `ArgumentError`, as for `keyboard_text` (EMU:409).
- `save_state(path, timeout=None, *, thumbnail=False)`: also writes both screens to `<path>.png` (400x480), taken before the save. `SaveInfo.thumbnail` is that path or None. If the picture fails, nothing is saved. A save without a thumbnail leaves an older `.png` alone.
- `doctor` on Windows shows the process id that holds a slot. Any failure still prints `unknown`.

## 2. The batch splitter
**Where:** new `python/libazahar/_split.py`. Today's body of `Emulator.run` (EMU:727-754) moves unchanged into `Emulator._run_plain`. `run` becomes: `_live`, `_refuse_in_group`, `refuse_in_callback`, then `_split.run(...)` if `self._cutters`, else
`_run_plain(...)`. `run_until` and `run_frame` go through `run`.
**Interface, final. S0 builds all of it but `run` and `audio_count` (L1).** Phases 21 and 22 use only this:
```python
NEVER = 1 << 62
class Part(NamedTuple):          # what was really sent, for phase 21's journal
    first: int; frames: int; frame_open: int    # absolute first frame, whole frames run, 1 if one is left open
    held: Held                   # inputs.Held at the part's start, before its records (so a press() made since is in it)
    records: bytes; events: tuple; exact_inputs: bool       # frames in records and events count from the part's start
class Cutter:                    # base class: every method does nothing
    order: int = 50              # low runs first: recorder 10, rewind 20, freeze 30, log 40, saves 50, on_frame 60, GDB 70, on_stop 90
    audio: bool = False          # True: capture the sound of every run and hand it to run_ended
    def next_cut(self, frame: int) -> int: return NEVER          # the next absolute frame > `frame` where at_cut is due
    def run_started(self, first: int, frames: int) -> None: ...      # absolute first frame, frames asked for
    def before_part(self, frame: int, is_open: bool) -> None: ...    # frame_total now; is_open: a frame is open
    def part_done(self, part: Part) -> None: ...                 # not for a part that raised
    def at_cut(self, frame: int, stopped: bool) -> None: ...     # `frame` is the due one and complete; stopped: a debug stop is on
    def changed(self, kind: str, args: tuple) -> None: ...       # after each successful change from outside a part, in order
    def run_ended(self, result: Optional[RunResult], samples: Any, rate: int) -> None: ...
    def emulator_closing(self) -> None: ...                      # once, before the worker is told to close
def attach(emu: "Emulator", cutter: Cutter) -> None      # StateError in a Wireless link; inside a cutter method: from the next cut on
def detach(emu: "Emulator", cutter: Cutter) -> None      # safe twice
def request_stop(emu: "Emulator", reason: str) -> None   # "callback", "closed" or "interrupt": the run ends at this cut with
                                                         # stopped_by == reason; the first reason wins; StateError when no part loop runs
def refuse_in_callback(emu: "Emulator", what: str) -> None      # StateError(f"{what} inside a callback: ...") while a cutter method runs
def changed(emu: "Emulator", kind: str, args: tuple) -> None    # calls every cutter's changed(); returns at once when there is none
def run_quietly(emu: "Emulator", frames: int, **run_args: Any) -> RunResult   # _run_plain: no cutter is called
def audio_count(emu: "Emulator") -> Tuple[int, int]      # (stereo frames, rate) of this run's capture so far; (0, 0) when none is on
def run(emu: "Emulator", frames: int, **run_args: Any) -> RunResult      # the split run; run_args are exactly those of Emulator.run
```
- **`run_ended`:** `result` is the merged result, or `GuestError.result` where that exists; None when the run raised without one, and then `on_stop` is not called. `samples` is None when no sound was captured or it was lost.
- **`run_quietly`** may be called inside a cutter method; it takes no `audio=True`, and it is a `StateError` while a capture is on. Phase 21 goes back with it, so no user hook, log check, recorder or freezer sees a frame twice; it replays freeze writes from its journal.
- **`changed`, the kinds.** Phase 21: the first five are recorded and replayed, the others start a new window (`roadmap-2.md:102-103`). A cutter must not change the guest in it. Freeze writes arrive as `"write"`. A gap in `Part.first` is a save's extra frames.

| Kind | `args` | Call site in EMU, after the request succeeded |
|---|---|---|
| `"write"` | `(addr, data: bytes)` | `_memory_request` (:656), only when `op == "write"` |
| `"input"` | `(held: Held,)` | `set_input` (:952), so `press`, `release`, `set_keys` too |
| `"camera"` | `(cam: int, rgb: bytes or None, w, h)` | `_send_picture` (:1117), once per lens |
| `"nfc_place"`, `"nfc_remove"` | `(tag: bytes,)`, `()` | :1135, :1144 |
| `"mic"`, `"reg"` | `(path or None,)`, `(tid, index, value)` | :1096, :1255 |
| `"load"`, `"raw_load"`, `"reset"`, `"step"` | `()`, `()`, `()`, `(n,)` | :1045, :1067, :1083, :1271 |

- **Phase 21:** a Cutter with `every`; `save_raw_state()` in `at_cut`, **skipped when `stopped`** because a stopped guest refuses a save (`errors.py:230`); the journal in `part_done` and `changed`. **Phase 22:** a Cutter that looks at its socket every few frames and calls `request_stop(emu, "interrupt")`.
- **State on the emulator,** with **class-level defaults** beside EMU:390, because 13 test files build one without `__init__` [C]: `_cutters = ()`, `_in_callback = False`, `_stop_request = None`, `_capture = False`.
- **Worker ops (L1):** `audio_start(path)`; `audio_count()` → `(frames, rate)`, `azh_audio_info`, which works while the capture is on (`host/audio.c:82-104` [C]); `audio_stop()` → `(frames, rate)`, then disarmed in every case; `events_check(events)`.

**One split run, in order:** (1) check everything for the whole run with the code of today (`_build_batch`, `_fill_watch`, `_device_events`, a trial `fold`), so a bad argument fails before a frame runs. With `camera=`/`nfc=`, first send the whole list to the new
worker op `events_check` (`azh_events(list)`, then an empty list): an old core or a list over the limit is refused there (`host/guestdev.c:80-95`, :195-203 [C]). (2) `audio_start` if `audio=True` or any cutter has `audio`. (3) `run_started`.
(4) Loop, for each part:
`before_part`; `_drop_domains()` (EMU:730, else memory reads in a callback use an old map); length = up to the nearest cut; send; merge; the stop-text search; then a used-up `wall_limit` (the host's order, `host/run.c:365-375`); `part_done`; `at_cut` for the due ones; look at `_stop_request`.
`_after_refusal` (EMU:756) wraps only the send, so a callback's own `StateError` does not change the held state. (5) `finally`: `audio_stop`, only if the worker lives **and no request was interrupted**: replies are not matched to requests
(`_client.py:234-286` [C]), so after a Ctrl-C it would get the run's reply. Then nothing is sent and the sound is dropped. (6) Every `run_ended`; then raise, close, or return.

**Cuts:** the smallest `next_cut`, the end of the run, each run-relative multiple of `stop_every` when a stop text is set, and the next multiple of `watch_every` when the part does not start on one. While a frame is open and a freeze exists, the first part is 1 frame.

| Field | Merge rule |
|---|---|
| `frames`, `vblanks`, `wall_s` | added (`wall_s` leaves out the time in callbacks). When the worker died, `vblanks` is the last part's value: it is already the total since boot (`_client.py:332` [C]) |
| `first_frame` | first part |
| `last_frame`, `frame_total`, `stopped_by`, `message`, `fault`, `stop`, `frame_open` | last part; a part that stops early ends the run; `_stop_request` replaces only `"frames"` |
| `inputs` | folded **per part, at its start, from the held state of that moment**. Records carry the whole held state (`inputs.py:203-228`), so folding once at the start would undo a `press()` made in a callback |
| `shots` | the run's own list (limit 64 for the whole run) cut per part; key and `Shot.frame` moved to count from the run's start. File names are absolute already (EMU:890-896) |
| `watch` | rows are absolute already. The host adds a row for a part's last frame (`host/mem.c:326-334`): drop it unless it is a run-relative multiple or the run's last whole frame. A part that starts off a multiple sends `watch_every=100000` and gives only its end row |
| stop text | looked for **in Python**, only at run-relative multiples of `stop_every` and at the run's last requested frame. Never sent to the host: its matcher starts new in each batch and also looks at a batch's last frame (`host/run.c:365`). Rules of `host/match.c:139-182`: `stop_new` starts at the size at run start, a shorter file starts again at 0, keep `len(text)-1` bytes over, no file = no match, size from the open handle. Any other open or stat error, or a path that is not a regular file: `HostError` "cannot read the SD file" (`host/match.c:147-159` [C]). Only when the part ended with `"frames"` or `"wall_limit"` |
| `debug_text` | sent with every part; the core's lines arrive whole (`host/log.c:133`), so nothing is lost at a cut |
| `wall_limit` | each part gets what is left (at least 1 ms). Time in callbacks counts. Used up at a cut: `"wall_limit"` |
| `exact_inputs`, `stop_on_fault` | sent with every part. The latch is taken again at a part's start from the same held state (`host/mem.c:94`, patch 0012), so nothing changes unless a callback changed the keys [I, the equality test covers it] |
| `camera`, `nfc` | cut and moved per part. A refusal `frame N:` is rewritten to the run's frame (`errors.py:242`); `_after_refusal` gets the part's own N |
| `audio`, `audio_rate` | one capture over the whole run, not one per part |

Known differences, documented: if a debug stop falls in the first frame after a cut, the last watch row was read at the cut, not at the stop. A watch list whose rows fit each part but not the whole run (`host/mem.c:252`) is accepted.
Side effect: one `batch frames=` line in `host.log` per part (about 110 bytes), so an hour of guest time with a freeze adds about 24 MB.

## 3. Steps
The planted fault is made in the lane's own worktree, seen red in the named row of section 5, and undone; the lane report quotes both runs. Tests go in `tests/python/`; names ending `_live` need the core.

**S0 (main session, first, on a phase branch `p20`):** `_split.py` as in section 2 (`run` and `audio_count` raise `NotImplementedError`); the class defaults; `_run_plain` and the new `run`; the `changed` calls of the table; the five `refuse_in_callback` lines
(`run`, `step`, `load_state`, `load_raw_state`, `reset`); `Hook` in `_hooks.py`; thin methods in EMU, one line each, that import late: `on_frame`, `on_stop`, `on_log`, `on_save_written`, `stop_run` → `_hooks`; `freeze`, `unfreeze`, `press`, `release`, `keys` → `_freeze`;
`record` → `_record`. It also writes down the request bytes 1.6.0 sends for row U5. With this only L1 and L4 edit EMU later. Test: U5, and the fast suite stays green.

| Step | Lane | Work and anchor | Row | Planted fault |
|---|---|---|---|---|
| 1.1 | L1 | The four worker ops in `_worker.py` beside `_op_run` (:104-125) and in `_OPS`; `_split.audio_count`; the fake worker learns them | U3 | `audio_stop` without the disarm |
| 1.2 | L1 | Cut EMU:765-789 (`_run_reply`) in two: send and build the result; then the ending (raise, close). The old path calls both in a row. Needed because `audio_stop` must come before the close at EMU:788 | U4g | close before the samples are taken |
| 1.3 | L1 | Pure functions in `_split.py`: `next_length`, slices of shots, inputs and events, `merge` | U1 | `first_frame` from the last part |
| 1.4 | L1 | The Python stop-text search | U2 | no bytes kept over |
| 1.5 | L1 | `_split.run`; `close` (EMU:1295) deferred inside a callback; `emulator_closing` from `_close` (:1299) | U4 | a raising hook skips the later `run_ended` calls |
| 1.6 | L1 | `wireless.py`: refuse in `_join` (:291) | U4i | drop the check |
| 1.7 | L1 | The equality test, `test_p20_split_live.py` | V1 | one at a time: keep the extra watch row; count `stop_every` in absolute frames; fold the inputs once for the whole run |
| 2.1 | L2 | `_apng.py`: writer from RGBA bytes, stdlib only: `acTL` (count written at the end), `fcTL`, `IDAT`/`fdAT`, zlib level 1. An unchanged frame lengthens the last delay (n·100/5983 s); **a new PNG frame at 655 equal ones**, because the delay has 16 bits | U6 | sequence number off by one |
| 2.2 | L2 | `_record.py`: find ffmpeg; the encoder: child process, writer thread, queue of 32 frames (24 MB), stderr to a file in the workdir, own session (POSIX) or no window + `_job.assign` (Windows); `timeout`, also for the flush and the join pass | U7 | no liveness check while the queue is full |
| 2.3 | L2 | `Recorder(Cutter)`: `order` 10, raw picture through the map as `screens()` does (EMU:973-991) but bytes in and out; WAV with stdlib `wave`. **Gaps:** at each captured frame, at `run_started` and at `run_ended`, if no sample came since the last look, note (sample position, frames since then); the WAV gets silence there. The second ffmpeg pass joins picture and sound; finish into a temporary name, then `os.replace` | U8, U9 | replace the target before the join is checked; then, for U9, write no silence |
| 3.1 | L3 | `_freeze.py`: key names (the rule of `_live_steps.py:95`, its `KEY_NAMES` imported; `HOME` added when `home=True`), `press`, `release`, `keys` over `set_input` | U10 | `release("A")` clears the whole mask |
| 3.2 | L3 | `Freezer(Cutter)`: one per emulator, holds all frozen words; `next_cut = frame + 1`; writes in `before_part` unless `is_open`; a `GuestMemoryError` there means "not mapped now": try again before the next frame | U10 | write also when a frame is open |
| 4.1 | L4 | `_cfg.py`: `patch_birthday`, `restore_birthday`: block 0xA0001, 2 bytes in the row (`row + 4`), own saved copy `config.lazpy-birthday` | U11 | write at the row's offset value |
| 4.2 | L4 | `username`, `birthday` in EMU `__init__` (:391-466), `_prepare_files` (:486) and `_second_boot` (:500); a fresh workdir needs the second boot for either | U11, V2 | leave `birthday` out of the second-boot condition (:463) |
| 4.3 | L4 | `thumbnail`: EMU:1034-1043, `SaveInfo` (`results.py:126`) gets a last field with a default; the PNG comes from a small stdlib writer from bytes in `images.py` (the old one needs an array) | U11 | take the picture after the save |
| 5.1 | L5 | `_win_locks.py`: who holds a file, by the Restart Manager (`rstrtmgr.dll`: start session, register file, get list, end) with ctypes; `_cli.py:566` `_holder_pid` uses it on win32. The lock file cannot be read: it is opened with share mode 0 (`_slots.py` `_win_try`) [C] | U12 | return our own pid |
| 6.1 | L6 | `_hooks.py`: `FrameHook`, `StopHook`, `LogHook` (offset at registration, whole lines, bytes decoded with `replace`), `SaveHook` (`os.stat` per file, on Windows `os.open` + `os.fstat`; links not followed; base list at `run_started`) | U13 | hand out half a line; then, base list not taken again at run start |
| 7.1 | LV | `test_p20_live.py`: rows V2 and V3; V4's script in `runs/p20/` | V2, V3 | V2: write a frozen word only at the call; take the picture one frame late; look for saves in the workdir, not the SD. V3: one capture per part, only the last kept; no silence |

## 4. Lanes
S0, then **six at once** (L1 to L6), each in its own worktree from `p20`, written against section 2. S0's real `attach`, `detach` and `changed` work without L1; L2, L3 and L6 call the Cutter methods from a fake emulator. Then **LV**, one agent, once L1, L2, L3, L4 and L6 are merged.
One agent writes all shared live rows, because they share one boot.

| Lane | May touch (nothing else) | Waits for |
|---|---|---|
| L1 splitter | `_split.py`, `emulator.py` (`_run_plain`, `_run_reply`, `close`, `_close`), `_worker.py`, `wireless.py`, `tests/python/fakeworker.py`, `test_p20_split*.py` | S0 |
| L2 recording | `_record.py`, `_apng.py`, `test_p20_apng.py`, `test_p20_record.py` | S0 |
| L3 freeze, keys | `_freeze.py`, `test_p20_freeze.py` | S0 |
| L4 profile, thumbnail | `_cfg.py`, `images.py`, `results.py` (`SaveInfo`), `emulator.py` (`__init__` to `_second_boot`, `save_state`), `test_p20_profile.py` | S0 |
| L5 doctor | `_win_locks.py`, `_cli.py` (`_holder_pid`, `slot_report` text), `test_p20_doctor.py`; proof on the PC | S0, **phase 19's lane D** |
| L6 callbacks | `_hooks.py`, `test_p20_hooks.py` | S0 |
| LV live rows | `test_p20_live.py`, `runs/p20/`; `_record.py`, `_freeze.py`, `_hooks.py` only for a bug its rows show | L1, L2, L3, L4, L6 |

- **Main session at the merge:** `__init__.py` (`Hook`, `Recording` in `__all__`), the `RunResult` text (`results.py:97-106`: `"callback"`, `"closed"`, `"interrupt"`), `pyproject.toml` if needed, `USING.md`, `STATUS.md`, the skip list, `docs/storage/in-use.tsv`, `mkmap`, status files.
- **Phase 22's disassembly and call stack** are new modules with their own tests. They must leave alone: `emulator.py`, `_split.py`, `_worker.py`, `_client.py`, `wireless.py`, `results.py`, `_cli.py`, `images.py`, `_cfg.py`, `__init__.py`, `fakeworker.py`, `conftest.py`.
- **Phase 19:** only L5 and the docs step wait for its lane D. No lane here builds or boots an emulator on the Mac during its timing window (`docs/plans/phase-19.md`, section 4).

## 5. Test plan
Rule: a row stays only for what no other row proves; one input per code path; no boot where a fake shows the same. App = `build/testapp.3dsx` with its control file (`seed(...)` in `conftest.py`), symbols from `build/testapp.elf`.

**Without a boot.** They run in the fast suite, on both machines anyway; a lane runs its own on the Mac only, but U7 and U12 also on the PC (child processes and file locks differ there).

| # | Only this row proves | Input | Pass |
|---|---|---|---|
| U1 | the arithmetic of section 2's table, also for ends that the live row does not reach (debug stop, fault, worker died) | one table of parts, a line per rule | the merged fields |
| U2 | the stop-text rules | text cut over two checks; file gets shorter; no file; a folder at that path | hit, hit, no hit, `HostError` |
| U3 | the ops make the right host calls | fake library, as in `test_audio.py:106-127` | call order; disarmed also after a failure |
| U4 | the loop's odd cases: nine short scripts on the fake worker | a. two cutters, the first raises, then a normal run. b. nested `run`, `request_stop`, `close` in `at_cut`. c. a debug stop with a whole frame; then a `GuestError` whose `run_ended` raises. d. `KeyboardInterrupt` in `_wait`. e. a camera event on each side of a cut, the second refused. f. `wall_limit` used up at a cut. g. `audio=True` and a guest exit. h. a write, `set_input`, a write from `before_part` (what a freeze does) and a `load_state` after the run, then `run_quietly`. i. joining a link with a cutter | a, b: section 1's table. c: `at_cut(frame, True)`, then `run_ended` with the result; the second error, with the `GuestError` as `__context__`. d: it leaves `run()`, no `audio_stop` is sent. e: `frame N:` is the run's frame. f: `"wall_limit"`. g: the samples are there. h: `changed` in order, the key in `Part.held`, nothing from the quiet run. i: `StateError` |
| U5 | **no callback, no cost (the gate)** | one `run` with every argument set, no hook, the fake client of `test_audio.py:128-160` | one request, byte for byte the one 1.6.0 sends |
| U6 | the PNG file is right | 3 different frames, then 700 equal ones, read back by a small parser in the test | pixels, CRCs, order; delays add up to 703 frames; no delay over 65535 |
| U7 | a bad encoder never hangs or loses frames | fake ffmpeg (`[sys.executable, script]`, a private argument): slow, dies, stuck, never exits | slow: no frame lost. Others: `HostError` within the limit, no child left, no unfinished file, the next run works |
| U8 | silence goes to the right place | fake emulator: no samples, samples, a `step` gap, samples | the WAV's silent stretches, to the sample |
| U9 | our arguments suit a real ffmpeg | **no emulator**: 30 made-up moving pictures and no samples into `clip.mp4`; Mac, and the PC if it has ffmpeg (else a skip with a named reason) | `ffprobe`: 30 frames, 0.5 s ± 0.05, one sound stream; picture 15 is nearer to input 15 than to 14 or 16 |
| U10 | key names; when a frozen word is written | names good and bad; fake emulator: closed frame, open frame, unmapped then mapped, replaced, `unfreeze` | the mask; the list of writes |
| U11 | config bytes; the order of thumbnail and save | made config file; fake client | `02 1D` in, `0B 07` back; `username` patches the same field as `keyboard_text`, both together refused; `shot` is asked before `save_state`, the PNG equals its bytes |
| U12 | `doctor` names the holder | PC: a child holds slot 0. Mac: a fake DLL that fails | the child's pid; `unknown` |
| U13 | whole lines only; what the script wrote is not reported | real files, fake emulator: half a line then its rest; a file written between two runs; nothing changes | one line; no call; no call |

**With a boot.** A boot takes a second or two and a frame about 1 ms (`docs/research/speed-table-e.md:17`), so boots are what counts, and walking 60 frames is cheaper than loading a state.

| # | Only this row proves | Start and steps | Cost | Machines | Pass |
|---|---|---|---|---|---|
| V1 | on the real core a split run equals an unsplit one, and a key pressed in a callback counts from the next frame | two **fresh** boots: from one boot and a state, a red row could not tell the split from the load, and it would save about a second. Each: `run(13)`, then `run(120)` with shots at 7, 60, 61, a watch every 7, `exact_inputs`, `stop_every=30` and a text the app logs near its frame 80. A: `inputs` with A at 32 and a touch at 50. B: no A in `inputs`, but a Cutter of the test, due every 11 frames, that notes its frame and calls `set_input(Buttons.A)` at absolute frame 44 (L1 has no `on_frame` yet) | 2 boots, 206 frames | both: on Windows the text's file size comes from an open handle | both stop after 90 frames; every `RunResult` field but `wall_s` is equal (shots by file bytes); the app's log, which has the keys of each frame, is equal; the noted frames are 22, 33, … 99; B has more than one `batch frames=` line |
| V2 | the everyday calls work on the real core. One module fixture, four tests that do not disturb each other | fresh boot with `draw=3d`, `cheatword=1`, `LAZ_LOG_LEVEL=debug`, `birthday=(2, 29)`. **Signals:** `on_log` and `on_save_written(every=10)`, 20 frames. **Freeze:** `g_cheat_word` at 100, a write watchpoint on it, a callback that writes 7 each frame, 31 frames (the app logs the word every 30). **Picture:** `clip.png`, `run(8, shots=[4])`. **Birthday:** close, read the config file | 2 boots (a fresh birthday needs the second), 59 frames | both: Windows has the open-handle rule for the save signal | a line with the app's text; `testapp/log.txt` at each check. The app logs 100 and the run ends with `"frames"`. PNG frame 4 equals the host's own shot of 4 and differs from 3 and 5. The core kept `02 1D` |
| V3 | sound and picture start together, and one capture goes on over many parts without a break | tone app with `write_component(seed)`; from boot, `run(75, audio=True)` while recording `clip.png`; the tone starts at frame 60 | 1 boot, 75 frames | Mac: the same C and Python code, no file shared with the guest | in the WAV the first sound lies at frame 60 ± 3, its length is 75 frames ± 3, and from there on it is one 440 Hz wave with no jump at a cut |
| V4 | the measured cost, for the record (U5 is the gate) | tag v1.6.0 and `p20`, one boot each, 60 frames to settle, then 5 rounds of `run(1)` x 200 in turns | 2 boots, 2,120 frames | Mac, load under 10, outside phase 19's window | medians differ by less than 3 % or by less than the spread of 1.6.0's own five rounds; the numbers go in the report |

**Size.** Rev 1 had 12 rows, 9 of them live: 24 boots and about 16,800 frames on the Mac, 13 boots and 1,650 frames on the PC (with ffmpeg). Now 4 live rows: **7 boots and 2,460 frames on the Mac, 4 boots and 265 frames on the PC.** The unit tests, which rev 1 kept in the step table, are now
the 13 rows above. Cut: the live callback pair (now in V1), the tone pair (V3; split sound is also in `test_audio_live.py:100`), the live thumbnail (U11), the live name (`test_p11_bootx.py` proves the same field), the mp4 boot (U9), 8 of 10 timing boots. Too narrow? V1 has no camera or
NFC event, `debug_text`, `wall_limit` or refusal: U1 and U4 have them, and `debug_text` is only passed on. Overkill? Only mp4 is made for real: the other containers differ in the suffix. Too edge-heavy? The odd cases need no boot; the boots go to common use.

## 6. Docs, gates, hours, risks, choices
**Docs:** `docs/USING.md`: new sections 12h callbacks, 12i freeze and keys, 12j recording (12g is taken); additions to 10 (thumbnail), 14a (name, birthday), 15 (`LAZ_FFMPEG`), 15a (`doctor`), 20 (every new name). `STATUS.md`: "What works" and "Known limits". The next file in `docs/release-notes/`.
Say plainly: freeze is per frame, and on code it may do nothing; callbacks never run inside a frame; ffmpeg is the user's own; a long animated PNG is big; a killed script can leave a recording's temporary files;
a recording and `thumbnail=True` take new raw pictures, so arrays still held from `screens()` change (EMU:976-978).

**Gates** (commands and locks: `docs/map/runners.md`). Each lane runs its own rows and the old **fast** tests of the files it touched, no more. The full old suite runs **once**, on merged `p20`:
- Mac: `make && make build/mic-gate`; then under `sh tools/maclock.sh wait p20`: `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python` (it holds the fast tests and V1 to V3), then V4.
- Windows PC, under the shared lock, one emulator at a time: `-m "not slow"`, then `test_p20_split_live.py`, `test_p20_live.py` without V3, and `test_audio_live.py` (the run code that moved). No host or core file changes, so the other old live tests are not run there again.
  `tools/skips_check.py` on the junit files; the new allowed skips (U9 without ffmpeg, U12 by system) go in `tests/data/allowed-skips/`.
- Docs and records: `python3 -I tools/docs_check.py`; `python3 -I tools/mkmap.py && python3 -I tools/mkprogress.py && python3 -I tools/status_check.py --strict-handoff && python3 -I tools/map_check.py`.

**Hours:** 13 to 17 (roadmap: 11 to 15; phase 10 took 11.14 and phase 11 took 15.08 in `docs/hours.tsv`): S0 1, L1 4.5, L2 3, L3 1, L4 1, L5 1, L6 1, LV 1.5, gates, docs and as-built review 2. The review added about 2 (journal calls, silence, time limits); sharing boots
took about 1 off. The split per lane is a guess [I].

**Risks**
1. The equality test finds a core effect of short batches. The tone app's sound over split batches is already shown equal (`test_audio_live.py:100`). If another field differs, stop and report; do not loosen the test.
2. Encoder speed. Measured on this Mac, 400x480, 120 noisy frames, nice 15, default codecs [C]: mp4 4 ms a frame, mkv 3, mov 6, **webm 42** (24 frames a second). USING says webm is slow. zlib level 1 on noise: 13 ms and 768 KB a frame, the worst case for `.png`.
3. The PC may have no ffmpeg: U9 then skips there, and U7 and V2's picture are the Windows proof. Nothing is downloaded.
4. Restart Manager may not name the holder of a file opened with share mode 0 [I]. Then L5 has the holder write `slot-N.pid` beside the lock and says so; the slot rules stay as they are.
5. `mp4` from an ffmpeg built without a default h264 encoder: its own error text is shown.

**Choices Guy may flip** (the first is what gets built)
1. `stop_run()` is public. Or keep it private for phases 21 and 22.
2. A slow encoder makes the run wait. Or drop frames.
3. `username` is a second name for `keyboard_text`. Or only `birthday` is new.
4. A frame that did not change makes the animated PNG's last frame longer, not a new one. Or one picture per frame.
5. The thumbnail is a file beside the state. Or inside the `.meta` file (needs host C).
6. A frozen word that is not mapped is skipped until it is. Or the run raises.
7. The full old live suite runs on the Mac only; the PC runs the new rows and the old sound test. Or all of it on both.
