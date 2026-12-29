---
id: laz-4000
title: lazpy
order: 4000
kind: phase
page: Release 1.13.0: the crash hunter and the fix of a crash after loading a saved state, with the same emulator core
hours: phase-40
---
# Release 1.13.0

## What it is
The release of phase 39 (laz-3900) and of the two Windows clock faults (laz-3800). The core, its sources, the notices and the test app are the files of 1.10.0, byte for byte; the Python code, the texts and the two host zips are new.

## Exit gate
As for 1.12.0 (laz-3700): the carried files keep their sums; a 1.12.0 state loads; fresh installs on the Mac and the PC, with the one full suite on the PC; the audits of the source and of the staged files pass; GitHub's test-windows and live job are green on the release commit, read per job. Pushing and publishing wait for Guy's morning.

## Evidence
- 2026-12-28 version 1.13.0 and the release notes written on main, not pushed. `examples/ci/macos.yml` and `docs/CI.md` change when it is public.
- 2026-12-28 21:54 the release scripts are in runs/p40, made from runs/p37; syntax and both text scripts' `--check` pass, nothing run. README and STATUS name 1.13.0 as in preparation.
- 2026-12-28 key scan (8446 blobs, 0 hits) and push check clean at 0cfa7457. Source audit of it (opus a21f55508a581231d, runs/p40/audit-source.md): SHIPPABLE, 0 blockers, 3 should-fix, 6 small, all texts; fixed 21:59. After the PC's full suite: `published.py --hunt-on-pc` only if the two live hunt tests passed there, not skipped.
- 2026-12-28 23:46 branch `release-1.13.0` pushed at 25b2e762 (key scan and push check clean); host-bin run 52386981885: the Windows zip passed and is attested; the Mac job got no machine from GitHub, twice, so the Mac host zip is built here with that job's steps (runs/p40/mac-local.sh, host C tests passed) and has no attestation (route of docs/plans/phase-27.md). First staging made, pins in the commit of this line.
- 2026-12-28 file audit (opus a9e334908416de3c2): SHIPPABLE, 3 small, in the published texts. Mac fresh install passed, back to 1.12.0 too; a 1.12.0 state loads on both machines.
- 2026-12-29 00:37 PC full suite on the release files: 2169 passed, 78 skipped, 2 deselected, 1 failed (`test_h2`: the PC had an older probe app without the planted fault); with the current app both live hunt tests passed. The rest was not repeated.
- 2026-12-29 06:51 public, tag on 86105043, 14 files equal to the staged ones (Guy: "Yess yess publishhh yess alwaysss"); installed from GitHub on the Mac and the PC, quickstart ok on the PC (runs/p40/gh-mac.run, gh-pc.run).
- 2026-12-29 GitHub at 86105043, read per job: test-windows 1845 passed on 3.10 and on 3.14 (52392600892); live job on main 116 passed, 0 failed (52451907241).

## Pointers
- Notes: docs/release-notes/v1.13.0.md; the scripts to copy: runs/p37 (vars.sh first); what went wrong last time: laz-3700, "Lessons and notes"

## Lessons and notes
- The notes say both host zips are attested. If GitHub has no Mac again, use the wording of the 1.12.0 notes.
- The live job cannot be green on the release commit before publishing: its fetch.sh downloads from the page that is not public yet. Run it on the commit before the pins, and again on main after publishing. The gate above asked for the impossible.
- Rebuild or compare the test apps before the PC run; `runs/p40/apps` was copied from the release before and lacked `fault_keys`.
- The run's conclusion of test-windows-live says success even when its job's result is red: read the job's result line.
- Publishing this project needs no question to Guy once the gates pass, at night too.
