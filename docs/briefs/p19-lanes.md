# laz-1900: the first four lanes of phase 19 (D, B, W, P)
Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. **The plan is `docs/plans/phase-19.md` (Rev 1); its text wins over this page.** Item: laz-1900.
Read the plan's sections 2, 3 (shared parts and your own row), 4 and your line in section 6. Python: read `~/.claude/python-golden-rules.md` before you write any.

**All lanes**
- `MAIN` = the main checkout, read-only for you except your own folder under `MAIN/runs/p19/`. Lanes D, B, W edit only in their worktree `.claude/worktrees/p19-<lane>` (exists, branch `p19-<lane>`, `vendor` and
  `dl` linked) and touch only the files of their line. Commit there per step, exact paths, identity and trailer by rule 4. Never commit on main, never push, no agents of your own.
- Published Mac files (use these, never `MAIN/build-core` or `MAIN/build/libazhost.dylib`):
  core `MAIN/runs/p19/mac/v1.6.0/azahar_lazpy_libretro-2126.2-lazpy.5-macos-arm64/azahar_lazpy_libretro.dylib`,
  host `LAZ_HOST=MAIN/runs/p19/mac/v1.6.0/libazahar-py-host-1.6.0-macos-arm64/libazhost.dylib`. Print both sha256 at the start of a run (0451569ebd73, 20596f0bf419).
- Test apps: `MAIN/build/testapp.3dsx`, `testapp.elf`, `testapp-tone.3dsx`, by full path. `runs/`, `build/` and the zips are not in a worktree.
- A Mac boot: `sh tools/maclock.sh wait p19-<lane>` first, `trap 'sh tools/maclock.sh release p19-<lane>' EXIT` only after it returned 0, `nice -n 10`. Hold the lock for the boots only. One emulator at a time.
  The Mac is loaded and shared: no speed you see counts, and you stop no program that you did not start.
- A script that waits longer than a few minutes runs in the background; never poll with `sleep`. If the code contradicts the plan, stop and report.
- Every script's planted fault must be seen RED, and the same command without it green. Quote both lines.
- Delete work folders and copied SD folders when done; keep logs and JSON. No local path, no game name and no other project's name in a tracked file or commit message beyond what the plan has.
- Full report: `/tmp/libazahar-py-p19-<lane>-report.md` (commits, lines word for word, what stays unproven). Reply in about 15 lines with what your line's "Hands back" asks.

**D (docs, M4's two checks).** Do section 5 first and commit it: phase 20's first step waits for this merge, so hand nothing else in front of it. Then the two checks of M4 with the packs in `MAIN/runs/p19/cxi/`.
`quick.py` there runs from the main checkout; copy it into your own `MAIN/runs/p19/cxi/d/` and change paths there. The crash rule 5 of rules.md applies to any run that may crash on purpose.
Tests: `python3 -I tools/docs_check.py` and the fast tests that name `_cli` or `live` help. The tests need the published core and host paths above only if they boot.

**B (shared tools).** `tools/scenes.py`, `tools/quiet_run.py` with the exact signatures of section 3 and 4, for T1, T2 and T3 to build on. `quiet_run.py` must work on Windows too (stdlib only: write that branch with care and
say it is untested). Add small fast tests in `tests/python/test_p19_tools.py` for `walk`, the JSON reading and the quiet rule with made-up samples (this file is added to your line). Scene `REAL` = `MAIN/runs/p19/scene/scene.json`:
read-only, copy its seed into your own work folder. It must stop at frame 1669 + 180.

**W (code writes, M6).** `tests/p19_codewrite.py`, results in `MAIN/runs/p19/mac/m6/`. Check the instruction at `bp_core1+8` in `testapp.elf` with `arm-none-eabi-objdump` before you trust the address in the plan.
Report each step's rows (calls, value, difference), so that the answer can be read without trusting your verdict.

**P (the PC tree).** Everything under `D:/lazpy/p8/p19`; local side in `MAIN/runs/p19/pc/`. Upload and run with `MAIN/runs/p8/bin/pc <dir> p19 <script>` (tar over ssh, the script in MSYS2 bash; never inline bash through PowerShell).
Model: `MAIN/runs/p17/pc13/` (lock, room check, guard; copy them and change the guard's path filter to your own folder). Put there: the two published Windows zips of `MAIN/runs/release/v1.6.0/` (check them against
`SHA256SUMS`), main's `python/`, `tests/` and `tools/`, the three test apps, and the real scene's app and seed with a `scene.json` of PC paths. **The seed's game file is not copied:** find the same file (same sha256) on the PC, only in the
folders of the project that owns the scene, and link or copy it there on the PC. Not found: stop, say so, and leave the real scene out. Never list or open `C:\lazpy\games-private`, NAND backups or key files.
Do not touch `D:/lazpy/tools`, the PC's shared install, WSL, or another project's running programs. No restart.
Then one quickstart boot on the published core. Hand back the sums, the free RAM and commit you saw, and whether the real scene's files are complete.

# laz-1900: the three measuring scripts (T1, T2, T3)
"All lanes" above holds word for word. Worktrees `.claude/worktrees/p19-t1`, `-t2`, `-t3` exist (from a main that has `tools/scenes.py` and `tools/quiet_run.py`; how to use them: `docs/reviews/p19-b-report.md`, "For users").
Read the plan's section 2, the shared parts of 3, your own row, section 4 and your line in section 6. You touch only the one script of your line and your folder under `MAIN/runs/p19/mac/`.

**Guy's rule for tests (2026-12-24): each one is necessary, the set is minimal, and it starts from the quickest state.** So: run your planted fault once, your real or rehearsal run once, and nothing "to be sure".
Develop against `testapp-3d` (a boot of seconds); take `REAL` only for the last run. A pure helper needs a unit test only if a mistake in it would not show in the planted fault. Tell apart what you measured and what you infer.
- The scripts also run on Windows (Python 3 on the PC): no shell calls, `pathlib` paths, no Mac-only module. Say that this is untested.
- `REAL` = `MAIN/runs/p19/scene/scene.json`, read only. Its work folders hold the game file: delete them at the end of each run, also after an error.
- The JSON holds sums of core, host and app, the machine, `quiet` or `loaded`, and every raw number. Print a short table a person can read, then the one verdict line.

**T1 (M1, `tools/state_times.py`).** Planted: `--plant slow --rounds 3 --scene testapp-3d`; both limits must fail. Then one rehearsal with `--rounds 2` on both scenes. No timing from it counts; hand back how long the
whole command took, so that the quiet window can be sized.
**T2 (M2, `tools/save_effect.py`).** Planted: only N1, N2 and F, scene `testapp-3d`; the report must name the poked block. Then the real run of the plan, once, with all three scenes: this one counts, on a loaded Mac too.
If N1 and N2 differ in a scene, do not loosen the comparison: report the first difference and stop. Hash in 64 KB blocks without holding all copies of memory at once.
**T3 (M3, `tools/picture_cost.py`).** Planted: `--plant slow --repeats 1 --scene testapp-3d`; way (c) must fail. Then one rehearsal with `--repeats 1` on both scenes. Same hand-back as T1.
