# laz-1600 step 4: camera and NFC on the command line and in live sessions, protocol 8, docs (lane QL, worktree `.claude/worktrees/p16-ql`, branch `p16-ql` from the base commit named in your dispatch)

`<MAIN>` = the main checkout, the first path `git worktree list` prints. `<WT>` = `<MAIN>/.claude/worktrees/p16-ql`. `<CORE>` = `<MAIN>/runs/p16/devcore-a/build-core/azahar_lazpy_libretro.dylib` (read-only; it still says lazpy.4).
`<OLD>` = `<MAIN>/runs/p16/core-lazpy4/azahar_lazpy_libretro.dylib`.
Standing rules: `docs/map/rules.md` (read first). Golden rules: `~/.claude/python-golden-rules.md`. Commands: `docs/map/runners.md` (Mac section).
Plan: `docs/plans/phase-16-a.md` sections 0, **2.3, 2.4, 2.5 (forms and texts are frozen: read them whole)**, 4.4, 4.5, rows T14 and T15 of section 6.
Item: `docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md` (also 1630, 1640). Review it answers: `docs/reviews/p16-review.md`; tag rules and the exact docs text: `docs/reviews/p16-ip-report.md` "Conditions", "Name", "Wording".
Stop rule: if the code contradicts an anchor below, stop and report. Lines move: grep each anchor first. Commit in the lane per step, before the gate; identity
`Guy Shtainer <293649481+GuyShtainer@users.noreply.github.com>`, trailer `Co-Authored-By: Claude Code <noreply@anthropic.com>`, exact paths. No push, no `git stash`, no merge, no agents.
Machine: Mac. Every emulator run goes under the lock: `sh tools/maclock.sh wait p16-ql 7200`, then `release p16-ql`, per run. Stop only processes and sessions you started. No core build.
Disk: `df -h /System/Volumes/Data` first; stop below 8 GB free. Run output only in `<MAIN>/runs/p16/ql/`, live sessions in a root of your own (as the live tests do); delete them when done.

**You own** `python/libazahar/_cli.py`, `live.py`, `_live_holder.py`, `_live_proto.py`, `_live_recipe.py`, `tests/python/fakeemu.py`, the new tests below, `docs/USING.md` (part B's lane W6 writes there after you), `README.md` (one line), `STATUS.md`.
Lane L1's cache-folder lines in `live.py` stay as they are. **Do not touch:** `emulator.py`, `_worker.py`, `_host.py`, `_abi.py`, `errors.py`, `results.py` (P, then W5: a fault there is a report), `_slots.py`, `_live_win.py`, `nfc.py`, `_picture_in.py`, `host/`, `core/`,
`conftest.py`, `__init__.py`, skip lists, `.github/`, `docs/map/`, `docs/status/`, `docs/storage/`. Protocol 8 carries only the keys below; nothing for wireless. No key flag of any kind; names say `nfc`; tags only from `make_test_tag`.

## Steps
0. **Setup.** The main loop has made the worktree and its `vendor`, `dl` and `build-core` links, on a base that holds P and hf. In `<WT>`: `make`, then link `<MAIN>/build/testapp.3dsx`, `testapp.elf`, `testapp-camnfc.3dsx`, `testapp-camnfc.elf`, `testapp-probe.3dsx`, `testapp-probe.elf` (the open-frame live test needs them) into `build/`.
   Then grep every name you build on, and **stop and report if one is missing or different**: `Emulator(camera=, nfc=)`, `set_camera(picture, which="all")`, `nfc_place`, `nfc_remove`, `nfc_read`, `nfc_state`, `run(camera=, nfc=)`, `RunResult.frame_open`,
   `libazahar.nfc.make_test_tag(path=None, *, serial, name, character_id, app_id, app_data)`, `libazahar._picture_in.WHICH`, `tests/python/p16live.py` `need_p16_core`.
1. **`_cli.py`** (`_check_batch` :235, `_run_once` :252, `--mic` :569, `main` :607).
   - `run`: `--camera [WHICH=]FILE` (repeatable), `--camera-at FRAME:[WHICH=]FILE|none` (repeatable), `--nfc FILE`, `--nfc-at FRAME:FILE|none` (repeatable), `--nfc-out FILE`. FRAME = the digits before the first colon (`120:C:\pics\a.png` works);
     `WHICH=` counts only when the text before the first `=` is in `WHICH`. Put both parsers in one place that `live.py` and the recipe code import. Frames outside 1..`--frames` or falling: refused in `_check_batch`, before the boot.
   - `--nfc-out`: after the run write the bytes of the tag on the reader. No tag, a closed Emulator or an open frame: a line on stderr that says so, no file, the exit code stays.
   - New command `make-test-tag OUT [--serial N] [--name TEXT] [--character N] [--app-id N]`: calls `make_test_tag`, prints the path and size. No default beyond the function's own, no list of numbers in the help.
2. **`_live_proto.py:22`** `LIVE_PROTOCOL` 7 -> 8, with its docstring line.
3. **`live.py`.** `start` (:221): `camera=None`; files checked and copied into `<session>/camera/<sha12>.png` before the spawn (pattern `_check_mic` :321), session.json key `camera` = list of `[which, path]`; `old_keys` (~:300) gets `(8, "--camera")`, `_need_flag_protocol`
   (:615) too. `LiveSession` methods beside `reset` (:730), all through `_new_op(..., needed=8)`: `set_camera(picture_path, which="all")`, `nfc_place(path)`, `nfc_remove() -> bytes`, `nfc_read() -> bytes`, `nfc_state()`. The client sends absolute paths.
   Verbs in `add_parser` (:1168) and `_run_verb` (~:1057): `live camera NAME FILE|none [--which W]`; `live nfc NAME place FILE | remove [--out F] | read --out F | state`. The client writes `--out`. No live `nfc wait`.
4. **`_live_holder.py`.**
   - `_open_frame` (:140) -> `getattr(result, "frame_open", 0)`, docstring with it; its callers (:716, :731) and `_after_run` (:884) use it as before.
   - `_boot` (:287): `extra["camera"]` from the config, only when asked.
   - Ops `camera` `{path or null, which}` and `nfc` `{do: place|remove|read|state, path}` in `_dispatch` (:650). Each first `_refuse_while_stopped()` (:933), then copies the file into `<session>/camera/<sha12>.png` or `<session>/nfc/<sha12>.bin` and gives the **copy** to
     the emulator; when the emulator refuses, no recipe line and no new copy stay. `remove` and `read` reply with the 540 bytes as base64 (`data`) and `sha256`.
   - Then the recipe line, through `Recipe.comment`, and `_flush_recipe`: `# camera-at: FRAME WHICH PATH|none sha256=HEX` (no hash with `none`), `# nfc-at: FRAME PATH sha256=HEX` or `# nfc-at: FRAME none`; FRAME = `_session_frame() + 1`. A read or state writes none.
   - `_new_segment` (:383): one `# camera: WHICH=PATH sha256=HEX` header line per lens that has a picture **now** (keep that map in the holder): a load and a reset keep the pictures. The tag needs no header line: a state brings its own, a reset has none.
   - `_status` (:1118): `camera` (the lenses that have a picture) and `nfc` (`{state, tag_on}`; null on a core without the exports and while stopped). Status must never fail because of them. `_slim` keeps `camera/` and `nfc/`: leave it alone.
5. **`_live_recipe.py`.** `_trim` keeps every `#` line: drop `camera-at` and `nfc-at` lines whose FRAME is past `top`. `_argv` (mic pattern :91) turns the three keys into `--camera`, `--camera-at`, `--nfc-at`. `_hash_caveat` looks at `values[0]` only: for these keys check
   every line, and mind that the path sits after FRAME and WHICH. Add the caveats to `recipe_reply`.
6. **Fast tests.** `fakeemu.py`: `camera=`, `nfc=`, `set_camera`, the four `nfc_*` calls (noted in `calls`), and `frame_open` = 1 in its open-frame mode (`LAZ_FAKE_OPEN`, :200). New `test_p16_cli.py` (both parsers with a Windows path, a file named `a=b.png`, bad frames refused
   before the boot, `make-test-tag`, `--nfc-out` without a tag). New `test_p16_live.py`: each verb, recipe lines and FRAME, the trim rule, a changed copy gives a caveat, refusal while stopped, status keys, header lines after a load and after a reset; T15's fast half with
   the old-holder stand-in of `test_p12_live.py:158`: exit 2, "... needs live protocol 8: restart the session: it runs older code", also for `start --camera`. `test_p15_open_frame.py` stays green.
7. **Live tests**, new `tests/python/test_p16_live_live.py` (`slow`; patterns `test_live_recipe_live.py`, `test_p13_live_live.py`; the `cli` fixture from `test_live_session_live`; `need_p16_core`). The app's `mode=both` runs the camera loop only, so T14 is two sessions, both with
   `--elf` and `--watch g_camnfc:168` (the witness: the 42 words after the last frame; also compare the last shot):
   - camera, `mode=camera`: start `--camera A`; `do "wait 60"`; `save-state S`; `camera B`; `do "wait 60"`; `load-state S`; `do "wait 60"`. Replay the printed commands of segments 1 and 2: words and shot equal, and B's CRC is in them. Segment 2 opens with `# camera:` B.
   - tag, `mode=nfc write=1 again=1`: start; `do "wait 60"`; `nfc place`; `do "wait 120"`; `nfc remove --out F`; `do "wait 30"`. Replay: words, shot and SD log equal (the live copy of the log may lack its last line). F holds 0xD8 in the app area (0x0DC, 0xD8 bytes).
   - T15 on `<OLD>`: `live camera`, `live nfc ... state` and `run --nfc` give exit 13 and "camera / nfc needs core lazpy.5"; the session lives on. The core comes from the fixture `old4_core` (lane SD's, `LAZ_CORE_OLD4`; in `conftest.py` since the SD merge), without `need_p16_core`.
   - **Plants, each RED, then removed:** FRAME one too low (T14: the `state` lines of the app's log carry its loop count, so the tag session shows it); `needed=8` dropped (T15); `_trim` keeps late lines (fast).
8. **Docs.** `docs/USING.md`: 2a (:43: the flags, `make-test-tag`), 2b (:100: verbs, `--camera`, protocol 8, status keys), new "12e. Camera" and "12f. NFC tags" after 12d (:729) and before "12. " (:744), 10 and 10b (plan 2.4's table), 10a (a row: a tag's dates and bytes repeat on
   one machine, never compared between two), 19 (the refusals of plan 2.5), 20 (signatures: `docs/reviews/p16-p-report.md`, last section; `run_until` takes `camera=` and `nfc=` too), 12e (a 2048x2048 photo takes about 15 s to read: resize big photos first). 12e says: the inner camera is mirrored by default, effects do nothing, both outer lenses at once is untested, the computer's camera is never opened.
   Both say, one sentence each: when a run stops early, the changes planned for later frames are not made, so give them again with new frame numbers; when a change is refused at frame N, the frames before it have run and the earlier changes stay (exit code 13, or 2 for a bad argument).
   12f takes the "USING:" text of the IP report's "Wording" word for word, plus D1-D3 in plain words. `README.md` `## Legal` (:195) gets its "README Legal, add:" sentence word for word. The brand name appears once in USING and once in README, lower case, as the IP report's
   "Name" says, and nowhere else you write. No word on dumping, decrypting or downloading a tag, no tool that does, no real character number. `STATUS.md`: one line, "works in the emulator on the Mac; PC run pending". No release note.
9. **Gate**, once, from `<WT>` with `LAZ_HOST=<WT>/build/libazhost.dylib`, output to a log. Always `/usr/local/bin/python3` (the default one has no pytest):
   - `nice -n 10 /usr/local/bin/python3 -m pytest -q -m "not slow" tests/python`: 0 failed. `python3 -I tools/docs_check.py`: all PASS.
   - under the lock, `LAZ_REQUIRE_EMULATOR=1 LAZ_CORE=<CORE> LAZ_CORE_OLD4=<OLD> nice -n 10 /usr/local/bin/python3 -m pytest -q -rs tests/python/test_p16_live_live.py tests/python/test_live_recipe_live.py tests/python/test_p15_open_frame_live.py`: 0 failed, 0 skipped in the
     p16 file.

## Hand-back
Full report to `/tmp/libazahar-py-p16-ql-report.md`: commits, gate lines word for word, every plant RED or SURVIVED, any frozen name that differed, what stays unproven (the PC has not run; an emulator run is never a hardware pass).
Hand over, as text for the main loop to wire: lines for `conftest.py`, `fast.txt`, `w7.txt`, `winlive.txt` or the workflows if needed; lines for `docs/map/`; tab-separated rows for `docs/storage/in-use.tsv` (path, owner, made, frees_when) for the
worktree, `runs/p16/ql` and the `/tmp` report. Reply in about 15 lines: verdict, gate lines, open items one line each, the report path.
