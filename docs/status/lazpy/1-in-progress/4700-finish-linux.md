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

## Pointers
- Plan: `docs/plans/phase-47.md`
- Review: `docs/reviews/p41-47-review.md`

## Lessons and notes
none yet
