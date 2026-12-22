---
id: laz-530
title: lazpy
order: 530
kind: step
parent: laz-500
page: Check and fix: after loading a saved state, a game may not be able to open a new file on the SD card
hours: -
---
# A guest opens no new SD file after a state restore

## What it is
A peer session measured this on 2026-12-10: after a run starts from a saved state, the guest app cannot open a file
it had not opened before the save. Files that were already open keep working. If it still happens, tests that start
from a saved state silently miss any file the app reads or writes later, and nothing reports it.

## Exit gate
A live test on the Mac and the PC: save a state, restore it, then have the guest open one new file to read (from the SD
seed) and one new file to write. Both work after `state=` and after `load_state`. If the core cannot be fixed, the
restore says so in `docs/USING.md` and the test pins that behaviour.

## Evidence
- 2026-12-22 11:11 reproduced on lazpy.4, Mac and PC, same results (`docs/reviews/p16-sd-report.md`; runs/p16/sd/). The real fault is wider: a state holds the
  SAVER's absolute SD folder path, so a restore in another workdir reads and writes the saver's folder. If that folder is gone, every new
  open fails, which matches the old report's symptom. Same instance, or the same workdir path: works.
- 2026-12-22 11:11 cause read in Azahar: open files are saved with folder placeholders (`FileUtil::Path::make`), but the archives save the raw path
  (`archive_sdmc.h:50,82`, `archive_sdmcwriteonly.h:68`, `archive_nand.h:53,106`, `savedata_archive.h:46`, `archive_systemsavedata.h:59`,
  `archive_source_sd_savedata.h:54`, `archive_extsavedata.h:90`). Likely core fix: use the same helper there; goes into lazpy.5 (plan part B).
- 2026-12-22 11:46 the plan is approved and lane SD is building from b95c58c (brief `docs/briefs/p16-sd2.md`).
- 2026-12-22 13:41 Fixed on a development core (lane SD, docs/reviews/p16-sd2-report.md): core patch 0025 moves the SD, NAND, save and ext-data folders of a loaded state into the new workdir; states made by lazpy.4 load and are repaired too. Four live tests pass on the Mac, on the lane and on merged main (runs/p16/sd2/main-live.log); two planted faults go red. Still open: main's own core is lazpy.4 until the rebuild (step B), and the PC run.
- 2026-12-22 13:45 Until the rebuild, main's full emulator suite needs LAZ_OPTIONAL_INPUTS=sdopen_app: the four live tests need patch 0025, which adds no export a test could look for. Its built app is kept in runs/p16/sd2/app, out of build/ on purpose. To run them now: copy it into build/ and set LAZ_CORE to runs/p16/sd2/azahar_lazpy_libretro.dylib.
- 2026-12-22 23:11 Closed. The shipped-to-be core lazpy.5 has patch 0025 on both machines: S1 to S4 "4 passed" on the Mac (item 1600, 20:00), S1 and S3 "2 passed" on the PC (21:55; S2 and S4 are Mac only by plan section 6 of part B). S1 covers `state=`, S2 `load_state` and `load_raw_state`, each with a new file read and written. Not in a release yet.

## Pointers
- Restore order of the SD folder and the state: `docs/USING.md` (search "restores the SD snapshot").
- Report: `docs/reviews/p16-sd-report.md`; lane branch p16-sd (0198447): test app testapp-sdopen, and a Python warning whose test was never run
- Review: none yet

## Lessons and notes
Read this part only when you work on this item.
- Measured 2026-12-10 on the PC with v1.4.0 and core 2126.2-lazpy.3. NOT re-tested on v1.5.0 or lazpy.4: do that first.
- Symptom: opening a new file to read and a new file to append both have no effect. Handles opened before the save still write.
- (superseded by Evidence) Two early guesses: the guest's file open fails, or the SD archive is not mounted again after the SD folder is
  replaced under it.
- Our test app does not cover it: `testapp/source/sdlog.c` opens its files once, at start. The test needs an app that
  opens a file on a button press.
- Way round it until then: boot and walk to the place, instead of restoring, when the app must open a new file.
- Way round it, better: restore in the same workdir path as the run that saved it. Two copies started from one state in other workdirs share the saver's folder.
- NAND, save data and ext-save paths have the same code but were not tested. Both peer sessions that use states were told on 2026-12-22.
- 2026-12-22 11:21 plan section: `docs/plans/phase-16-b.md` 2 (patch 0025, changes the load only, so older states are repaired too; the Python sidecar of lane p16-sd is dropped, its test app kept). Not reviewed yet.
