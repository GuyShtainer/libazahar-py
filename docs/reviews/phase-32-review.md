# Review of docs/plans/phase-32.md, Rev 0 (8bc84f25), 2026-12-26

Read-only review: no build, emulator, test, push or commit. "Line n" means a line of the plan.

**Verdict: GO WITH CHANGES.** No blocker. 7 SHOULD, 7 NIT. The route, the version, the order and the two owner's words are sound.

## SHOULD

1. **Line 73 (step 1): the host library is not rebuilt.** `gates-mac.sh:25` loads `build/libazhost.dylib` of the main folder. That file is
   from 04:03 today, with the list that ends at lazpy.7. `make test-host` (`Makefile:79`) builds only the `test-*` programs, not the
   library, so every emulator gate on lazpy.8 would end in "core version ... refused".
   Change: step 1 runs `make check && make && make test-version && make test-host && make build/mic-gate` in the main folder after the edit of `host/pins.h`.
2. **Lines 39-45: a place is missing.** `docs/USING.md:2014` (row `LAZ_ANY_CORE`) says "`2126.2-lazpy.1` to `2126.2-lazpy.7`; this
   release's is `lazpy.7`". Change: add `:2014` to the USING.md row of section 3.
3. **Line 93: "Loading a state is not faster" is not what the log says.** Level 1, large scene: raw load 0.781 to 0.696 s (spread 0.074), file
   load 0.809 to 0.725 s (spread 0.072). Both gains are just over the spread, and the swapped run calls both SLOWER (`s1.log:8-9, 38-39`).
   In the test app the difference is inside the spread. Change: "Loading changed little: 0.73 s instead of 0.81 s in the large
   scene, no clear difference in the test app." The save times and the sizes (0.652/0.323, 0.474/0.205, 1.091, 1.068) are right.
4. **Lines 60, 61, 109, 112: the same state tests run twice on the same files.** (The owner's rule: drop a check that a later one contains.)
   - PC: the first look and the fresh install's full suite use the same DLL and host. `test_raw_state_live.py` alone took 179 s of a Mac
     suite (`runs/p24/mac.xml`), the five state files together about 320 s.
     Change: the first look = `p11_e2e.py`, `mkfixture.py`, `test_release_fixture.py` (v1.8.0 and v1.9.0) and `test_state.py`. The other four
     state files run in the full suite only.
   - Mac: the fresh clone runs three state files that `gates-mac.sh` has just passed on the same core; only the host build differs.
     Change (line 62): `--tests` = `test_release_fixture.py` and `test_state.py`.
5. **Line 81 (step 9): one commit is audited by nobody.** Step 2 audits `v1.9.0..C`, step 9 `P1..P2`. `NOTICES.md` comes between C and P1,
   and it is the licence file (40 patch sums). Change: step 9 audits `C..P2`; and before the push word `tools/pushcheck.py` runs on P1.
6. **Line 45: the storage list frees files that this release needs.** `docs/storage/in-use.tsv:67,75,76,78` frees `runs/p25`, `runs/p29`,
   `runs/p30`, `runs/p31` at events that have happened; lines 42-43 (`runs/p16`) also name a closed phase. Still needed: the old cores in
   `runs/p16/core-lazpy4`, `runs/p25/core-lazpy5`, `runs/p30/core-lazpy6`; `runs/p16/bin/needles.txt`; `runs/p30/states/s1.log`; the scripts and
   apps of `runs/p31`; `D:/lazpy/p29/fixture-v1.8.0` on the PC. The Mac disk is 96 % full (39 GB free), so a clean-up is likely.
   Change: in step 0b, before any clean-up, give these paths the freeing event "1.10.0 is public".
7. **Line 59: the rename list is not complete.** Also with p31 in them: `send-pc.sh:11-15` (`/d/lazpy/p31`, job `p31-clone`), `test-dry.sh:7,12,33,65`
   and `lib.sh` (`P31_ROOT`, `HERE31`), `gates-mac.sh` (`HERE31`, lock `p31-gates`), `clone-mac.sh` (lock `p31-clone`), the messages in `push.sh:12` and `publish.sh:12`.
   Left in `send-pc.sh`, the new payload replaces the old release's on the PC while `clone-pc.sh` looks in p32. The grep of line 65 would
   show it. Change: add these files to the row, and rename `P31_ROOT` and `HERE31` in all files at once or in none.

## NIT

8. Lines 60, 61: "section 5" should be "section 7"; section 5 is the order. Name the test files in the rows.
9. Line 71: step 0a is done (item 3200, 14:42, 6 files with equal sums). Mark it. In line 60 say that `pc/job.sh:20` keeps its
   hard path for v1.8.0 and gets a second copy line for `/d/lazpy/p32/fixture-v1.9.0`.
10. Line 75: say that `rel32` needs its own `dl/azahar-src/build-src` (the other `dl` folders are links); `pre.sh:25` and `gates-mac.sh` read it.
11. Line 79: name the text gate of `phase-31.md:39` with the new values: `v1.10.0.md`, and `1\.9\.0|lazpy\.7` for the old numbers.
12. Line 108: `test_state_cores_live.py:90` writes to `runs/p30/s3` unless `LAZ_P30_RUN` is set. Set it to `runs/p32/s3` in `gates-mac.sh`,
    or the old evidence is overwritten.
13. Line 109: name the test that proves "memory does not grow": `test_raw_cycles_do_not_leak` in `test_raw_state_live.py` (100 cycles, under 20 MiB).
    It must be a pass, not a skip, on both systems.
14. Line 131: the publish word also covers the later P3 push to `main` and deleting the branch on GitHub (`push.sh:10,47`). Say so to Guy.

## Checked and right
- **Anchors.** All file:line anchors of sections 1 to 4 that I opened are right. Not opened: the sums in `fetch.sh:68,74,76,77`.
- **Branch.** 2 commits, 6 files, as the plan says; level 1; `DropState` on the early returns; no kept-buffer code. No patch on main
  touches `savestate.cpp` or `zstd_compression.cpp` (line 19 is right). The trial merge is clean.
- **Findings 5 to 8 and 18.** Their states match the as-built review and the second legal look (0037 SHIPPABLE, texts S1 to S3 taken over in line 98).
- **w7.txt.** The line is really missing, and the wording in the plan matches the test's skip message.
- **"1.10.0" and "lazpy.8".** No sort, pattern, workflow, golden file or test found that breaks. `release_check.py` takes the number from
  `RELEASE_REV` and `core/PIN`; `fetch_fallback.sh` puts in its own tags; `gate_f2.py` reads the pin and refuses a core with `LAZPY_FAULT`.
- **Old core in the wrong slot.** The plan's fix of `send-pc.sh:8` is needed and right: v1.8.0's Windows zip is there, and `runs/p30/core-lazpy6` has no DLL.
- **Old ok-files and words.** "Copy scripts only" is needed: `runs/p31` holds `word-push`, `word-publish` and all the `.ok` files.
- **Fixture on the PC.** `job.sh` does delete `C:/lazpy/w/p31`; the copy was made first, and the new job folder is p32.
- **Unchanged since v1.9.0.** `host`, `python`, `testapp`, `tests`, `tools`: no difference on main, so what the plan carries may be carried.
- **Tests.** One full suite (PC), none on the Mac: right. No needed test is missing. S4 cannot run on a release core; carrying it is honest.
- **Owner's word.** Nothing is pushed or published without it: `push.sh` and `publish.sh` refuse without the word files, and the plan writes each only after Guy gave it.

## Not checked
- Folders on the PC (only the records say what is there), and GitHub's side.
- `git merge-tree --write-tree` was used for the trial merge. It changes no branch, index or file, but can leave unreferenced objects in the object store.
