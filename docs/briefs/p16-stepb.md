# laz-1600: step B, the one core rebuild of phase 16 (runbook; the main loop owns it, one sonnet lane `p16-reh` does part 1)

Standing rules: `docs/map/rules.md` first. Commands: `docs/map/runners.md`. Plan: `docs/plans/phase-16-a.md` section 7 "Step B" (line 347), `docs/plans/phase-16-b.md` section 7 (line 387). Rulings: `docs/briefs/p16-rev.md` (they win). Item: `docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md`.
`<MAIN>` = the main checkout. `<OUT>` = `<MAIN>/runs/p16/stepb`. `<REH>` = `<MAIN>/runs/p16/reh`, the rehearsal tree. `<OLD4>` = `<MAIN>/runs/p16/core-lazpy4`. Each step says who: **[main]** or **[lane]**. Lines move: grep each name first.

**Fill in before dispatch**
| Open question | Report that answers it | What changes |
|---|---|---|
| Which hunks of 0023 clash, and is 0023 merged or cut? | W2's | **Answered 2026-12-22: not cut; against 0021 three hunks clash (`CMakeLists.txt` hunk 2, both of `libretro.osx.def`); against 0022 the same two files. 0023 came in with branch `p16-w2` (tip e4c0d0a, `docs/reviews/p16-fix2-report.md`), merged right before part 1. The version that applies on 0022 is ready: `runs/p16/fix/0023-lazpy-net.on-0022.patch`.** Whole 0023 cut: the export count is **17**, not 21 (drop the four `lazpy_net_*`) and W5, W6 and the N rows go. Only piece 7 cut: 21 stays, N4 goes |
| Did 0025 apply on 0022, or was it re-made? | C2's step 5 | Re-made already: step 2 only checks it |
| New source files of 0021-0023, 0025 and their licence row | C1, C2, SD, W2 | One row each in `SRC_NOTICES` of `tools/mknotices.py` (step 7), else it stops on the unknown file |
| Is an old state still accepted? | SD's S3, C2's old-state check | Refused: stop here, before any build, for Guy |
| Does `tests/test_version.c` know lazpy.5? | `docs/reviews/p16-h-report.md` | If not: step 6 adds it |

**Order.** Merge W2, then part 1 at once. Between those two merges the patch series on main does **not** apply (0023 was written against a tree without 0021/0022), so nobody builds a core from main in that gap. Then W5a, W5b on the rehearsal core. Then part 2.

## Part 1. The rehearsal (after C2, SD, W2, W3, hf, P are merged; before W5a)
Lane: opus (sonnet once the client is reloaded), worktree `.claude/worktrees/p16-reh`, branch `p16-reh` from the base commit named in your dispatch. It owns `core/patches/0023*`, `0025*` (context only) and the export lists of step 3; nothing else. Commit exact paths, identity `Guy Shtainer <293649481+GuyShtainer@users.noreply.github.com>`,
trailer `Co-Authored-By: <model> <noreply@anthropic.com>`. No push, no merge, no agents, no `git stash`. Mac lock: `sh tools/maclock.sh wait reh 7200` / `release reh`. Disk: stop below 20 GB free before the build, below 8 GB at any time.

1. **[lane] The tree.** `<REH>` gets its own `core/`, `tools/`, `tests/gate_f2.py`, `tests/gate_c.py` (copied from the worktree) and `dl/azahar-src/src-nokeys.tar.xz` (`cp -c`). It is a **fresh** tree, not one of the two dev trees: about 27 minutes of machine time, and it runs the same script path as the real build.
2. **[lane] Put 0023 on top of 0022.** It is already re-made: copy `<MAIN>/runs/p16/fix/0023-lazpy-net.on-0022.patch` over `core/patches/0023-lazpy-net.patch`, then check it with the proofs below (re-make hunks only if one fails). The combined tree has never been compiled: that is this lane's main job. Unpack the tarball with `tools/untar_checked.py` in a scratch folder of `<OUT>`, apply 0000-0022 in name order with `patch -p1 --fuzz 0`, then try 0023.
   - Expected clashes, and only these: `src/citra_libretro/CMakeLists.txt` (:17-18, the new file names after `lazpy_debug.h`), `src/citra_libretro/libretro.osx.def` (:29-40, the names after `_lazpy_watch`, and the comment in line 3 that counts them), and the dated "Modified by" line at the top of `citra_libretro.cpp`.
   - For those hunks: keep what 0021 and 0022 put there, add 0023's lines **after** them (camera, nfc, net: patch order). One "Modified by" line stays, with the newest date. Then take the hunk again with `diff -u` from the tree before and after. Every other hunk of 0023 stays byte for byte the same.
   - **Proof:** strip the two or three re-made hunks from the old and the new patch; the rest is identical (`diff` prints nothing). A clash in any other file: stop and report, that is a real conflict between lanes.
   - Then 0025 on top, fuzz 0. It shares no file with 0023; if it fails, only its context lines may change, same proof.
   - Final: a **second** clean unpack takes 0000-0025 with 0 rejects and 0 fuzz. There is no 0024, on purpose; `core/README.md` says so.
3. **[lane, merged only by the main loop] Export lists, 12 to 21, in one commit.** The nine names: `lazpy_camera_frame lazpy_nfc_place lazpy_nfc_remove lazpy_nfc_state lazpy_nfc_read lazpy_net_enable lazpy_net_take lazpy_net_put lazpy_net_state`.
   | Place | Edit |
   |---|---|
   | `tests/gate_f2.py` `LAZPY_EXTRA` (:255-257) | nine names, each with `_` in front |
   | `tools/release_check.py` `EXPORT_EXTRA` (:70-74) | the same nine with `_`; the comment "the twelve lazpy_ exports" becomes twenty-one |
   | `.github/workflows/core-win64.yml` load test (:280) | nine names without `_` |
   | `tools/build-core-win64.sh` (:182) | `-eq 12` and the number in its error text |
   | `core/README.md` patch table | rows 0021, 0022, 0023, 0025: what each adds, its exports |
   | `docs/map/runners.md` "Our Windows core ... exports" (:141) | one clause: "the phase 16 core adds ..." |
   | `libretro.osx.def` line 3 | inside the patches: done in step 2 |
   `grep -rn "twelve\|12 lazpy\|lazpy_watch" tests tools core .github docs/map` finds no other list; a hit that is one goes in the same commit and in the report. Tools that ran with `--extra-names` drop that option from now on.
   **Known effect:** from this merge to step 10, `gate_f2` symbols fails on the lazpy.4 core in `<MAIN>/build-core`, and `release_check.py` fails on the published v1.5.0 folder. Both are right. Do not "fix" them.
4. **[lane] Build, as lazpy.5, in `<REH>` only.** In `<REH>/core`: `LAZPY_REV=5` in `PIN` and `PIN-nokeys`, `-lazpy.5` in `0005-lazpy-version.patch` (:9). The worktree keeps 4. Reason: the host, the tests and the old-state gate then meet the real version text before the freeze.
   `LAZ_ROOT=<REH> LAZ_CORE_PIN=<REH>/core/PIN-nokeys LAZ_CORE_PATCHES=<REH>/core/patches LAZ_CORE_LTO=OFF nice -n 10 sh <REH>/tools/build-core.sh --build` (under the lock, in the background). Copy the dylib to `<REH>/azahar_lazpy_libretro.dylib`; that path is `<CORE>` for W5a and W5b.
5. **[lane] What the rehearsal must prove.** Python tests run from the worktree: `make && make build/mic-gate` there, then link the test apps of `<MAIN>/build` (`testapp*.3dsx`, `testapp*.elf`) and of `<MAIN>/runs/p16/sd2/app` into its `build/`. The freeze waits for every row. All under the Mac lock, `LAZ_REQUIRE_EMULATOR=1 LAZ_CORE=<CORE> LAZ_CORE_OLD4=<OLD4>/azahar_lazpy_libretro.dylib`.
   | # | Behaviour | Input | Tool, pass line |
   |---|---|---|---|
   | B1 | four patches live in one tree | second clean unpack | 0 rejects, 0 fuzz |
   | B2 | no key data, exactly 21 names | `<CORE>` | `python3 -I <REH>/tests/gate_f2.py --only keyblob,symbols --ours <CORE> --stock <MAIN>/dl/azahar/azahar_libretro.dylib --build-dir <REH>/build-core --src-root <MAIN>/dl/azahar-src/unpacked/azahar-unified-source-2126.2 --tree <REH>/dl/azahar-src/build-src/azahar-unified-source-2126.2`: both PASS, "the 25 retro_* names plus the 21 lazpy_* names" |
   | B3 | camera and NFC still work with the net patch in the core | lanes C1, C2 and P's own files | `pytest -q -rs tests/python/test_p16_camera_live.py tests/python/test_p16_nfc_live.py`: all passed, 0 skipped |
   | B4 | a lazpy.4 state loads, and the rebase works beside the net patch | SD's file | `test_p16_state_paths_live.py`: `4 passed` (S3 is the old-state row) |
   | B5 | nothing old moved | phase 13 e2e | `tests/p11_e2e.py --phase 13 --core <CORE>`: "E2E golden: equal", "31/32 PASS, 1 SKIP, 0 FAIL" |
   Not repeated here: reds of C1, C2, SD, W2 (each seen in its lane), wireless rows (W5b runs them on this very core). No new plant: the code is the lanes' code, only context lines moved.
   Report `/tmp/libazahar-py-p16-reh-report.md`: which hunks were re-made, the empty diff, the table's lines word for word, sha256 of `<CORE>`. Reply in about 15 lines.
   **[main]** merges the lane, fast suite once, files the report, gives W5a and W5b the path `<CORE>`. `<REH>` stays until step B is green, then goes through ClearCache.

## Part 2. Freeze and build (all [main] unless marked)
**Start only when:** C1, SD, C2, W2, W3, hf, P, W5a, W5b are merged; W5b's live file is green twice on `<CORE>`; item 1660 is in (it is, 9284308); part 1's table is all PASS. L1, L4, QL and Linux do not hold it.

6. **Freeze, one commit.**
   - `core/PIN` (:8) and `core/PIN-nokeys` (:13): `LAZPY_REV=5`. `core/patches/0005-lazpy-version.patch` (:9): `-lazpy.5`. The build scripts stop when these three differ.
   - `core/README.md`: :10 still says `LAZPY_REV=3`; make it 5, and :23.
   - `tests/test_version.c` (:23): add `expect("2126.2-lazpy.5",0,1)` if H did not. `host/pins.h` (:10-12) already accepts 5.
   - `tools/release_check.py`: `RELEASE_REV` (:75) to `"5"`, `STAND_PIN` (:1792) and the stand-in texts of the self-test that name lazpy.3/lazpy.4 (:1887-1890, :1932-1934) moved up by one. Pass: `python3 -I tools/release_check.py --self-test` "66 of 66". One self-test case reads the repo's own `fetch.sh`: that file keeps lazpy.4.
   - **Not changed:** `tools/fetch.sh` (:30, :66, :72, :216). Its zip names and sha256 are the published v1.5.0; they move at a release. Also not: "core lazpy.4" in `docs/USING.md`, which means "from lazpy.4 on".
   - Fast suite green, `make check && make && make test-version && make test-host` exit 0. Commit **before** the build: `build-core/build.inputs` then says `clean=yes` and names this commit as `head`.
7. **`need_p16_core` from skip to failure, second commit** (`tests/python/p16live.py`). Its body calls `conftest._missing(core, "this core has no camera / NFC exports: it is older than lazpy.5", "p16_core")`: a failure under `LAZ_REQUIRE_EMULATOR=1`, a plain skip without it, as `lazpy3_core` does. Same for W5b's guard if it has its own.
   - `old4_core` stays apart: the test that shows the old core's refusal (T15) must not go through `need_p16_core`.
   - The CI live runners fetch the published lazpy.4 core. Their p16 tests skip earlier, because `camnfc_app`, `uds_app`, `sdopen_app` are not there. Look with `grep -n need_p16_core tests/python/*.py`: a test that asks for none of these three apps (T16 is a candidate) needs `p16_core` in `LAZ_OPTIONAL_INPUTS` of `macos-live.yml` (:52) and `test-windows-live.yml` (:80) and a line in `winlive.txt`.
   - Say in the item: until the next release, a fresh clone with the **published** core and self-built apps fails the p16 live files under `LAZ_REQUIRE_EMULATOR=1`. That is expected.
   - Pass: `LAZ_REQUIRE_EMULATOR=1 LAZ_CORE=<OLD4>/... pytest -q test_p16_nfc_live.py` now **fails** with that text; without the variable it skips.
8. **Keep the old cores.**
   - Mac: `shasum -a 256` of `<OLD4>/azahar_lazpy_libretro.dylib` = the one in `build-core/`. Not equal: stop, find out which is lazpy.4.
   - Windows, **before anything is built on the PC**: `LAZ_FETCH_OS=Windows LAZ_ROOT=<a new empty folder under <OUT>> sh tools/fetch.sh --lazpy-core` on the Mac unpacks the published, attested DLL (the script checks the zip's sha256). Copy the `.dll` to `<OLD4>/` and to the PC, `D:/lazpy/p16/core-lazpy4/`. `strings` shows `2126.2-lazpy.4`. Write its sha256 in the item.
   - Add the row in `docs/storage/in-use.tsv`: `<OLD4>` is freed when phase 16 is closed and the next release's state fixture exists.
9. **Warn, then build both.**
   - **Peer sessions, before the Mac build:** sessions that run emulator jobs through this repo's PC route, and those that use `<MAIN>/build-core`. The PC's `py` stamp follows the Mac's core, so their PC jobs answer "stamp mismatch" from the moment the new dylib is in place until a redeploy. One message: when it starts, how long (45 min), and that they can pin the old core with `LAZ_CORE=<OLD4>/...`.
   - **Mac:** lock, then in `<MAIN>` `nice -n 10 sh tools/build-core.sh --build` in the background (30-45 min), or `--detach` alone (the script reads its first argument only). Never from a worktree. No other build or emulator run beside it.
   - **PC [lane or main], at the same time:** new folder `D:/lazpy/p16/r5/tree` with `core/`, `tools/`, `dl/azahar-src/src-nokeys.tar.xz` of the freeze commit (tar over ssh, `runs/p8/bin/pc`; MSYS2 `bash -l`, never bash inline through PowerShell, never WSL).
     `LAZ_VARIANT=r5 LAZ_ROOT=/d/lazpy/p16/r5/tree sh tools/pc/devcore-win64.sh src`, then `configure`, then `build 4`. The script takes the PC lock **itself**: the job around it must not hold the lock, or it waits 45 minutes for itself. A phase 13 tree is also called `r5` and holds a lazpy.4 build: check the version text, not the folder name.
     Lines to see: "tarball sha256 ok", "applied N patches, 0 rejects" (N = number of files in `core/patches`), "configure done", "built ...". `-j4` is the load cap; if free RAM is below 4 GB use 2.
   - This DLL is a development build (no LTO, MSYS2's OpenSSL). It proves behaviour on Windows. It is not a release file; that one comes from `core-win64.yml`, which needs a push, so Guy's word.
10. **Identity, then `NOTICES.md`.** `build-core/build.exit` 0; `build.inputs`: `clean=yes`, `head` = the commit of step 7, 25 patch shas; `nm -gU build-core/azahar_lazpy_libretro.dylib | grep -c lazpy_` = 21; version text `2126.2-lazpy.5` on both files; sha256 of both in the item. The Windows file is not the same twice from the same source: never compare it with an earlier hash.
   `NOTICES.md` is made **after** the build, because `tools/mknotices.py` reads the link line and the dependency files (command in `docs/map/runners.md`). A stop on an unknown file = the missing `SRC_NOTICES` row. Read the diff: amiitool (MIT), bimg and the glslang C interface are still there. Third commit.

## Part 3. Gates, in this order; the first red one stops the rest
Mac first, under the lock, alone; logs in `<OUT>`. `CORE=<MAIN>/build-core/azahar_lazpy_libretro.dylib`; export `LAZ_REQUIRE_EMULATOR=1`, `LAZ_CORE_OLD4`, `LAZ_CORE_OLD=runs/p9/core-lazpy2/azahar_lazpy_libretro.dylib` (unset, its three tests end in errors), `LAZ_LIVE_DIR=<OUT>/live`.
| # | What | Command | Pass line |
|---|---|---|---|
| G1 | the file | `python3 -I tests/gate_f2.py --ours $CORE --stock dl/azahar/azahar_libretro.dylib` | "18 PASS 0 FAIL". The `r2 t_state` time needs a 1-minute load under 10: red only there = rerun once when quiet, and once on `<OLD4>` to compare |
| G2 | the old gate of the core API | `python3 -I tests/gate_c.py --core $CORE` | "gate_c: 28 passed, 0 failed" |
| G3 | **old states** | `pytest -q -rs tests/python/test_release_fixture.py` (v1.0.0, v1.4.0, v1.5.0: older cores up to lazpy.4), then `test_p16_state_paths_live.py` | "3 passed"; "4 passed". **Refused = stop for Guy** |
| G4 | golden runs | `pytest -q test_p11_golden.py test_p13_app_live.py`, then `tests/p11_e2e.py --phase 12`, `--phase 13` | passed; "E2E: 10/10 PASS"; "golden: equal", "31/32 PASS, 1 SKIP, 0 FAIL" |
| G5 | the new devices on the final file | `gate_p16_c.py --core $CORE --old-state ...`; `pytest -q -rs tests/python/test_p16_*_live.py` | "13 passed, 0 failed"; all passed, 0 skipped |
| G6 | everything | `nice -n 10 /usr/local/bin/python3 -m pytest -q -rs tests/python` in the background | 0 failed, 0 errors; skips read one by one |
PC, after G1-G5 are green, only from the clone's own folder:
| # | What | Pass line |
|---|---|---|
| W1 | `make check` (llvm-mingw first on PATH), then `make && make test-version && make test-host` with the plain gcc, at the freeze commit. First time on the PC since lane H merged | exit 0; "0 failed"; DLL exports = `host/libazhost.exports` |
| W2 | the DLL itself: `objdump -p <dll> \| grep -c lazpy_`; `strings <dll>` for the version text and for each of `KEY_STRINGS` (`tests/gate_f2_pe.py:36`). `gate_f2_pe.py` as a whole cannot run on it: it wants the `head=` and `image=` lines that only the CI build writes | 21; `2126.2-lazpy.5`; no key string |
| W3 | `gate_c.py`; `tests/p11_e2e.py --phase 13` | "28 passed, 0 failed"; "golden: equal", 31/32 |
| W4 | the p16 rows | lane E and lane W6 (`p16-e.md`, `p16-w6.md`), not here |
A state from the Mac is refused on the PC by design (size of `long`), so the PC's old-state rows use a state made there by the Windows lazpy.4 core.
**PC load.** Take `pc.lock` (`mkdir`, owner line, removed on EXIT). Before each emulator job: free RAM at least 2 GB + 0.9 GB per copy; free **commit** at least 6 GB (a full page file, not RAM, took the graphics driver down); `Win32_VideoController` Status `OK`; count the emulator copies of peers: two copies in all is the limit.
One pytest at a time, in slices by file, and the guard script `<MAIN>/runs/p14/pc15b/job4/guard.ps1`, its folder names replaced by ours and changed to also watch free commit (below 3 GB: end only our own python under our folder). Never restart a driver, never reboot, never end a process that is not ours.

**After green:** item Evidence, `docs/hours.tsv`, the status page, storage rows. Then dispatch E and W6 together. The PC's **shared** install stays on lazpy.4 until Guy says switch; then: tell peer sessions, back up core, host and STAMP, copy, a smoke run, tell them again.

## Stop conditions
- **For Guy:** a lazpy.3 or lazpy.4 state is refused (G3, B4). Do not add a converter, do not re-record the fixture. Give him: which state, the reason in `host.log`, which patch causes it (build without 0022, then without 0021).
- **For Guy:** anything that needs a push (`core-win64.yml`), a driver restart, or the switch of the shared install.
- **Back to a lane:** a clash outside the hunks of step 2; more or fewer than 21 names; key data found; the phase 13 golden differs on the same app file; an N or T row that was green on the rehearsal core is red on the final one.
- **Wait:** disk under 20 GB before a build; Mac lock held; PC below the start numbers.
- A golden file is never re-recorded to make a gate green. Only a changed test app allows it, and then the main loop does it with the final app.

## Rollback
Nothing is published, so it is local. (1) Copy `<OLD4>/azahar_lazpy_libretro.dylib` over `build-core/` with `cp`, then `mv` into place; check its sha256. (2) `git revert` the freeze and `need_p16_core` commits; the patches may stay on main, the rehearsal core still serves the lanes. The export lists stay at 21 with a note in the handoff, or go back
to 12 in the same revert when the phase is parked. (3) PC: delete nothing; the new tree is in its own folder and the shared install was never touched. (4) Tell the peer sessions that the Mac's core is lazpy.4 again. (5) If 0023 alone is at fault: cut it as `phase-16-b.md` section 3 says, 17 names, and start again at step 2.

**Sizing.** Each gate row is there for one thing no other row shows: the file itself, old API, old data, old behaviour, new behaviour, the rest. Plants are not repeated. The Windows half runs the gates that can differ by compiler or system, and leaves the p16 rows to E and W6. Machine time, as measured in phases 9 and 13: fresh Mac development build 27 min, full Mac build 30-45 min, full Mac suite 11 min, PC development build 13 min.
