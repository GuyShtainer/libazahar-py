# Report: plan of phase 27, release 1.8.0 (laz-2700)
Plan: `docs/plans/phase-27.md`, rev 0. Read only: nothing was built, run, committed or sent. Read at main d913cfd0, p25 f3499138, p26 891524c5.
The brief asked for about 120 lines; it is about 169, mostly tables (phase 24's plan has 183).

## Choices Guy could want flipped (the plan's pick first)
1. **The push goes to a branch, `release-1.8.0`; GitHub's `main` moves only after publishing.** Otherwise every prebuilt install from `main` stops with "host abi 11, Python abi 12" until 1.8.0 is out. Other way: push to `main` as for 1.6.0.
2. **The Windows core comes from GitHub's `core-win64` workflow.** The PC's own core build calls itself "never a release path". If the job fails twice, the release waits. Other way: the same script in the same container on the Mac; never tried, no attestation.
3. **The Mac core of phase 25 ships, with its results,** if it was built after the history rewrite and is kept. Other way: always build it again (18 minutes last time) and repeat its gates.
4. **One full suite per machine:** on the Mac before the push, on the PC in the fresh clone. Other way: a full Mac clone run too.
5. **No soak or leak run.** The plans of phases 25 and 26 ask for none, although the core is new. Other way: one night's soak on the Mac core.
6. **Two legal audits** (source; staged files). One would save an opus run, but only the second sees the binaries.
7. **The released test app stays v1.0.0's,** without the new keys for the system controls and the textures. Other way: release a new test app, which changes more of the release tools.
8. **1.7.0 goes out first.** Skipping it would save one release round and make this one larger.

## To pass on to phases 25 and 26 now
- Build the Mac release core only after the history rewrite, from a commit that will be pushed. Keep the core, `build.inputs` and the `build/` folder. Run phase 26's last Mac suite on that core.
- `tests/python/test_abi.py:86-90` still expects "Python abi 11" on p25, whose ABI is 12, and does not list 11 as an old host. By reading it must be red; not run.
- `phase-25.md` plans a "PC release build". The repo has only the dev build for the PC, so it gives nothing for the release.
- `docs/HOST-API.md` has no ABI 12 section on p25.

## Gaps in the release tools (lanes T1 and T2)
- `mkrelease.sh:73` refuses `--host-mac-local` with a new core. If the Mac runner does not start, SOURCE.md would claim an attestation that is not there.
- `clone_check.sh` has no option for the lazpy.5 core, and copies `testapp-tone` without its `.elf`. Both make live tests fail in a fresh clone.
- `REL_TAG_PREV` has to go back from v1.6.0 to v1.0.0, or release_check is red.

## Not checked
- That `gh attestation verify` accepts a branch build without more flags.
- That the pinned container builds the Windows core on this Mac.
- That a state saved asleep on 1.8.0 loads on 1.7.0 and cannot be woken: USING says so; no test pairs it with lazpy.5.
- That v1.7.0's build steps fit a clone made for 1.8.0 (the way back). It is tried in step 11.
- `test_p26_live.py` does not exist yet, and no lazpy.6 release build exists. Its behaviour, size and run time are unknown.
- Files of phase 24 (`runs/p24/` scripts, 1.7.0's commit map, its list of accepted history hits) do not exist yet. The plan takes their form from `phase-24.md`.
- Whether phase 24's lanes change the same tool lines again before 1.7.0 is out: line numbers may move.
- No command of the plan was run. Options were read in the scripts.
