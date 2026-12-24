# laz-2100: the build lanes of phase 21 (J, R, W, L)
**Goal:** `Emulator(rewind=Rewind())`, `emu.back(n)`, `emu.rewind_range` and `emu.recorded_inputs()`, all in Python on the part loop of phase 20.
Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Read `~/.claude/python-golden-rules.md` before Python.
**The plan is `docs/plans/phase-21.md` (rev 2); its text wins over this page.** Read sections 1 and 2 whole, and the rows of section 5 your lane names. Item: laz-2100. A lane is a sonnet agent, under 100 calls.

**Main session, before the lanes:** make branch `p21` from `p20` with the plan and this page on it, and one worktree per lane at `.claude/worktrees/p21-<lane>`, branch `p21-<lane>`, with `vendor` and `dl` linked; `build` and the core linked for L only. Each worktree and report file gets its row in `docs/storage/in-use.tsv`.
**Order:** J at once. R when J is merged into `p21` and step 0's report (`/tmp/libazahar-py-p21-memory-report.md`) is read: tell R which answer holds. W when phase 20 is on main and R is in `p21`, not while phase 22 or 23 is being wired. L after W.

**All lanes**
- `MAIN` = the main checkout, read-only for you except your folder `MAIN/runs/p21/<lane>/`. Work in your worktree, by absolute paths. Touch only the files your section lists. Commit there per step, exact paths, identity by rule 4, trailer `Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>`. No commit outside your branch, no push, start no agents, never a bare `git stash`, never `git add -A`.
- The names, signatures and error texts of the plan and of this page are final. If the code makes one impossible, or contradicts what is said here, stop and report; do not change it. Go by a method's name, not by a line number.
- **Guy's rule for tests: each one is necessary, the set is minimal, and it starts from the quickest state.** Build your rows of plan section 5, no others. Put the cases of a row into few test functions.
- Run: `PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs -m "not slow" tests/python/<your files>`, with `timeout: 600000`, in the foreground. Never the whole suite: it runs once, on the merged branch. No lane but L boots an emulator.
- Each planted fault: seen RED in its row, undone, the row green again. Quote both lines. If a fault SURVIVES, say so and strengthen the row, not the fault. A planted fault never stays in a commit.
- Standard library only. No local path and no other project's name in a tracked file or commit message. Before the last commit: `python3 -I tools/docs_check.py` and `python3 -I tools/status_check.py --strict-handoff`.
- `docs/`, the status files and `__init__.py` belong to the main session. Put the text USING needs, and what the next lane must know, in your report.
- Report: `/tmp/libazahar-py-p21-<lane>-report.md` (commits, test lines word for word, each fault RED or SURVIVED, what stays unproven, text for the docs). Hand back in about 15 lines: verdict, test lines, open items, the path.

## J: the journal and the ring, pure (about 50 calls)
**Waits for:** nothing. **Files:** `python/libazahar/_journal.py`, `tests/python/test_p21_journal.py`. **Read:** `inputs.py` (`Held`, `as_record`, `apply_item`, `fold`); `Part` in `_split.py`; `_device_events` and `EVENT_*` in `emulator.py`.
No emulator, no file access, no clock in this module. All frames are absolute.
```python
def items(before: Optional[Held], after: Held) -> List[Item]
class Run(NamedTuple):   frames: int; inputs: List[Tuple[int, Item]]; exact: bool     # frames of inputs count from 1
class Poke(NamedTuple):  op: str; args: tuple                                          # one worker request
class Journal:
    def __init__(self, frame: int) -> None      # the point's frame; also .end (last whole frame), .broken_at (None or a frame), .bytes
    def add_part(self, part: Part) -> None
    def add_poke(self, frame: int, op: str, args: tuple) -> None     # after `frame`
    def held_at(self, frame: int) -> Held
    def cut_after(self, frame: int) -> None
def pieces(journal: Journal, target: int, held: Held) -> List[Union[Run, Poke]]
@dataclass
class Point:             path: Path; frame: int; bytes: int; sd_bytes: int; pictures: Dict[int, Tuple[Optional[bytes], int, int]]; journal: Journal
class Ring:
    points: List[Point]                          # oldest first
    def add_point(self, point: Point) -> None
    def break_at(self, frame: int) -> None
    def evict(self, keep: int, max_bytes: int) -> List[Path]
    def find(self, target: int) -> Optional[Point]
    def range(self, now: int) -> Tuple[int, int]
    def nearest(self, target: int) -> Tuple[Optional[int], Optional[int]]     # reachable frames below and above a target that is not
    def cut_after(self, target: int) -> List[Path]
    def clear(self) -> List[Path]
    def recorded(self) -> List[Tuple[int, Item]]
```
`evict`, `cut_after` and `clear` return the paths of the points that went; the caller deletes the files.
1. **`items`**: only what differs, as whole items (`Buttons`, `Touch`, `Circle`, `CStick`, `Motion`). A touch that is up in `after`: `Touch.up`, and when its place differs too, `Touch(x, y)` before it. `before=None` gives everything held, all five kinds. Always true: `apply_item` over the list turns `before` into `after`.
2. **`Journal.add_part`**: the held state at `part.first` is `part.held`; then each 15-int record at frame `r <= part.frames` is `Held(*rest)` at `part.first + r - 1`, and replaces an entry of the same frame. Store an entry only when it differs from the one before. A record beyond `part.frames` belongs to a frame left open: leave it out, the next part's `held` has it. The first entry of a journal is always stored. `end = part.first + part.frames - 1`.
   Events `(r, kind, cam, w, h, data)` become pokes after `part.first + r - 2`, only for `r <= part.frames` (+1 when `frame_open`: the event acted at that frame's start): kind 1 is `("camera", (cam, data, w, h))`, 2 is `("nfc_place", (data,))`, 3 is `("nfc_remove", ())`. **Mind the order:** the event has `w, h, data`, the request `data, w, h`.
   Pokes keep their order of arrival within a frame. `exact`: an entry when it changes. `bytes`: 200 per input entry, 100 per poke plus the length of its data (None is 0); the same picture object is counted once.
3. **`cut_after(F)`**: drops inputs and `exact` entries of frames > F and pokes after F *and at F* (a poke "after F" was made once F had ended), sets `end = F`, `broken_at = None`.
4. **`pieces(journal, target, held)`**: from the state at `journal.frame` to the end of `target`. Pokes after the point's own frame come first; a poke after frame N stands behind the run that ends at N; pokes after `target` are left out. Runs are cut at the pokes, where `exact` changes, and at 100,000 frames. The first run's frame 1 carries `items(held, held_at(journal.frame + 1))`; `held` is what the emulator holds after the load.
5. **`Ring`**: a point at frame P reaches P + 1 up to its journal's end, or up to `broken_at`, that frame included. The next point's frame is the end of this one's journal, unless a break lies between. `break_at(f)` marks the newest journal, if it is not marked yet. `find(F)`: the newest point with `frame < F` that reaches F; one journal is enough for every target. `range(now)`: (oldest reachable, now), or `(now, now)` when nothing is reachable.
   `evict`: oldest first, while there are more than `keep` points or the sum of point bytes, their pictures (one object counted once) and journal bytes is over `max_bytes`; the newest always stays. `cut_after(F)`: points with `frame >= F` go, the journal of the one that stays newest is cut.
   `recorded()`: the newest stretch without a break. With O = the frame of its oldest point + 1, the list covers O + 1 to the end; frame 1 is O + 1 with `items(None, held_at(O + 1))`, then only changes, also across points. Empty when the newest journal is broken, or the stretch ends at O.

**Rows and faults:** U1: leave out `Touch.up`; count an event one frame late; keep the record of the open frame; put a poke before instead of after its frame. U2: evict the newest; let `find` go through a break; start `recorded()` one frame earlier (at O). Each RED in its row.

## R: the engine (about 90 calls)
**Waits for:** J merged into `p21`; the answer of step 0. **Files:** `python/libazahar/_rewind.py`, `tests/python/test_p21_rewind.py`. **Read:** `_split.py` whole; in `emulator.py`: `run`, `_run_plain`, `save_state`, `load_state`, `_send_picture`, `_reapply_debug`, `_close`, `_boot_pictures`; `_scan` in `_hooks.py`; `errors.py` (`from_code`); the fixture `fake` and `Spy` in `test_p20_split.py`; `make_emulator` in `test_audio.py`.
```python
@dataclass(frozen=True)
class Rewind:            every: int = 600; keep: int = 20; max_mb: int = 1024      # checked in __post_init__, ArgumentError
class Rewinder(_split.Cutter):  order = 20                                       # holds weakref.ref(emu)
def attach(emu, options: Rewind) -> None         # ArgumentError unless a Rewind; clears left-over points; first scan; sets emu._rewind
def back(emu, frames: int) -> int
def rewind_range(emu) -> Tuple[int, int]
def recorded_inputs(emu) -> List[Tuple[int, Item]]
```
`emu._rewind` is the `Rewinder` or None (W adds the class default; your tests set it). `back` and `recorded_inputs` without one: `StateError` "boot with rewind=Rewind() to go back". Errors go through `emu._client.annotate`.
1. **`Rewind`**: ranges as plan section 1, a bool refused. `max_mb` counts 1 << 20 bytes. *U5: one line per refusal that this file makes.*
2. **`Rewinder`**: the table of plan section 2, method by method. State: the ring, `wanted`, the frame the last part ended at, the last scan, the pictures `{cam: (rgb, w, h)}` (from `emu._camera_boot`, whose values are `(w, h, rgb)`; read the class default when it is missing), a counter for file names, `busy` (inside `back`), `keep_files`.
   - Distance: `gap = max(1, every // 10)`. `next_cut(frame)` = the next multiple of `every`; when one is wanted, at most `max(frame + 1, newest + gap)`. In `at_cut`, a due multiple less than `gap` after the newest point is skipped.
   - Saving: `emu.save_state(path)` in both places. The point's frame is `SaveInfo.frame_total`. The bytes by a walk of the files. Then `evict`, then delete. A journal over `max_mb / keep` sets `wanted`.
   - A save that raises `StateError` or `HostError` while `emu._client.closed` is False: `warnings.warn` (`RuntimeWarning`) "rewind: a point at frame N could not be saved (reason); trying again in G frames", delete its files, `break_at`, wanted, and the next try counts `gap` from this frame. Everything else goes out.
   - Over 2 s (`time.monotonic`): once per emulator "rewind: saving a point took S s: put the workdir on an SSD, or raise every=".
   - Files: `point-<counter>` and the six other names of plan section 2, by a full match on the name; anything else in the folder is never touched. A file that cannot be deleted: once more after 0.2 s, then leave it.
   - A break = `ring.break_at(last whole frame)` and wanted. Every break in the plan's table goes through one method.
   - If step 0 says that a stop shifts the guest: a part with `frame_open` is a break too (one line).
   *U2b. Faults: save while stopped; a guest crash is no break. U3. Faults: let the save's `HostError` out; no `gap`.*
3. **`back`**: the five steps of plan section 2, in that order. `frames`: an int, not a bool, 0 or more, else `ArgumentError`.
   - Not reachable: `StateError` "frame F cannot be reached: back() reaches A to B; nearest: X before it, Y after it".
   - Space: `shutil.disk_usage(emu.sd).free < point.sd_bytes`: `StateError` "not enough free space to put the SD folder back: N MB needed, M MB free; nothing was changed". No request is sent before this.
   - Set `keep_files` before the load and take it back at the end when the host is alive: a guest exit inside the replay closes the emulator from within. `busy` in a `try/finally`.
   - The load: `emu._client.request("load_state", (str(point.path),), emu._state_wait(<its .sd folder>, None))`. `HostTimeout` and `HostCrashed` go out as they are. Any other `LibAzaharError`: request `"audio_count"` with `()`. If that raises an error whose text holds "needs a successful azh_boot", the host is dead: `emu.close()`, then `StateError` with the text of plan section 1. Any other outcome: refused; a break, `StateError` "the point at frame P was refused (reason); the emulator is as it was".
   - Pictures and pokes go straight to `emu._client.request(op, args, Wait(total=emu.timeout))`, not through `set_camera` or `memory.write`. A lens the point has no picture for, and that has one now: `(cam, None, 0, 0)`, the form of black (`_picture(None)` is `(0, 0, None)`).
   - Replay: `_split.run_quietly(emu, run.frames, inputs=run.inputs, exact_inputs=run.exact)`. Not `run.frames` whole frames by `"frames"`, a `GuestError`, or a poke the host refuses: `StateError` "the replay of frame A to B ended early (reason)".
   - `changed("load")` and `_reapply_debug()` also after a failed replay, if the client is open. Then the ring's `cut_after`, `last frame = F`, the new scan.
   *U4. Faults: load through `emu.load_state`; do not send the pictures; start with an empty picture table; no `_reapply_debug` after a failed replay; leave out the new scan; delete the files after a dead load; skip the space check.*
4. **`rewind_range`**: `(frame_total, frame_total)` without a `Rewinder`; **`recorded_inputs`**: `ring.recorded()`.

**The fake:** write a small client in your test file (the `p20` mode of `fakeworker.py` answers a save with None). It keeps `requests`, counts `final_frame_total` (with `host_map()` None the emulator reads that), answers `run` with an `_abi.Result` built from a script (whole, stopped with and without an open frame, guest error), writes `<path>`, `.meta` and one file in `.sd/` for `save_state`, and copies the frame back for `load_state`. Per test: an error for the nth save, for the load, or for everything after it. Free space and the clock by `monkeypatch`.

## W: the wiring (main session)
**Waits for:** plan section 4. **Files:** `emulator.py`, `_hooks.py`, `wireless.py`, `_gdb.py` (when phase 22 is in), `__init__.py`, `tests/python/test_api.py`, `tests/python/test_p21_wiring.py`, `tests/python/test_p20_live.py`, docs, maps, items.
1. `emulator.py`: class default `_rewind = None`; `rewind: Optional[Rewind] = None` at the end of the public arguments of `__init__`, checked with the other arguments, before any folder is made; with `mic=`: `ArgumentError` "rewind= does not go with mic=: a replay would hear other sound". `_rewind.attach` as the last step of the boot's `try` block. `back`, the property `rewind_range` and `recorded_inputs` after `reset`, one line each. Docstrings by plan section 1.
2. `load_state` and `load_raw_state`: `self._stop = None` moves behind the request.
3. `_hooks.py`: `LogHook.changed(kind, args)` for `"load"` and `"raw_load"`: `_offset` becomes the file's size; when the last byte is not a newline, everything up to the next one is dropped at the next check. `_HOST_LINES` gains `b"[info] state save k="`. The host's own load line stands before the new place, so it needs no entry.
4. `wireless.py` `_join`: "copy N has a hook, freeze, recording or rewind= ...". `GdbServer.__init__` and `serve`: beside `_refuse_in_group`, before a port is opened: `StateError` "this emulator was booted with rewind=: boot without it to use gdb".
5. `Rewind` in `__all__` and `PUBLIC_NAMES`. V3 in `test_p20_live.py`: `rewind=Rewind(every=10)`, `assert emu.rewind_range[0] < TONE_FRAMES`, and `recwarn` holds no text "could not be saved".
6. **Rows** in `test_p21_wiring.py`: U5 (not a `Rewind`; `mic=`; the link's and gdb's refusal), U6, U7. **Faults:** U6: remove `LogHook.changed`; remove the save line's entry. U7: `_stop = None` before the request again.
7. Run `test_p21_*.py`, `test_p20_*.py`, `test_audio.py`, `test_api.py` with `-m "not slow"`; then the docs of plan section 6.

## L: the live rows and the cost (about 70 calls)
**Waits for:** W. **Files:** `tests/python/test_p21_live.py`, `tools/rewind_cost.py`, small fixes in `python/libazahar/_rewind.py` (each named in the report). **Read:** rows V1a to V4 and their rule; `d_helpers.py`; `tests/testapp_log.py` (`write_control`); `p16live.py`; `test_p16_camera_live.py`; `memory_blocks` in `tools/save_effect.py`; `tools/scenes.py`; `tools/quiet_run.py`.
The Mac: under `sh tools/maclock.sh wait p21-L`, released after each run, also after an error. The PC: under its shared lock, by `runners.md`. No window, no sound out. `pytestmark = pytest.mark.slow`, `LAZ_REQUIRE_EMULATOR=1`.
1. **V1, one test function, one boot** of `build/testapp.3dsx` with `write_control(seed, draw="3d", cheatword=1)`, `elf=`, `Rewind(every=60, keep=3)`. `note()` = frame, both pictures, the bytes of the app's SD log, sha256 per 64 KB block of every memory domain. The compare names the first block that differs, by address.
   | From | Do |
   |---|---|
   | 0 | `run(61)`; note 61 |
   | 61 | `run(60)`: A down at 110 (frame 49 of the run); note 121 |
   | 121 | `run(19)`: touch at 125, A up and circle pad at 130, touch up at 135, pad to 0 at 140 |
   | 140 | write 2 bytes at `g_cheat_word`; `freeze("g_cheat_word+2", value, size=2)`; `run(5)`; remove the freeze |
   | 145 | `run(2)`; breakpoint on `hidScanInput`; `run(5)` must stop with `frame_open == 1`; `breakpoints.clear()`; run on to 160; note 160 |
   | 160 | `run(40)`; `rewind_range == (61, 200)`: the points stand at 60, 120, 180 |
   | 200 | back to 160, 121, 61; compare each with its note (V1a) |
   | 61 | `run(80)` with buttons, touch and pad; note 141 and `recorded_inputs()`; `back(80)`; run the list; compare with 141 (V1b) |
   | 141 | `back(10)`: 131, and `rewind_range[0]` is still 61; note 131; `reset()`; `run(5)`; `back(5)`; compare with 131 (V1d) |

   Write and freeze take different halves on purpose: the freeze would hide the write. Both values must be in memory at 160, else the row proves nothing: assert it. Check the size argument and the `NAME+OFFSET` form of `freeze` in `_freeze.py` first. Pass rule: plan, "V1a's rule after step 0"; the same rule holds for V1b and V1d.
   **Faults:** `pieces` leaves out the pokes (V1a); `recorded()` starts one frame earlier (V1b); no new scan in `back` (V1d). Each RED at its own compare.
2. **V2, one boot** by `p16live.boot`, control `mode=both`, `cam=0`, `size=ctr`, `fmt=rgb565`, `camera=` picture 1, `Rewind(every=60)`, by the row's frames. A note is `log_text(emu)` and `nfc_state()`. Between 125 and 175 lies no point, so the replay from 120 repeats both events. In `mode=both` the app opens the reader but does not search [I]: compare `state` and `tag_on` as they are, and assert that `tag_on` differs between the two notes. After the last 30 frames the newest capture's `crc` is picture 1's (`gate_p16_c.r565`). **Fault:** an empty picture table at the start.
3. **V3**: run the row in `test_p20_live.py` as W left it. **Fault:** `every=1000` (RED at the range).
4. **V4, `tools/rewind_cost.py SCENE... --workdir DIR [--frames 1800] [--core PATH]`**: per scene two copies by `scenes.open_scene`, one after the other, off and on (`_rewind.attach(emu, Rewind())` after the scene is open): seconds and frames per second; per point the seconds and bytes; seconds of one `back(300)`; then 300 times `run(1)`, off and on. One table line per scene, and `--json`. It prints the free space first and stops when 4 GB are not free. The second scene is the large one of `docs/research/phase-19-measurements.md`: the main session gives you its scene file; its name and path go into no tracked file. Once per machine, quiet, on the SSD.
5. V1 and V2 on the PC with the same tests (a script by scp, never inline bash through PowerShell). Look there at `back(10)`: a break after it means late file times (plan, risk 3): report it, do not loosen the row.

**Lane W goes to a sonnet agent (2026-12-24 22:08), from `p21` with `p20` merged in; about 80 calls.** The "All lanes" rules hold, but for this lane the files of W's list are yours, docs included (USING, its section list, `docs/map` lines); item files, `docs/status` and `docs/hours.tsv` are not. Three changes:
- The `GdbServer` half of step 4 and its row in U5 are left out: `_gdb.py` is not on this branch. The main session adds them when phases 21 and 22 meet.
- Step 0's answer is not in yet. `STOP_IS_BREAK` in `_rewind.py` stays as it is.
- One gap of the engine is closed here, so `_split.py` and `_rewind.py` are yours for this step only. A run refused at a camera or tag event of frame N has already acted on the camera events before N, but `part_done` never comes, so the engine's table of pictures misses them and a later `back()` could send an old picture. In `_Loop.send`, where the refusal is handled and `refused` is known: call `changed(emu, "camera", (cam, data, width, height))` for each camera event of the part with a frame below `refused`, in order. In `Rewinder.changed`, a camera change while `_pending` is on only updates the picture table: the break comes at the next `before_part`, as today. Check with `host/` in which order the events of the refused frame itself act, and count those that did act too. One row in `test_p21_wiring.py` with the fault "the call removed".
