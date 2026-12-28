---
id: laz-3700
title: lazpy
order: 3700
kind: phase
page: Release 1.12.0: a library of saved states, two live-session options and start-up arguments, with the same emulator core
hours: phase-37
---
# Release 1.12.0

## What it is
The release of phase 36 (laz-3600). The core, its sources, the notices and the test app are the files of 1.10.0, byte for byte; the Python code, the texts and the two host zips are new.

## Exit gate
The three rows of the table in section 5 of the plan: carried sums, a 1.11.0 state with a file left out loads, fresh installs with the one full suite on the PC. Then it is published without asking (Guy 2026-12-26: "always yes! why do i have to say it over and over??").

## Evidence
- 2026-12-27 13:24 version 1.12.0, notes and status texts written (docs_check clean). Release scripts in `runs/p37`, made from `runs/p35`: names in `vars.sh` (live protocol 11), the carried release's checksum list from GitHub in `inh/` (equal to the pinned sum), `loadprev.py` for the 1.11.0 state on the Mac. Syntax checked, not run.
- 2026-12-27 13:30 source audit of 2e87fa6c (opus a8d3d877ba3cb651a, runs/p37/audit-source.md): 0 blockers, 4 should-fix, 8 small; content, privacy, licences and core clean. The four and six of the small ones are fixed in the texts (no code changed); two optional ones left (the example's file name, names in roadmap-5). The line "the states of 1.10.0 and 1.11.0 load" stands only if `loadprev.py` passes on both machines (in `clone-mac.sh` and `clone-pc.sh`).
- 2026-12-27 13:47 STOPPED on Guy's word ("i only wanted you to clear storage"). Before that the branch `release-1.12.0` was pushed at 188d4d72 and host-bin run 52102089806 started; the run is cancelled, nothing was staged or published.
- 2026-12-28 12:33 Guy: "continue libazahar-py": the release goes on. The PC is on; the pins script finds all its edits.
- 2026-12-28 13:06 branch `release-1.12.0` pushed at 1bd9467c (key scan and push check clean); host-bin run 52276840957: the Windows zip passed and is attested; the Mac job got no machine from GitHub, twice, so the Mac host zip is built here with that job's steps (runs/p37/mac-local.sh, host C tests passed) and has no attestation (route of docs/plans/phase-27.md). First staging made, pins in the commit of this line.
- 2026-12-28 13:07 the first release check stopped on two faults of the release scripts, none of the files: the check's clone had no tag of the carried release (v1.10.0), and fetch.sh's fallback page must be the carried release, not the one before. Both fixed; staged again.
- 2026-12-28 13:12 audit of the staged files (opus a74cec483b01d8a93): shippable, 0 blockers, 0 should-fix, 3 small ones, fixed with the published texts.
- 2026-12-28 13:29 Mac install of c8c20a60: 6 passed, example, way back, 1.11.0 state with a file left out, restore commit all ok (first run at 13:10 missed the 2.5 s limit, 3.23 s, at a machine load of 317).
- 2026-12-28 16:12 PC install of c8c20a60: 2157 passed, 78 skipped, 2 deselected, skip list 0 problems; the 1.11.0 state with a file left out loads.
- published 2026-12-28 16:15: tag v1.12.0 at c8c20a60, 14 files equal after download; then installed from GitHub on the Mac and the PC to the quickstart.

## Pointers
- Plan: docs/plans/roadmap-5.md, section 5
- Notes: docs/release-notes/v1.12.0.md

## Lessons and notes
- `push.sh p3` of an old release refuses once main holds the next version's code; main goes to GitHub with the release branch and after publishing.
- Done 2026-12-28: `loadprev.py` on the PC (the published 1.11.0 is in D:/lazpy/p35/gh/repo: run its example there, load the state in the new clone; add it to `clone-pc.sh`). So keep D:/lazpy/p35/gh until then.
- 2026-12-27 15:38: the clean-up of finished folders on the PC is done: 4.70 GB on C:, 3.78 GB on D:; small test logs in runs/p37/pc-logs/p37-logs.zip (sha256 checked).
- PC over ssh (measured 2026-12-27): plain `cmd` is devkitPro's, so call C:/Windows/System32/cmd.exe; `scp` refuses the user name with a space, so small files go as base64 over ssh; write PowerShell with Python or a quoted heredoc, never with zsh `echo` (it reads the backslashes); a check that counts 0 files is a failed check; one deletion at a time on D:.
- When the carried release is not the one before (first in 1.12.0: core of 1.10.0, previous 1.11.0): the bundle of `pre.sh` needs both tags, and `REL_TAG_PREV` stays the carried release.
- GitHub's Mac job can fail with "not acquired by Runner" after 15 minutes. One retry, then `mac-local.sh` and `after-local.sh` (under a minute to build; needs MACOSX_DEPLOYMENT_TARGET=15.0, or the library asks for the Mac's own version).
- A suite run in a clone puts its own `build/testapp.3dsx` there (`--app-dir`), so a state of the published app is refused after it ("state is for another app"). A state check after the suite names the published app itself (`loadprev.py <state> <app>`).
- The PC restarted uncleanly at 13:16 (event 41, no crash code) and the ssh session hung for two hours: `runs/p8/bin/pc` now has a keep-alive (30 s, 6 misses).
- A time limit missed on a busy Mac: `mac-again.sh` waits for a 1-minute load under 12, then repeats the whole check with the same limit.
- 2026-12-28 16:20 cleared after the release: about 1.4 GB on the Mac, 1.8 GB on the PC, the worktree p36 (its reports are in runs/p36/plan). Kept: runs/p37 scripts, notes.md and evidence/ (PC suite logs, Mac build log), runs/release/v1.12.0.
- ClearCache deletes a run folder only when docs/storage/unused.tsv lists it; list it first, then `scan.py --look --apply --only`.
