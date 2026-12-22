# Lane reh: the rehearsal build of phase 16 step B (part 1, steps 1 to 5)

**Verdict: PASS, B1 to B5 all green.** The combined patch set 0000-0023 + 0025 compiles and runs as lazpy.5. The lazpy.4 state was
accepted, so there is no stop for Guy. Mac emulator runs only. **The wireless calls were not run here**: that is W5b, on this core.

`<MAIN>` = the main checkout, `<REH>` = `<MAIN>/runs/p16/reh`, `<OUT>` = `<MAIN>/runs/p16/stepb`.

**Core for W5a and W5b:** `<REH>/azahar_lazpy_libretro.dylib`, LTO off, 21 lazpy_ names, version text `-lazpy.5`
sha256 `70d118f84c22d2e3679770f97bc64e5a0ad1f6a09358091d4194c22d40e538f7`

## Commits (branch p16-reh, base 20fdd3c, not merged, not pushed)
- `69f3947` core/patches/0023: the ready version for on top of 0022 (sha256 7a9088fc...964ff0)
- `cb1d311` export lists 12 to 21, the 0023 row in core/README.md, and the line that there is no 0024

## The table
| # | Result | Lines |
|---|---|---|
| B1 | PASS | two clean unpacks, each "applied 25": 0 rejects, 0 fuzz, no offset. The build's own unpack: "applied 25 patches, 0 rejects" |
| B2 | PASS | "PASS keyblob all f1 checks hold"; "PASS symbols.ours the 25 retro_* names plus the 21 lazpy_* names"; "PASS symbols.stock exactly the 25 retro_* names"; "gate_f2: 0 FAIL, gate_c.failed 0" |
| B3 | PASS | "20 passed, 23 warnings in 94.69s", 0 skipped |
| B4 | PASS | "4 passed, 6 warnings in 50.74s" (S3 = the lazpy.4 state) |
| B5 | PASS | "E2E golden: equal to tests/data/p13-golden.json (8 entries)"; "E2E: 31/32 PASS, 1 SKIP, 0 FAIL" (the skip is 18 bp_it, as before) |

Each gate ran once. Logs: `<REH>/logs/` (build, b2 to b5, gates); patch logs: `<OUT>/try1.log`, `try2.log`.

## Patches
- 0023: I re-made no hunk; the ready file went on as it was. With the sections of `citra_libretro/CMakeLists.txt` and
  `libretro.osx.def` taken out of the merged and the new version, `diff` prints nothing (705 lines each).
- 0025 went on top unchanged.
- The "Modified by" line of `citra_libretro.cpp`, which the brief expected to clash, does not: 0023 does not touch that file.

## Build
16:36:58 to 17:04:15 (27 min), exit 0, 3 jobs instead of the default 4 because swap was nearly full. No compiler error, and no
warning line in the log for the lazpy_ files or nwm_uds. build.inputs: 25 patches, `clean=yes`; its `head` is main's commit at that
moment (eb4b9a1), because `<REH>` lies inside the main checkout. The patches really built are `<REH>/core/patches`: the branch's, with lazpy.5 in 0005.

## Export lists
- The nine names are in gate_f2.py, release_check.py and core-win64.yml. All three equal the patched `libretro.osx.def` (compared by script: 21, no difference).
- `release_check.py --self-test`: "66 of 66 cases passed". Besides `EXPORT_EXTRA`, three lines in the self-test changed; one was needed: its planted
  fault replaces the text `-eq 12 ]`, which would have found nothing and planted nothing.
- core/README.md already had the rows for 0021, 0022 and 0025; only 0023 was missing. Its text is W2's plus the second fix round (who left, spectators, refused sizes).
- The brief's grep finds no other list. `docs_check.py`: no FAIL.

## Extra: NOTICES preview (step 10)
`tools/mknotices.py` on this build: exit 0, **no stop on an unknown file, so no new `SRC_NOTICES` row is needed**. The change is the patch list, the
"Modified by" sentence and seven new file names. Cosmetic: the group label still says "lazpy_debug.h/.cpp, patch 0020" (tools/mknotices.py:93).
Preview: `<REH>/logs/NOTICES.preview.md`; `NOTICES.md` itself is unchanged.

## Not proven
- **`lazpy_net_*` in this core: exported, never called.** Nor did a camera, NFC and wireless run happen in one session.
- LTO: this build has it off, the real one has it on.
- Windows: `build-core-win64.sh` was only syntax-checked, the workflow edit was not run or parsed by a YAML tool.
- The full suite and the fast suite were not run.
- Real hardware: nothing.

## Things to know
- B3 to B5 ran with a small start-up file (`<REH>/nopopup/sitecustomize.py`, through PYTHONPATH) that ends a crashing Python process without the
  macOS dialog. Nothing crashed. The plain commands were not run without it.
- The machine was very busy (load 90 at the start, about 300 during B5); the gates passed all the same.

## Left for main
- Merge. From then until step 10, gate_f2 symbols fails on the lazpy.4 core and release_check on the v1.5.0 folder, as the brief says.
- Step 6: `tests/test_version.c` already expects lazpy.5, nothing to add there. The README lines that name lazpy.3 and lazpy.4 are still to do.
- Small, old: patch 0000's notice in `environment.cpp` still says "appends -lazpy.3" (0000-lazpy-notices.patch:27).
- Storage rows for the worktree, `<REH>` and `<OUT>` exist; this report file needs one if it stays in /tmp.
- `<REH>` is 1.2 GB and stays until step B is green. My scratch trees in `<OUT>` are deleted. The Mac lock is released, nothing of mine is running.
