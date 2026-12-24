# laz-1900 phase 19, lane B: shared tools
Commit 99968172 on p19-b (not pushed): tools/scenes.py, tools/quiet_run.py, tests/python/test_p19_tools.py.

Sums at the start of the boots: core 0451569ebd73, host 20596f0bf419.
Tests (python3 -m pytest -q tests/python/test_p19_tools.py): "11 passed". status_check --strict-handoff OK, map_check OK.

## Boots (MAIN/runs/p19/mac/b/: boots.py, run.sh, boots.log, boots.json)
| scene | stop frame | after walk(spec, 360) | note |
|---|---|---|---|
| testapp-2d | 300 | 660 | elf symbols loaded |
| testapp-3d | 300 | 660 | from a base: mac.txt and console config equal to the base's |
| tone | 300 | 660 | sound of the walk batch not all zero |
| REAL | 1849 | 2209 | = 1669 + 180 |
Pictures looked at: test-app markers and counter, 3D triangle, REAL's "3D WORLD" town. tone is black (it draws nothing).
Pictures and work folders (they held SD copies) deleted after.

## quiet_run, load 28.6 (Mac loaded)
RED  (--max-load 0 --max-wait 0):    "quiet_run: loaded (not quiet within --max-wait: load 28.6 is not under 0)", ran at once
GREEN (--max-load 1000 --max-wait 0): "quiet_run: quiet"
The green uses a raised limit, not the default 6: the Mac was not quiet.

## Signatures
scenes.open_scene(spec, workdir, core, base=None) -> Emulator
scenes.walk(spec, frames) -> list[(frame, Buttons)]
scenes.load_scene(spec) -> dict ; scenes.movie(presses, frames) ; scenes.apps_dir() -> Path
quiet_run.py --log F [--max-wait S=3600] [--max-load L=6 Mac, 10 Windows] -- CMD
quiet_run.verdict_so_far(log) -> "quiet" | "loaded"

## For users
- The scripts put tools/ on sys.path themselves, then `import scenes`.
- Caller closes the Emulator. REAL raises RuntimeError if the ready text never shows.
- base: one folder per scene and core, made on first use (60 frames, one extra boot); only sys/ is copied; with a base
  the workdir must be new or empty. Without base a new workdir draws a new console id.
- testapp-2d/3d are opened with elf=testapp.elf (emu.symbols); tone and REAL have no symbols.
- Apps: LAZ_APPS, else <repo>/build, else (lane worktree) MAIN/build. REAL's app and seed come from the JSON.
- The caller sets LAZ_HOST. emu.shot(prefix) needs the parent folder to exist.
- REAL's workdir holds a copy of the seed (game file): delete work folders.
- quiet_run: exit code is the child's; its line goes to stderr; the log is appended. The child gets LAZ_QUIET_LOG and
  may call verdict_so_far (only the final "# result" line is binding).
- Mac: other emulators are counted, not a reason for "loaded".

## Unproven
- quiet_run's Windows branch never ran (PowerShell Get-CimInstance, powercfg, ALONE); a program that starts and ends
  between two samples is not seen there. R-pc should check the first log rows.
- quiet_run with a child longer than 10 s (periodic run samples) was not run.
- scenes.py on Windows not run; PC needs LAZ_APPS if the apps are not in <tree>/build.

## Left for the main loop
- A docs/storage/in-use.tsv row for this report file (that file was not mine to edit). MAIN/runs/p19 is already mapped.
- mkmap after the merge.
