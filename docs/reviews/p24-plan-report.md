# laz-2400: planner's report, release 1.7.0
Plan: docs/plans/phase-24.md (152 lines, uncommitted, in the main checkout). Read only otherwise; no build, test suite or emulator was run.

## Needs action soon
1. Push check fails on local main today. Commit 986afbdd (docs/reviews/p20-s0-report.md, line 2) holds a home path and a private word. It is in main,
   p20 to p23, p25 and their lanes, not on GitHub. Fixing the file is not enough: the unpushed history has to be rewritten, on every branch that stays open
   (step 2). Do it when no lane is writing. The other checks that ran (stop list, identities) pass on main and p20 to p23.
2. build-core/azahar_lazpy_libretro.dylib in the main checkout is a dev build (35053e45...), not the released lazpy.5 (0451569e...). Tests take it
   by default. The joined full suite must set LAZ_CORE to the core from v1.6.0's zip, or it proves nothing for the release.
3. The handoff puts the full suite before phase 21's merge. The plan puts it after, so it runs once.

## Choices Guy could want flipped
| Choice | Other way |
|---|---|
| The ten core-side files are carried over from v1.6.0 byte for byte; one small tool lane is needed | zip and gate the cores again as in 1.6.0: longer, same binary under new hashes |
| Push word covers P1 only; P2, tag, release and P3 all hang on the publish word | 1.6.0 had one yes for everything |
| Rewrite of unpushed local history, backup refs kept; Guy is told before it runs | none that keeps the word off GitHub |
| If GitHub's Mac runner never starts: Mac host zip built here, without attestation, and the notes say so | wait for a runner |
| Each host zip gets its attestation from its own build (today both builds must pass) | leave host-bin.yml as it is |
| The notes give the cost of pictures on Windows; the check's sentence becomes "No Windows speed figures except the cost of pictures." | drop the figures |
| Full suite once per machine (Mac before the push, PC on the staged files); short installs otherwise; no imitation of GitHub's runners | repeat all of 1.6.0's runs |
| After a bad release: 1.6.0 becomes "latest" again and 1.7.1 follows; files and tag never change | withdraw 1.7.0 |

## Measured today
- v1.6.0's staged files match their list, and both core hashes were read out of the zips. Core sources and build files are unchanged since v1.6.0 on main and
  p20 to p23; lane p23-l changes one line of test-linux.yml, which is on the build-files list, so the proof leaves that file out.
- The 1.7.0 draft notes fail release_check's wording check on all four branches ("key" for a button) and lack v1.6.0's standard sections. The debugger is missing.
- STATUS.md on p20 to p23 no longer has a sentence that release_check demands.
- Phase 25's first commits (c175de1b, 0f07b384) are not in main.

## Not checked
- The PC: its fixtures, old cores, test apps, free memory. GitHub: whether the runners start; origin/main is as last fetched.
- The key-bytes scan of the history (check 13) was not run. The push check skipped its status part.
- Nothing in lane T exists yet: `--inherit v1.6.0`, the core fallback in fetch.sh, `clone_check --tests`. Unknown: whether skips_check accepts a short run.
- The live test files of phases 21 and 23 are still being written, so the plan names them only as "live files of phases 20 to 23".
- The runs/p24 scripts and the p24 briefs are named in the plan but not written.
- No total time is given. For comparison, 1.6.0 took 6.14 hours, core builds and gates included.

This file has no row in docs/storage/in-use.tsv; the main session has to add one or delete the file after reading.
