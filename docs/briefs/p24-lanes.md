# laz-2400: the build lanes of phase 24 (T1, T2, D)
**Goal:** the tools and the texts for release 1.7.0, which carries the ten core-side files of v1.6.0 over byte for byte and adds two new host zips.
Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Read `~/.claude/python-golden-rules.md` before Python, `~/.claude/shell-golden-rules.md` before shell.
**The plan is `docs/plans/phase-24.md` (rev 2); its text wins over this page.** Read its sections 2 and 3 and the parts your section names.

**Main session, before the lanes:** commit the plan and this page on main; one worktree per lane from main, `.claude/worktrees/p24-t1`, `p24-t2`, `p24-d`, branches of the same names, with `vendor` and `dl` linked as for other lanes.
The three touch no file in common and run side by side. Lane T is split in two because one agent would pass 100 calls. Merge order: T1, T2, D. All three are merged **before** the history rewrite of plan step 2.

**All lanes**
- `MAIN` = the main checkout, read-only for you except `MAIN/runs/p24/<lane>/` (git-ignored). Work in your worktree by absolute paths. Touch only the files your section lists. Commit there per step, exact paths, never `commit -a`; no push, no `git stash`, no agents.
- Sonnet, at most about 100 calls. Line numbers are of main 620f0476; go by the quoted text if they moved. If the code contradicts an anchor, stop and report.
- **Tests: each one is necessary, the set is minimal, from the quickest state.** Build the cases listed here, no others. No emulator, no core build, no PC, nothing from or to GitHub.
- Run only your own files: `PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs tests/python/<file>`. Never the whole suite.
- Each planted fault: seen RED for the expected reason, undone, green again. Quote both lines. If one SURVIVES, say so and make the check stronger, not the fault weaker. No planted fault stays in a commit.
- No home path, private word or other project's name in a tracked file or commit message. Never open the key headers under `dl/azahar-src/`; never print core bytes.
- Before the last commit: `python3 -I tools/docs_check.py` and `python3 -I tools/status_check.py --strict-handoff`, both rc 0. The status files, handoff, maps and `docs/storage/in-use.tsv` are main's; put what they need in your report.
- Report: `/tmp/libazahar-py-p24-<lane>-report.md` (`t1`, `t2`, `d`): commits, test lines word for word, each fault RED or SURVIVED, what stays unproven. Hand back in about 15 lines.

## T1: staging and checking a carried-over release (about 90 calls)
**Waits for:** nothing. **Files:** `tools/mkrelease.sh`, `tools/release_check.py`, `.github/workflows/host-bin.yml`. **Read:** plan sections 2, 3, 4 (last paragraph) and 6; v1.6.0's `MAIN/runs/release/v1.6.0/SOURCE.md` and `SHA256SUMS`.
**Rule:** plain mode and `--inherit v1.0.0` mode keep working unchanged, with their self-test cases: a later release with a new core needs them. `v1.6.0` is a second mode beside them ("carry mode").

1. **`mkrelease.sh --inherit v1.6.0 --out DIR --host-artifact-win DIR --host-artifact-mac DIR [--host-mac-local]`**, in a function of its own (`carry_release`), called where `:335` calls `win_release`.
   - `:41-56` usage and arguments: `--win-artifact` is refused in carry mode, both host folders are required, `--host-mac-local` is refused elsewhere. The tag is the last part of `--out` and must be `v` + the version in `pyproject.toml`. Update the head comment `:13-24`.
   - `:33` holds the pinned v1.0.0 sums. Add `V1_6_0_SHA256SUMS=fa67c53cd168f7436797b33f20c6a4eb8705255f83a63c31e12783e173e0b6ce` beside it.
   - `:103` ("supports v1.0.0 only") stays the refusal of any third tag. `:142`: the tag v1.6.0 must be in the clone.
   - Refuse unless `git diff --quiet v1.6.0 HEAD -- core NOTICES.md <the lines of tools/build-files.txt> ':!.github/workflows/test-linux.yml'` is rc 0.
   - Fetch `SHA256SUMS` from v1.6.0's page (`LAZ_INHERIT_BASE` replaces it, as `:138`), compare it with the pin, then `SOURCE.md` and the ten files of plan section 2, each against its one line (`:146-153` shows how). Copy, never zip again.
   - Host zips: through the same function as today.
2. **SOURCE.md in carry mode.** These lines of the old writer are wrong here and must not be reached: `:143` (picks the new tag as the test app's source), `:238` ("The macOS core is new in this release"), `:246` (`$INHERIT` and `$APP_SRC_TAG` in the test app's sentence), `:250` ("written for this release's macOS core").
   - Both cores: "The same bytes as release v1.6.0 (inherited, not rebuilt)." Source: `libazahar-py-core-build-v1.6.0.tar.gz` with the Azahar, OpenSSL and system-archive files, for Windows also the mingw one.
   - The test app's section is copied from v1.6.0's SOURCE.md: "The same bytes as release v1.0.0 (inherited, not rebuilt). Source: the `testapp/` folder of this repository at the tag v1.0.0."
   - Notices: both files are release v1.6.0's.
   - `:256` writes "Built by the `host-bin` workflow and attested there." for each host zip. With `--host-mac-local` the Mac zip gets instead: "Built on the maintainer's Mac with the steps of the `host-bin` workflow; it has no attestation."
3. **`release_check.py`, carry mode** when `--inherit v1.6.0`. Every place that assumes a new core or v1.0.0:
   - `:902` `INHERIT_TAG` and the guard in `main` at `:2023`: accept v1.6.0 too. `:2035` (and `:90-97`) `BUILD_TAG`: v1.6.0 in carry mode. `:930`, `:942` asset names: the build archive is `...-v1.6.0.tar.gz`. Fourteen files.
   - `:949`, `:967` (v1.0.0's sums and the four files): a new `carry_findings` instead. The digest of v1.6.0's sums, the ten names, each with its line and its bytes; both host zips present; `LAZPY_REV` in `core/PIN` equals `RELEASE_REV` (`:78`); step 1's source diff is empty.
   - `:991` `new_core_findings` is not used: here the core must be the old one.
   - `:1020-1030` (SOURCE.md must say "new in this release"): in carry mode it must hold the v1.6.0 sentence twice, the test app's v1.0.0 sentence word for word, and nowhere "new in this release".
   - `:1141-1156` (build archive compared with HEAD): compare with `git archive` of the tag v1.6.0.
   - `:1227-1240` (`REL_TAG_PREV` against the inherit tag): it takes the tag as an argument already. Read it; it should need no change.
   - `:1243-1330` (the run itself): gate_f2, the key-blob check (`:285`, the only reader of `build-core`), the OpenSSL keg and the notices rebuild give way to the hash. They print **one PASS line** that says so, never SKIP, since `--pre-push` fails a SKIP. The string checks 3, 4, 5 and 16 of the macOS core still run, from the staged zip (`prepare_binary`, `:1577`).
     `--gate-f2` is not asked for, and `--plant-red` is refused in carry mode.
   - `:915` in `WIN_PIECES`: "No Windows speed figures." becomes "No Windows speed figures except the cost of pictures." STATUS.md and the notes get it from lane D.
   - When SOURCE.md says "has no attestation", the release notes must say it too.
4. **`--self-test`** (`:1813-1902` has the stand-ins): one good carry stand-in is PASS, and each of these is RED for its own reason:
   (a) v1.6.0's sums file with one byte changed; (b) a core zip with one byte changed; (c) a file missing, and one too many; (d) the build archive named v1.7.0; (e) `LAZPY_REV=6`;
   (f) the test app's source tag v1.7.0; (g) "new in this release" left in; (h) a changed file under `core/` in a temporary git repo; (i) a host zip missing; (j) "no attestation" in SOURCE.md but not in the notes.
5. **One dry run of both tools, offline.** `git clone --no-local MAIN MAIN/runs/p24/t1/clone`, version set to 1.7.0 and committed there, your two tools copied in, `LAZ_INHERIT_BASE=file://MAIN/runs/release/v1.6.0`, v1.6.0's host zips renamed to 1.7.0 as stand-ins.
   Stage, then check. Expected FAILs, no others: the host zips (their commit is older than changes in `host/`, which proves that an old host zip is refused), the fetch pins, and the wording checks of the notes, README and STATUS that lane D cures. Name any other. Delete the folder (over 400 MB) after quoting the lines.
6. **`host-bin.yml` `:157-190`:** `attest-win` needs `[build-win]`, `attest-mac` needs `[build-mac]`; rewrite the comment "last, and only when both builds passed". Reason: a missing Mac runner must not cost the Windows zip its attestation. Check that the file parses as YAML and that each job reads only outputs of the job it needs.
**Done when:** `python3 -I tools/release_check.py --self-test` passes with the old cases and the new ones, `sh -n tools/mkrelease.sh` is clean, step 5's list is exact.

## T2: a clone check that cannot be green with nothing tested (about 60 calls)
**Waits for:** nothing (phase 23, which changed `clone_check.sh`, is on main). **Files:** `tools/clone_check.sh`, `tools/skips_check.py`, `tests/data/allowed-skips/w7.txt`, `mac.txt` (new, same folder), `fast.txt`, `tests/python/test_clone_check.py`. **Read:** plan section 6.

1. **`--fixture` on every system.** Today `:242` copies it only inside the `if [ "$WIN" -eq 1 ]` of `:240`; on the Mac it is dropped without a word. Move the copy out of that block, before pytest.
   Also refuse (exit 2) a fixture whose `fixture.json` has another `platform` than this system (`win32`, `darwin`, `linux`; no field means `darwin`): with the wrong one `tests/python/test_release_fixture.py` takes its "refused" branch and passes without loading a state.
2. **`--tests FILE`**, repeatable: only `tests/python/<name>.py`, checked like `--deselect` (`:65-68`). pytest then gets these files instead of `tests/python`. With `--tests` a junit file is written on the Mac too, and there is no `--lf` second run.
3. **`skips_check.py --must-run FILE`**, repeatable: replaces `MUST_RUN` (`:25`) for that call. Each named file needs a passed test, and `test_release_fixture.py`, when named, no skipped one. New list `mac`. With `--tests`, clone_check runs it on both systems (`--list w7` or `mac`, one `--must-run` per file). Without `--tests` nothing changes: list `w7`, on Windows only.
4. **`--until quickstart`**, also with `--no-build`: stops after quickstart; no fixture, apps or pytest. `:75-76` refuse it today.
5. **Test inputs of the new phases.** `--p16-apps` also copies `testapp-tone.3dsx` (`P16_FILES` at `:97`, the text at `:25-28`, "eight" becomes nine): without it the sound test of `tests/python/test_p20_live.py` **fails** in a clone, because `LAZ_REQUIRE_EMULATOR=1` turns its skip into a failure.
   The `pytest-install` step (`:252`) also installs `capstone>=5` (the `disasm` extra of `pyproject.toml`), else phase 22's tests skip.
6. **Skip lists.** Read the skip reasons in the test files of phases 20 to 23. `fast.txt` has them. `w7.txt` gets a line for those that can happen in a PC clone run: no `arm-none-eabi-` tools, no ffmpeg, the macOS-only branches. Remove its tone-app line (`:13-15`), now copied. `mac.txt` holds only what the six files of plan section 6 may skip on the Mac. Anchor each pattern with `^`; never a file-wide `.*`.
7. **Tests.** By `dry_run` in `test_clone_check.py`: the fixture copied on this system on both routes; `--tests` with a bad name refused; `--tests` leads to the files, the junit file and `--must-run`; `--until quickstart` with `--no-build` has no pytest step. By `real_run`: a fixture of another system refused. Change the eight-file test to nine. In `skips_check.py --self-test`: a named file missing; a named file with only a skip; the fixture passed once and skipped once; all good.
   A test that uses the Windows route gets `@need_pc_venv` and its line in `fast.txt`.
**Faults:** the fixture copy back inside the Windows block; the platform check removed; `--must-run` parsed but ignored; `testapp-tone.3dsx` left out of the list.
**Done when:** `test_clone_check.py` and `skips_check.py --self-test` pass, `sh -n tools/clone_check.sh` is clean. Unproven until plan step 9: a real clone run on either machine.

## D: version and texts (about 80 calls)
**Waits for:** nothing for steps 1 to 3; **phase 21 on main** for steps 4 and 5, which edit the same lines as its branch. If it is not there when step 3 is done, commit, hand back as "D, first half", and main sends the second half later.
**Files:** `pyproject.toml`, `python/libazahar/__init__.py`, `README.md`, `STATUS.md`, `docs/USING.md`, `docs/release-notes/v1.7.0.md`.
**Not yours:** `tools/fetch.sh` (its tag moves only in plan step 7: `main` is what README installs from), `docs/CI.md` and `examples/ci/` (they wait for the tag), `tools/release_check.py` (T1).
**Read:** plan sections 4 and 5, `docs/release-notes/v1.6.0.md`, `docs/research/legal-phase-23-26.md` section 6, and in `tools/release_check.py` `WIN_PIECES` (`:913`) and the functions `windows_wording_findings` (`:1180`) and `notes_wording_findings` (`:848`).

1. `pyproject.toml:7` and `python/libazahar/__init__.py:18`: 1.7.0. Nothing else in `python/`.
2. `README.md` `:10`, `:13`, `:26`: v1.6.0 stays "the latest published release"; 1.7.0 is "in preparation", with one sentence on what it adds. Keep "proven on one PC", "A GPU driver with Vulkan is required" and "macOS 15 or later".
3. `docs/release-notes/v1.7.0.md`: the title loses "(not yet released)". Keep the drafted text on callbacks, freeze, recording and files. Add the debugger (USING 12k, 12l), then the sections v1.6.0's notes have: Upgrading, Licence credits, Windows, macOS, Assets, Licence and source, Homebrew only, Install.
   - Assets: ten files are v1.6.0's, byte for byte, the core included; new are the two host zips, `SOURCE.md` and `SHA256SUMS`. Upgrading: same core, same ABI, v1.6.0's states load; the way back is `git checkout v1.6.0 && sh tools/fetch.sh --host --force`.
   - Every sentence of `WIN_PIECES`, with the speed one as "No Windows speed figures except the cost of pictures."; and "macOS 15 or later".
   - A button is a "button", never a "key" (check 15 refuses it outside "no keys", "no console keys", "key data"). No "fps", no "<number>x", no "bundles", no "ripped". Files: "written from public format descriptions", never "clean room"; the refusal is "`<file>` is encrypted. libazahar runs unencrypted homebrew only."; capstone and ffmpeg are the user's own, never shipped.
   - "Tested" says only what the phase notes and STATUS prove. Leave the line `<!-- step 7: suite results -->` where main adds the two full runs.
4. After merging main with phase 21: `STATUS.md` `:3` ("1.7.0 in preparation"), `:12` heading becomes "New in 1.7.0", `:277` and every other "On `main`", the Windows section gets the speed sentence. A known fault stays listed for v1.6.0 and earlier.
5. `docs/USING.md` `:20-25` and every "not released yet" (`:474`, `:1428`, `:1645-1678` and the headings of 12h to 12n): "new in 1.7.0". "On `main`; v1.6.0 ..." (`:306`, `:1482`) becomes "from 1.7.0; v1.6.0 ...". The notes get rewind (12n) in one paragraph: what it does, its cost as phase 21 measured it, that its files stay in the work folder.
**Checks:** the two greps of plan section 4 (paste what is left and why); the two wording functions called on your texts from a short script outside the tree, with the new speed sentence put into `WIN_PIECES` there if T1 is not merged yet; docs_check. No new test file.
**Faults, each RED then undone:** one "not released yet" left in USING.md (the grep finds it); "key" for a button in the notes (`notes_wording_findings`); one Windows sentence removed from STATUS.md (`windows_wording_findings`).
