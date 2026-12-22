# Lane P report: Python camera and NFC calls, `RunResult.frame_open`

**Verdict: done.** All steps of the brief built, both gate suites green, five planted faults RED (one survived at first and got a new test).
Mac emulator runs only. Nothing here is a hardware pass, and the PC has not run.

Base 87e9d67, branch p16-p, not pushed. Core: <MAIN>/runs/p16/devcore-a/build-core/azahar_lazpy_libretro.dylib, sha256 a4ed6562906c...

## Commits
- 07ca9ed `_host.py`: six prototypes, byte pointers with a length
- 9da1184 `_worker.py`: five ops, events as an optional fourth argument of `run`
- 8571834 `errors.py`: a camera or NFC call at the wrong moment is a StateError
- 828cd4a `results.py`: `frame_open`
- 1fef44b `emulator.py`: the calls, `run(camera=, nfc=)`, `frame_open` instead of the guess; one line in `test_p15_fix15.py`
- 121113b `tests/python/test_p16_py.py` (54 fast tests)
- f7b0989 `tests/python/p16live.py`, `test_p16_camera_live.py`, `test_p16_nfc_live.py`
- 26a7084 T4: an item takes effect at exactly its frame (added after the plant that survived)

## Gate, word for word
Fast (`-m "not slow" tests/python`):
```
1271 passed, 20 skipped, 222 deselected, 27 warnings in 396.18s (0:06:36)
END rc=0
```
Live, under the lock, `LAZ_REQUIRE_EMULATOR=1`, two p16 files + test_p13_debug_live.py + test_p15_open_frame_live.py:
```
29 passed, 30 warnings in 263.50s (0:04:23)
END rc=0
```
0 skipped, also in the two p16 files (20 tests). This is the **second** run of that line. The first gave
`26 passed, 29 warnings, 3 errors in 144.02s (0:02:24)`: all three in the set-up of test_p15_open_frame_live.py, "build/testapp-probe.3dsx is missing".
The brief's step 0 does not list the probe app; I linked `testapp-probe.3dsx` and `.elf` from <MAIN>/build and ran the whole line again.

The two p16 files on the lazpy.4 core (`LAZ_REQUIRE_EMULATOR` empty):
```
20 skipped in 2.30s
END rc=0
```
Every reason starts "needs_core: azahar_lazpy_libretro.dylib has no camera and NFC calls (older than lazpy.5)".

The skip reasons of the 20 fast skips were not looked at. No test failed on a time limit.

## Planted faults (Python only, each taken out again; file byte-equal after)
| Fault | Test | Result |
|---|---|---|
| `frame_open` read as 0 | T16 | RED (2 failed) |
| event frame + 1 | T4 | first **SURVIVED**, RED after 26a7084 |
| the boot tag not sent | T7 | RED |
| lens ids 1 and 2 swapped | T3 | RED (3 of 4) |
| the tag file written back with the guest's bytes | T8 | RED (2 failed) |

- T4 as the brief has it (one item at frame 120) cannot see a one-frame slip: captures are about 6.5 frames apart, so 120 and 121 give the same log. The new test goes from one state through items at frames 1 to 8 and
  compares each with a split run; it also fails if the eight frames do not cross a capture. It takes about 70 s on the loaded Mac.
- The T8 plant writes the guest's bytes to the file at `nfc_read`. Writing the same bytes back would leave the sha256 as it was, so the brief's wording taken literally could not have been seen by a sha256.

## What the live tests show
T1 PNG path, T2 YUV corners 554D 1595 FF1D 95E2, T3 each lens (inner mirrored, plain with flip=none), T4, T5 (same process and new process, 120 frames equal), T7 (at boot, after `nfc_wait_searching`, and by `run(nfc=)` items),
T8 (+2 fresh tag, +1 own app id, file sha256 unchanged), T9 (two equal runs, write date 2000-01-01), T10, T11, T16, T18 (unpacked state holds `lazpy-tag:`, not the file name or folder).
Added beyond the brief: a second tag refused at frame 3 of a batch gives StateError "frame 3: a tag is on the reader...", the two frames before it stay run, and the Emulator goes on.
By hand once, not a test: `Emulator(state=S, nfc=T)` with a tag in S gives StateError "a tag is on the reader: nfc_remove() first".

## Differs from the brief
- No frozen name differed. `_abi.py` has no constants for the event kinds, so `emulator.py` defines `EVENT_CAMERA, EVENT_NFC_PLACE, EVENT_NFC_REMOVE = 1, 2, 3`.
- **An existing test was edited**: the fake host result in `test_p15_fix15.py` now sets `frame_open = 1` (host ABI 11 always says it). Its assertion is unchanged.
- `run_until` also takes `camera=` and `nfc=`, because its docstring promises run's options.
- `_stop` is now cleared right before the request, so a Python-side argument error keeps the old stop too.
- T7 checks the logged serial only: the test app does not log the tag's name.

## Not proven
- The PC (Windows) has not run any of this. Real hardware has not either.
- A second tag after a removal: this test app never searches again.
- The numpy picture form through `Emulator`: no test of this lane uses it, live or fast; it goes through the same `load_picture` as the PNG and tuple forms.

## Hand-over
**Skip lists.** `winlive.txt` already has the camnfc_app lines, and its `source_app` line covers T16. Only for a Windows run **before step B** (released core still lazpy.4), add to `winlive.txt` and `w7.txt`:
```
test_p16_camera_live.py::* => ^needs_core: .*has no camera and NFC calls \(older than lazpy\.5\)
test_p16_nfc_live.py::* => ^needs_core: .*has no camera and NFC calls \(older than lazpy\.5\)
```
Take them out at step B. If the PC's Python is older than 3.14, `w7.txt` also needs:
```
test_p16_nfc_live.py::test_t18_a_state_names_neither_the_tag_file_nor_its_folder => compression\.zstd
```
`conftest.py`, `fast.txt` and the workflows: no change needed.

**Step B:** `p16live.need_p16_core` turns from `pytest.skip` to `pytest.fail` (one line).

**Rows for docs/storage/in-use.tsv** (tab-separated):
```
.claude/worktrees/p16-p	laz-1640 lane P worktree	2026-12-22	p16-p merged
runs/p16/p	laz-1640 lane P: gate and plant logs, states/t5, states/t10	2026-12-22	phase 16 closed
/tmp/libazahar-py-p16-p-report.md	laz-1640 lane P report	2026-12-22	copied to docs/reviews
```

**States for the save-state library** (made by the dev core, app testapp-camnfc sha256 cd3f48b6...; git-ignored; restored by the tests with the app and its ELF):
- `<MAIN>/runs/p16/p/states/t5/capture.state` (+ .meta, .sd): the guest waits for its third capture, context B. Recipe: control `mode=camera cam=0 size=ctr fmt=rgb565 ctx=b`, `camera=` noise 400x240 seed 11, run frame by frame until count >= 2 and waiting is 1. Pass the same `camera=` again.
- `<MAIN>/runs/p16/p/states/t10/mounted.state` (+ .meta, .sd): a tag mounted and written once by the guest. Recipe: control `mode=nfc write=1 again=1`, `nfc=make_test_tag()`, run until the log has `appcrc`, then 5 frames.
- The copies were moved out of the folder they were saved in, and the copies were not loaded again; a state may hold its saver's SD path, so read the guest through `g_camnfc`, not the log.

**Public signatures, for lane QL**
```python
Emulator(app, workdir, *, ..., camera: Any = None, nfc: bytes | str | Path | None = None)
Emulator.run(frames, *, ..., camera: Iterable[tuple] = (), nfc: Iterable[tuple] = ()) -> RunResult
    # camera items (frame, picture[, which]); nfc items (frame, tag or None); None = black / take off
Emulator.run_until(file, text, max_frames, *, ..., camera=(), nfc=()) -> RunResult
Emulator.set_camera(picture, which: str = "all") -> None    # all outer outer_right outer_left inner
Emulator.nfc_place(tag) -> None
Emulator.nfc_remove() -> bytes
Emulator.nfc_read() -> bytes
Emulator.nfc_state() -> NfcState          # .state, .tag_on
Emulator.nfc_wait_searching(max_frames: int = 600) -> int
RunResult.frame_open: int = 0             # 1: the batch ended inside frame frames + 1
```
