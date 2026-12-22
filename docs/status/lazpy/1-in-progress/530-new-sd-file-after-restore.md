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
none yet

## Pointers
- Restore order of the SD folder and the state: `docs/USING.md` (search "restores the SD snapshot").
- Review: none yet

## Lessons and notes
Read this part only when you work on this item.
- Measured 2026-12-10 on the PC with v1.4.0 and core 2126.2-lazpy.3. NOT re-tested on v1.5.0 or lazpy.4: do that first.
- Symptom: opening a new file to read and a new file to append both have no effect. Handles opened before the save still write.
- Not root-caused. Two guesses: the guest's file open fails, or the SD archive is not mounted again after the SD folder is
  replaced under it.
- Our test app does not cover it: `testapp/source/sdlog.c` opens its files once, at start. The test needs an app that
  opens a file on a button press.
- Way round it until then: boot and walk to the place, instead of restoring, when the app must open a new file.
