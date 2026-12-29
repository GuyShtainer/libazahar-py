---
id: laz-4700
title: lazpy
order: 4700
kind: phase
page: Linux finished: every test runs on GitHub's Linux machine, and there are files to download
hours: phase-47
---
# Finish Linux

## What it is
The test apps are built in GitHub's job, so no test is skipped for a missing one; then released files for Linux. For 1.14.0 if green in time, else 1.15.0. Not proven on a real graphics card, and the release says so.

## Exit gate
Gates G5 and G6 of the plan.

## Evidence
- 2026-12-29 07:18 step A starts (lane 47-a).
- 2026-12-29 07:57 first real run with our test apps (GitHub run 52456262938): 275 emulator tests passed (105 before), 1 failed, 26 skipped. The failure: the default run's log has guest ticks 6 (first frame) and 1 (all later frames) below the reference, pictures equal; GitHub's test app is 264 bytes smaller than ours (same compiler). Four skips were not on the list: three need the old lazpy.4 core (listed now), one needed arm-none-eabi-objdump (the job installs it now).
- 2026-12-29 08:08 the one failure explained and fixed (lane tip 4e0c683a): GitHub's build of the test app gives the same ticks on the Mac as on Linux, pictures equal, so the app's build shifts them, not Linux. The test now allows a small constant shift for another build; live on the Mac 5 passed with our app and 5 with GitHub's. New GitHub run started.
- 2026-12-29 08:22 GitHub run 52461767353 on 4e0c683a: the emulator job is green with every test app. One fast test failed there and on Windows (run 52461725778): it checks the exact keys of `p11-golden.json`, which had got `app_sha256`; fixed in c2d509f5. Lane 47-a merged (820a0b38). The run on main decides G5. Lane 47-c starts: steps C and D, the released files.

## Pointers
- Plan: `docs/plans/phase-47.md`
- Review: `docs/reviews/p41-47-review.md`

## Lessons and notes
- A changed data file: run every test that reads it (`grep` its name in tests/), not only the one test edited.
- `make -C testapp` needs DEVKITPRO and DEVKITARM set, not only the PATH.
