---
id: laz-1001
title: lazpy
order: 1001
kind: step
parent: laz-1000
page: -
hours: -
---
# Find which way a background emulator survives the ssh call ending on the PC

## What it is
Probe the Windows detach routes over ssh: checks at 20 s, 5 min, 35 min; job limits, memory, pipe round trip, big stdout, exit codes. Its verdict sets L2's route order.

## Exit gate
The lane's gate in `docs/plans/phase-10.md` section 5 L0 (rev 1).

## Evidence
- 2026-12-15 04:31 verdict (agent aeabfc374cfb57a24, report /tmp/libazahar-py-p10-l0-report.md, preflight runs/p10/l0/preflight.txt):
  `L0: routeA=alive35 routeB=alive35 routeC=untried control=dead order=a,b injobA=n injobB=n session=0 console=none hog=ok pipe=ok gpu=ok stdout600k=ok exit14=1 stdin=ok arg=ok b64=ok profile_s=0.8 assets=ok`
  Changed no tracked file. Stand-ins: beat/hog processes for the holder, doctor's 60 frames for a game.

## Pointers
- Plan section: `docs/plans/phase-10.md` section 5 L0
- Brief: `docs/briefs/p10-L0.md`
- Review: `docs/reviews/phase-10-plan-review.md`

## Lessons and notes
Measured on the PC: the ssh session's job has flags 0x2800 (KILL_ON_JOB_CLOSE + BREAKAWAY_OK); a plain Popen dies with it.
Routes A and B both survive 35 min, not in a job, session 0, no console, no conhost child; L2 order a, then b.
1200 MB held 300 s per route, no job memory limit. Named pipe with authkey answers a later ssh call; wrong key raises AuthenticationError.
PowerShell collapses exit 14 to 1: the caller appends `; exit $LASTEXITCODE`. Stdin piped straight into `& python` is exact;
through `$input |` it gains a BOM and a trailing newline. No `<` redirect; output carries CRs. An `echo hi` call costs ~0.75 s
plus one conda-hook stderr line. 600 KB single-line stdout arrives with matching sha256.
doctor needs a LAZ_ROOT with build/testapp.3dsx, host/options-default.txt and core/options-lazpy.txt; the deploy folder lacks them.
The v1.4.0 DLLs on the PC match the release (libazhost.dll 8194f28b..., lazpy.3 core cf1319aa...) in deploy-py-0bc0268abc and
deploy-win-7e660cc307; every other core on the PC is lazpy.2. SHA256SUMS lists only the zips.
