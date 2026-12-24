# Phase 20 plan: everyday scripting (callbacks, freeze, keys, video, small signals)

| Rev | Date | By | What |
|---|---|---|---|
| 1 | 2026-12-24 | planner (opus) | first plan; waits for one fresh review |

Item laz-2000. Source: `docs/plans/roadmap-2.md` (phase 20 entry, sections 2, 3.1, 3.2). **[C]** = checked by reading or measuring, **[I]** = inferred.
**Exit gate:** the section 5 tests pass on the Mac and on Windows, and a run with no callback costs the same as in 1.6.0.
**All of it is Python.** No host C change, no core patch, no ABI bump. CLI and live sessions stay as they are until phase 26. The roadmap has the CLI's `doctor` as the one exception.
`EMU` below is `python/libazahar/emulator.py` (1,308 lines at 18ca47c6). `docs/STATUS.md` and `CHANGELOG` do not exist [C]: the real files are `STATUS.md` and `docs/release-notes/`.

## 1. Public calls
All new arguments default to today's behaviour. All are methods of `Emulator`; a closed emulator raises `HostError` as today.

**Callbacks.** Each returns a `Hook` with `.remove()` (safe to call twice; also a context manager). They run in the caller's thread, between two frames.
- `on_frame(fn, *, every=1)`: `fn(frame_total)` after each frame whose absolute number is a multiple of `every` (1..100000). Not called for a frame left open, or the frame in which the guest exits or crashes.
- `on_stop(fn)`: `fn(result)` once, after a run whose `stopped_by` is not `"frames"`; also just before a `GuestError` is raised. Not after `step()`.
- `on_log(fn, *, every=30)`: `fn(line)` for each whole new line of `host.log`, checked every `every` frames and at the end of the run. The host's own `batch frames=` and `audio capture to` lines are left out.
  Default log level is `info` (`host/log.c:15`, :50 [C]). The app's own debug prints are debug level [I: absent from logs on disk], so they need `LAZ_LOG_LEVEL=debug` set before the boot. USING says so.
- `on_save_written(fn, *, every=30)`: `fn(name)` for each SD file that is new or has another size or time since the last check. `name` is relative with `/`, as `stop_file` is. Deleted files are not reported.
  Changes made between runs (by the script) are not reported: the base list is taken at the start of each run. On Windows the size comes from an open handle, as in `host/match.c:154-163`, because a plain `stat` is stale while the guest holds the file [C].
- `stop_run()`: asks the current run to end at this cut; `stopped_by == "callback"`. Outside a callback: `StateError`.

| Odd case | What happens |
|---|---|
| exception in a callback | it leaves `run()` unchanged. The frames run stay run, the held keys are right, the emulator is usable. That run's `RunResult` is lost |
| `run`, `run_until`, `run_frame`, `step`, `load_state`, `load_raw_state`, `reset`, `nfc_wait_searching`, `record`, `Recording.stop` in a callback | `StateError("... inside a callback: ...")`, nothing runs |
| memory, `press`, `set_input`, `screens`, `shot`, `regs`, breakpoint lists, camera, NFC, `save_state`, `save_raw_state` in a callback | allowed. New held keys count from the next frame; a later `inputs=` item of the run still wins for its part. If a save runs k > 0 frames, frame numbers jump by k (k was 0 in 833 saves, review finding 5) |
| `close()` in a callback | takes effect when the callback returns: `stopped_by == "closed"`, the result is returned, then the emulator closes |
| hook added or removed in a callback | counts from the next cut |
| the run stops early | hooks due at the last whole frame are called, then the log and save checks, then `on_stop` |
| a copy in a `Wireless` link | joining with a hook, freeze or recording, or adding one while joined: `StateError` |

**Freeze.** `freeze(target, value, *, size=4)` returns a `Hook`; `unfreeze(target=None)` removes one (`ArgumentError` if there is none) or all. `target`: address, symbol or `NAME+OFFSET`.
`value`: an int that fits `size` (1, 2, 4, 8), or `bytes`. A second freeze of the same address replaces the first. Needs our core.
- Written at the call and again before every frame. It is **per frame, not per instruction**: the app can change the value and read its own change inside a frame. After a run, memory shows what the app wrote last.
- Unmapped address: `GuestMemoryError` at the call. If it becomes unmapped later, the next `run()` raises it.
- **Breakpoints:** while a frame is open nothing is written. The call only reads the range (to find a bad address). The next run finishes the open frame alone, then writes. A freeze write does not trip a watchpoint: the hook is in the
  CPU's load and store path only (patch 0020), and our write uses `WriteBlock` (patch 0001) [C text, I behaviour]. The app's own store to that address still does.
- Freezes survive `load_state` and `reset`. A frozen word costs one cut and one write per frame (about 0.114 ms, `docs/research/speed-table-e.md:17` [C], plus the write).

**Keys.** `press(*keys)`, `release(*keys)`, property `keys` (`Buttons`, what is held now). A key is a `Buttons` value or a name: `"A"`, `"A+B"`, any case. `release()` with nothing lets go of all buttons; touch, pads and motion stay.
`press()` with nothing, or an unknown name: `ArgumentError` that lists the names. `HOME` needs `home=True`, as today.

**Recording.** `record(path, *, screens="both", every=1, audio=True, ffmpeg=None, timeout=30.0)` returns a `Recording`: `path`, `audio_path` (or None), `frames`, `stop()` (safe twice), context manager. It starts at the call.
- `screens`: `"both"` (400x480, bottom centred at x=40), `"top"`, `"bottom"`. Left eye only. `every`: absolute multiples. Phase 19 row M3: the test scene above 60 frames a second with a picture per frame → default 1, else default 2.
- `.mp4 .mkv .mov .webm` need the user's ffmpeg: `ffmpeg=`, else `LAZ_FFMPEG`, else `PATH` (our own search, so Windows never takes one from the current folder). None found: `HostError` at the call, before anything starts; the text
  names the `.png` way. `.png` needs nothing: an animated PNG plus `<name>.wav` beside it. Other suffix, bad `every`, missing folder: `ArgumentError`. An existing file is replaced only when the recording finishes.
- Every captured frame is kept: if the encoder is slow, the run waits. **Dead ffmpeg:** the next cut raises `HostError` with its exit code and last error lines. **Stuck ffmpeg:** no frame taken for `timeout` seconds → ffmpeg is killed, same error.
  In both the recording ends, the unfinished file is removed, and the emulator goes on working.
- `close()`, a guest exit, a crash or an exception while recording: the file is finished with the frames so far; the worker is always stopped, also when the encoder fails. An error from the block is not hidden by one from `stop()`.
- A second `record()` while one runs: `StateError`. Sound of `step()` is missing. A frame left open is captured when it completes. The sound of a run whose worker died is lost; the picture stays.

**Small signals.**
- `Emulator(username=None, birthday=None)`. `username` is the same 0xA0000 field as `keyboard_text` (`_cfg.py`), so both together: `ArgumentError`. `birthday=(month, day)`, a real date (29 February is fine). With `state=`: `ArgumentError`, as for `keyboard_text` (EMU:409).
- `save_state(path, timeout=None, *, thumbnail=False)`: also writes both screens to `<path>.png` (400x480), taken before the save. `SaveInfo.thumbnail` is that path or None. If the picture fails, nothing is saved. A save without a thumbnail leaves an older `.png` alone.
- `doctor` on Windows shows the process id that holds a slot. Any failure still prints `unknown`.

## 2. The batch splitter
**Where:** new `python/libazahar/_split.py`. `Emulator.run` (EMU:681) keeps its first two checks (EMU:727-728), then: `if self._cutters: return _split.run(...)`, else today's body, not touched. `run_until` and `run_frame` go through `run`.
**Interface, frozen in step S0** (phases 21 and 22 use only this):
```python
NEVER = 1 << 62
class Part(NamedTuple):          # what was really sent, for phase 21's journal
    first: int; frames: int; frame_open: int    # absolute first frame, whole frames run, 1 if one is open
    records: bytes; events: tuple; exact_inputs: bool       # frames in records and events count from the part's start
class Cutter:                    # base class: every method does nothing
    order = 50                   # low runs first: recorder 10, rewind 20, freeze 30, log 40, saves 50, on_frame 60, GDB 70, on_stop 90
    audio = False                # True: capture the sound of every run and hand it to run_ended
    def next_cut(self, frame: int) -> int: return NEVER          # the next absolute frame > `frame` where at_cut is due
    def run_started(self, first: int, frames: int) -> None: ...
    def before_part(self, frame: int, is_open: bool) -> None: ...    # frame_total now; is_open: a frame is open
    def part_done(self, part: Part) -> None: ...
    def at_cut(self, frame: int) -> None: ...                    # only when `frame` is the due one and it is complete
    def run_ended(self, result: Optional[RunResult], samples: Any, rate: int) -> None: ...   # None: the run raised
    def emulator_closing(self) -> None: ...
def attach(emu, cutter) -> None         # StateError in a Wireless link; from the next cut on when called inside one
def detach(emu, cutter) -> None         # safe twice
def request_stop(emu, reason: str) -> None      # ends the run at this cut with stopped_by == reason ("callback", "interrupt")
def refuse_in_callback(emu, what: str) -> None  # StateError while a cutter method runs
```
Phase 21: a Cutter with `every`, `save_raw_state()` in `at_cut`, the journal in `part_done`. Phase 22: a Cutter that looks at its socket every few frames and calls `request_stop(emu, "interrupt")`.
State on the emulator, with **class-level defaults** beside EMU:390, because 13 test files build one without `__init__` [C]: `_cutters = ()`, `_in_callback = False`, `_stop_request = None`.

**One split run, in order:** (1) check everything for the whole run with the code of today (`_build_batch`, `_fill_watch`, `_device_events`, a trial `fold`), so a bad argument fails before a frame runs. With `camera=`/`nfc=`, first send the whole list to the new
worker op `events_check` (`azh_events(list)`, then an empty list): an old core or a list over the limit is refused there (`host/guestdev.c:80-95`, :195-203 [C]). (2) `audio_start` if `audio=True` or any cutter has `audio`. (3) `run_started`.
(4) Loop: `before_part`; length = up to the nearest cut; send; merge; `part_done`; `at_cut` for the due ones; look at `_stop_request`. (5) `finally`: `audio_stop` if the worker lives. (6) `run_ended`, then raise `GuestError`, close, or return.

**Cuts:** the smallest `next_cut`, the end of the run, each run-relative multiple of `stop_every` when a stop text is set, and the next multiple of `watch_every` when the part does not start on one. While a frame is open and a freeze exists, the first part is 1 frame.

| Field | Merge rule |
|---|---|
| `frames`, `vblanks`, `wall_s` | added (`wall_s` leaves out the time in callbacks) |
| `first_frame` | first part |
| `last_frame`, `frame_total`, `stopped_by`, `message`, `fault`, `stop`, `frame_open` | last part; a part that stops early ends the run; `_stop_request` replaces only `"frames"` |
| `inputs` | folded **per part, at its start, from the held state of that moment**. Records carry the whole held state (`inputs.py:203-228`), so folding once at the start would undo a `press()` made in a callback |
| `shots` | the run's own list (limit 64 for the whole run) cut per part; key and `Shot.frame` moved to count from the run's start. File names are absolute already (EMU:890-896) |
| `watch` | rows are absolute already. The host adds a row for a part's last frame (`host/mem.c:326-334`): drop it unless it is a run-relative multiple or the run's last whole frame. A part that starts off a multiple sends `watch_every=100000` and gives only its end row |
| stop text | looked for **in Python**, only at run-relative multiples of `stop_every` and at the last frame. Never sent to the host: its matcher starts new in each batch and also looks at a batch's last frame (`host/run.c:374`). Rules of `host/match.c:139-182`: `stop_new` starts at the size at run start, a shorter file starts again at 0, keep `len(text)-1` bytes over, no file = no match, size from the open handle. Only when the part ended with `"frames"` or `"wall_limit"` |
| `debug_text` | sent with every part; the core's lines arrive whole (`host/log.c:133`), so nothing is lost at a cut |
| `wall_limit` | each part gets what is left (at least 1 ms). Time in callbacks counts. Used up at a cut: `"wall_limit"` |
| `exact_inputs`, `stop_on_fault` | sent with every part. The latch is taken again at a part's start from the same held state (`host/mem.c:94`, patch 0012), so nothing changes unless a callback changed the keys [I, the equality test covers it] |
| `camera`, `nfc` | cut and moved per part. A refusal `frame N:` is rewritten to the run's frame (`errors.py:242`); `_after_refusal` gets the part's own N |
| audio | one capture over the whole run, not one per part |

Known difference, documented: if a debug stop falls in the first frame after a cut, the last watch row was read at the cut, not at the stop.
Side effect: one `batch frames=` line in `host.log` per part (about 110 bytes), so an hour of guest time with a freeze adds about 24 MB.

## 3. Steps
The planted fault is made in the lane's own worktree, seen red, and undone; the lane report quotes both runs. Tests go in `tests/python/`; names ending `_live` need the core.

**S0 (main session, first, on a phase branch `p20`):** the interface above as `_split.py` with `run` left as `NotImplementedError`; the class defaults; the `if self._cutters` line; `Hook` in `_hooks.py`; and the thin methods in EMU, one line each, that
import late: `on_frame`, `on_stop`, `on_log`, `on_save_written`, `stop_run` → `_hooks`; `freeze`, `unfreeze`, `press`, `release`, `keys` → `_freeze`; `record` → `_record`. With this no later lane but L1 and L4 edits EMU. Test: the fast suite stays green.

| Step | Lane | Work and anchor | Test | Planted fault |
|---|---|---|---|---|
| 1.1 | L1 | Worker ops `audio_start(path)`, `audio_stop()` → (frames, rate), `events_check(events)` in `_worker.py` beside `_op_run` (:104-125) and in `_OPS`; the fake worker learns them | `test_p20_split.py::test_worker_ops` | `audio_stop` without the disarm |
| 1.2 | L1 | Cut EMU:765-789 (`_run_reply`) in two: send and build the result; then the ending (raise, close). The old path calls both in a row. Needed because `audio_stop` must come before the close at EMU:788 | existing `test_audio.py`, `test_errors.py` | close before the samples are taken |
| 1.3 | L1 | Pure functions in `_split.py`: `next_length`, slices of shots, inputs and events, `merge` | table tests, no worker | `first_frame` from the last part |
| 1.4 | L1 | The Python stop-text search | file written in pieces, text over two checks, shorter file, no file | no bytes kept over |
| 1.5 | L1 | `run`: the loop; `refuse_in_callback` at the top of `run`, `step` (EMU:1271), `load_state` (:1045), `load_raw_state` (:1067), `reset` (:1083); `close` (:1295) deferred inside a callback; `emulator_closing` from `_close` (:1299) | fake-worker tests: exception, nested run, close, early stop, stop request | fold once for the whole run (the `press` test goes red) |
| 1.6 | L1 | `wireless.py`: refuse in `_join` (~:297) and in `attach` when `_in_group` | `test_p20_split.py::test_link_refuses` | drop the check |
| 1.7 | L1 | **The equality test** (section 5, row 1) | `test_p20_split_live.py` | keep the extra watch row; then, separately, one audio capture per part that keeps only the last |
| 2.1 | L2 | `_apng.py`: writer from RGBA bytes, stdlib only: `acTL` (count written at the end), `fcTL`, `IDAT`/`fdAT`, zlib level 1. An unchanged frame lengthens the last delay (n·100/5983 s) | `test_p20_apng.py`: read back by a small parser in the test: frame count, delays, CRCs, pixels | sequence number off by one |
| 2.2 | L2 | `_record.py`: find ffmpeg; the encoder: child process, writer thread, queue of 32 frames (24 MB), stderr to a file in the workdir, own session (POSIX) or no window + `_job.assign` (Windows); `timeout` | `test_p20_record.py` with a fake ffmpeg (`[sys.executable, script]`, a private argument) in modes ok, dies, stuck, slow | no liveness check while the queue is full (the stuck test hits its own 20 s limit) |
| 2.3 | L2 | `Recorder(Cutter)`: `order` 10, raw picture through the map as `screens()` does (EMU:973-991) but bytes in and out; WAV with stdlib `wave`, one part per run; the second ffmpeg pass joins picture and sound; finish into a temporary name, then `os.replace` | fake emulator | replace the target before the join is checked |
| 2.4 | L2b | after L1 is merged: live tests | `test_p20_record_live.py` | take the picture one frame late |
| 3.1 | L3 | `_freeze.py`: key names (the rule of `_live_steps.py:95`, its `KEY_NAMES` imported; `HOME` added when `home=True`), `press`, `release`, `keys` over `set_input` (EMU:952) | `test_p20_freeze.py` | `release("A")` clears the whole mask |
| 3.2 | L3 | `Freezer(Cutter)`: one per emulator, holds all frozen words; `next_cut = frame + 1`; writes in `before_part` unless `is_open` | same file, fake emulator: writes, open frame, replace, unfreeze, range | write also when a frame is open |
| 3.3 | L3b | after L1: live | `test_p20_freeze_live.py` | write only once, at the call |
| 4.1 | L4 | `_cfg.py`: `patch_birthday`, `restore_birthday`: block 0xA0001, 2 bytes in the row (`row + 4`), own saved copy `config.lazpy-birthday` | `test_p20_profile.py` on a made config file | write at the row's offset value |
| 4.2 | L4 | `username`, `birthday` in EMU `__init__` (:391-466), `_prepare_files` (:486) and `_second_boot` (:500); a fresh workdir needs the second boot for either | same file; live row 9 | leave `birthday` out of the second-boot condition |
| 4.3 | L4 | `thumbnail`: EMU:1034-1043, `SaveInfo` (`results.py:126`) gets a last field with a default; the PNG comes from a small stdlib writer from bytes in `images.py` (the old one needs an array) | same file; live row 10 | take the picture after the save |
| 5.1 | L5 | `_win_locks.py`: who holds a file, by the Restart Manager (`rstrtmgr.dll`: start session, register file, get list, end) with ctypes; `_cli.py:566` `_holder_pid` uses it on win32. The lock file cannot be read: it is opened with share mode 0 (`_slots.py` `_win_try`) [C] | `test_p20_doctor.py`: hold a slot in a child, compare the pid (Windows); on the Mac a fake DLL that fails → `unknown` | return our own pid |
| 6.1 | L6 | `_hooks.py`: `FrameHook`, `StopHook`, `LogHook` (offset at registration, whole lines, bytes decoded with `replace`), `SaveHook` (`os.stat` per file, on Windows `os.open` + `os.fstat`; links not followed) | `test_p20_hooks.py` with a fake emulator and real files | hand out half a line |
| 6.2 | L6b | after L1: live | `test_p20_hooks_live.py` | base list not taken again at run start |

## 4. Lanes
S0, then **six at once**, each in its own worktree from `p20`. L1 merges first. L2, L3 and L6 are written against section 2 with a fake emulator that calls the Cutter methods; their short `b` parts (live tests) start from `p20` once L1 is in.

| Lane | May touch (nothing else) | Waits for |
|---|---|---|
| L1 splitter | `_split.py`, `emulator.py` (`run`, `_run_reply`, the five refusals, `close`), `_worker.py`, `wireless.py`, `tests/python/fakeworker.py`, `test_p20_split*.py` | S0 |
| L2 recording, L2b | `_record.py`, `_apng.py`, `test_p20_apng.py`, `test_p20_record*.py` | S0; b: L1 |
| L3 freeze, keys, L3b | `_freeze.py`, `test_p20_freeze*.py` | S0; b: L1 |
| L4 profile, thumbnail | `_cfg.py`, `images.py`, `results.py`, `emulator.py` (`__init__` to `_second_boot`, `save_state`), `test_p20_profile*.py` | S0 |
| L5 doctor | `_win_locks.py`, `_cli.py` (`_holder_pid`, `slot_report` text), `test_p20_doctor.py`; proof on the PC | S0 |
| L6 callbacks, L6b | `_hooks.py`, `test_p20_hooks*.py` | S0; b: L1 |

- **Main session at the merge:** `__init__.py` (`Hook`, `Recording` in `__all__`), `pyproject.toml` if needed, `USING.md`, `STATUS.md`, the skip list, `docs/storage/in-use.tsv`, `mkmap`, status files.
- **Phase 22's disassembly and call stack** are new modules with their own tests. They must leave alone: `emulator.py`, `_split.py`, `_worker.py`, `_client.py`, `wireless.py`, `results.py`, `_cli.py`, `images.py`, `_cfg.py`, `__init__.py`, `fakeworker.py`, `conftest.py`.
- Phase 19's lane D edits `USING.md`, `_cli.py`, `live.py` and merges before S0 (its plan, section 6).

## 5. Test plan
App = `build/testapp.3dsx` with its control file (`seed(...)` in `conftest.py`); symbols from `build/testapp.elf`. The tone app needs `write_component(seed)` (`test_audio_live.py:105`) and plays from frame 60. "Both" = Mac and PC.

| # | Behaviour | Input | Tool | Pass |
|---|---|---|---|---|
| 1 | a split run equals an unsplit one | `testapp`, two fresh workdirs, 300 frames: 3 `inputs`, shots at 7, 60 and 61, watch of one word every 7, `exact_inputs`, `stop_file` with a text the app logs before frame 300, `stop_every=30`; run B also has an empty `on_frame(every=11)`. Then the same pair on `testapp-tone` with only `audio` (120 frames), because `testapp` makes no sound | live, both | every `RunResult` field but `wall_s` is equal (shots by file bytes), the app's own log (it holds the keys per frame) is equal, and so is the sound, which is not silent |
| 2 | no callback, no cost | `run(1)` x 600 and `run(600)`: tag v1.6.0 against `p20`, in turns, 5 pairs, load under 10 | `tools/speed_table.py --only-extra` (its round trip, :226), each from its own tree with the same host and core; a unit test that an unsplit run still sends exactly the one old request | medians within 3 %; the request is byte for byte the old one |
| 3 | callbacks come at the right frames and may act | run A: `on_frame(every=10)` that presses A at frame 100; run B: no callback, `inputs=[(101, Buttons.A)]` | live, both | called at 10, 20, …; the two app logs are equal and hold the A key |
| 4 | exception, nested run, `close`, `stop_run` in a callback | fake worker | unit | section 1's table; the next `run()` works (not after `close`) |
| 5 | log and save signals | `LAZ_LOG_LEVEL=debug`, app writes its log file each frame; 90 frames | live, both | a line with the app's text; `testapp/log.txt` reported at each check; no call when the app is idle is a unit test |
| 6 | a frozen word is rewritten | `cheatword=1`; freeze `g_cheat_word` at 100; a callback writes 7 at frame 10; run to the app's next log of it | live, both | the app logs 100 |
| 7 | video | `draw=3d`, 120 frames, `clip.mp4` | live + `ffprobe`; skips with a named reason where ffmpeg is missing | 120 frames, 2.0 s ± 0.05, one sound stream, frame 60 looks like `shot` of frame 60 (mean difference under 8) |
| 8 | animated PNG | `testapp-tone`, 120 frames with `audio=True`, `clip.png` | live, both | delays add up to 120 frames; frame 60 equals the raw picture; the WAV holds exactly the samples of the run's own `audio` |
| 9 | name and birthday | fresh workdir, `username="LAZPY"`, `birthday=(2, 29)`, `kbd=1`; then the same workdir without them | live, both | the app logs LAZPY; config bytes `02 1D`; after the second boot the old bytes `0B 07` are back |
| 10 | thumbnail | `save_state(thumbnail=True)` at frame 120, then `load_state` | live, one machine | the PNG equals `screens()` before the save; the state loads |
| 11 | slow, dead and stuck encoder | fake ffmpeg | unit, both | no frame lost; clear `HostError`; no child left; the emulator runs on |
| 12 | `doctor` names the holder | a child holds slot 0 | unit on the PC | the child's pid |

**Size.** Too narrow? The equality test uses one script, but it holds every merge rule that can go wrong together; debug stops and faults at a cut are covered only by table tests (1.3), which is enough because they take the "last part" rule. Overkill? No
container but mp4 is recorded live: the others differ only in the suffix. Too edge-heavy? The odd cases run on the fake worker in seconds; six short live scripts carry the common use. No test repeats an old behaviour; the old suite runs once at the end.

## 6. Docs, gates, hours, risks, choices
**Docs:** `docs/USING.md`: new sections 12h callbacks, 12i freeze and keys, 12j recording (12g is taken); additions to 10 (thumbnail), 14a (name, birthday), 15 (`LAZ_FFMPEG`), 15a (`doctor`), 20 (every new name). `STATUS.md`: "What works" and "Known limits". The next file in `docs/release-notes/`.
Say plainly: freeze is per frame; callbacks never run inside a frame; ffmpeg is the user's own; a long animated PNG is big.

**Gates** (commands and locks: `docs/map/runners.md`). Each lane: its own new tests plus the old tests of the files it touched. Once, on merged `p20`:
- Mac: `make && make build/mic-gate`; `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`; then under `sh tools/maclock.sh wait p20`: `LAZ_REQUIRE_EMULATOR=1 nice -n 10 python3 -m pytest -q -rs tests/python`, and row 2.
- Windows PC: the same live command through that lane's `cenv.sh`, at most 2 emulator copies, under the shared lock; `tools/skips_check.py` on the junit file (a new allowed skip for row 7 goes in `tests/data/allowed-skips/`).
- Docs and records: `python3 -I tools/docs_check.py`; `python3 -I tools/mkmap.py && python3 -I tools/mkprogress.py && python3 -I tools/status_check.py --strict-handoff && python3 -I tools/map_check.py`.

**Hours:** 12 to 16 (roadmap: 11 to 15; phase 10 took 11.14 and phase 11 took 15.08 in `docs/hours.tsv`): S0 0.5, L1 4, L2 3, L3 1.5, L4 1.5, L5 1, L6 1.5, gates, docs and as-built review 2. The split per lane is a guess [I].

**Risks**
1. The equality test finds a core effect of short batches. The tone app's sound over split batches is already shown equal (`test_audio_live.py:100`). If another field differs, stop and report; do not loosen the test.
2. Encoder speed. Measured on this Mac, 400x480, 120 noisy frames, nice 15, default codecs [C]: mp4 4 ms a frame, mkv 3, mov 6, **webm 42** (24 frames a second). USING says webm is slow. zlib level 1 on noise: 13 ms and 768 KB a frame, the worst case for `.png`.
3. The PC may have no ffmpeg: row 7 then skips there and row 8 is the Windows proof. Nothing is downloaded.
4. Restart Manager may not name the holder of a file opened with share mode 0 [I]. Then L5 has the holder write `slot-N.pid` beside the lock and says so; the slot rules stay as they are.
5. `mp4` from an ffmpeg built without a default h264 encoder: its own error text is shown.

**Choices Guy may flip** (the first is what gets built)
1. `stop_run()` is public. Or keep it private for phases 21 and 22.
2. A slow encoder makes the run wait. Or drop frames.
3. `username` is a second name for `keyboard_text`. Or only `birthday` is new.
4. A frame that did not change makes the animated PNG's last frame longer, not a new one. Or one picture per frame.
5. The thumbnail is a file beside the state. Or inside the `.meta` file (needs host C).
