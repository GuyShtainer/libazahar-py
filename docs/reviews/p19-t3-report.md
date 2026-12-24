# p19-t3: tools/picture_cost.py (phase 19, M3)
Commit 9f3f9ee3 on p19-t3 (only tools/picture_cost.py). Not merged, not pushed.
Core 0451569ebd73, host 20596f0bf419, apps: testapp-3d f076f4a2c53f, REAL 9299f4ec3ad2.

## Planted fault (RED), `--plant slow --repeats 1 --scene testapp-3d`, exit 1
    planted slow: lowest (c) 36.5 frames a second, must be above 60; machine loaded; 21 s: FAIL

## Rehearsal (under quiet_run --max-wait 0), `--repeats 1`, both scenes, exit 0. Green for the same command without the plant (testapp-3d row).
    scene             (a) run(600)        (b) run(1)      (c) +screens     b-a     c-b  same end   (lowest / median; ms)
    testapp-3d      2831.9 /2831.9    2724.9 /2724.9     782.0 / 782.0   0.014   0.912  yes
    scene (REAL)     260.2 / 260.2     308.1 / 308.1     196.3 / 196.3  -0.597   1.848  yes
    lowest (c) 196.3 frames a second, must be above 60; machine loaded; 34 s: PASS
    quiet_run: loaded (not quiet within --max-wait: load 24.4 is not under 6)
Whole command: 35 s. Lock held 20:14:52-20:15:14 (plant), 20:15:18-20:15:53 (rehearsal). REAL stood at frame 1849 (1669 + 180).
Files: MAIN/runs/p19/mac/m3/{plant,rehearsal}/ (run.log, JSON; rehearsal/load.tsv). Work folders deleted.

## Choices the plan did not spell out
- Each way loads one raw state taken at the scene's start and runs 30 untimed frames first, so all three draw the same 600 frames
  (the walk is not net zero over 600 frames). "same end" = the last picture of all ways is equal (yes on both).
- Without tools/quiet_run.py the machine counts as `loaded`. With --plant, a miss of the limit is FAIL even when loaded.
- A verdict-rule check (5 made-up cases, no boot) passed; it is not a committed test.
- The REAL row is named `scene` (its JSON's folder name).

## Unproven
- Windows: not run.
- No speed here counts (load 24): b-a on REAL is negative, which is noise. Pass "(c) above 60" holds as "at least" for one repeat only; the real run is 5 repeats.
- --repeats 5 time: inferred 1.5 min on this loaded Mac (one repeat adds about 10 s), under the plan's 3.
- The SIGTERM clean-up and the clean-up after an error were not exercised.
- tools/mkmap.py was not run (lane touches one script); the main loop should run it and map_check.py at the join.
