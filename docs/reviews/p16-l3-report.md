# libazahar-py lane l3 (laz-1650), part one: report, 2026-12-22

`<MAIN>` is the libazahar-py checkout. Worktree `<MAIN>/.claude/worktrees/p16-l3`, branch `p16-l3`, base b384309.
Nothing was pushed, no workflow started, nothing installed, no container, no emulator run.

## Verdict
Part one is done and its Mac checks pass. Nothing Linux has run: no compile, no link, no CI.

## Commits
- ae10e80 a native Linux x86-64 core build script
- e3774ea fetch.sh knows Linux, and tests for it and the build script
- 29b610f allowed-skip lists for the two Linux CI jobs
- 38450c4 the test-linux workflow
- 749c5d9 the Windows workflow ignores the Linux trial branch
- 996c5a8 the Linux OpenSSL recipe

## Gate on 996c5a8 (logs in <MAIN>/runs/p16/l3, lines in gate.txt)
P1: sh -n build-core-linux rc=0, shellcheck rc=0; sh -n fetch.sh rc=0, shellcheck notes before=1 after=1
    (the one note is the old SC2086 on the `unpack` line)
P2: 18 run blocks, 7 uses lines, triggers checked, 0 problems (rc=0)
P2 actionlint: not run: not installed
P3: harness rc=0
    rc=1 (1 = stopped by the stub cmake)
    build-core-linux: have dl/azahar-src/src-nokeys.tar.xz (43500628 bytes, sha256 ok)
    build-core-linux: unpacked 20129 members into dl/azahar-src/build-src/azahar-unified-source-2126.2 (path check ok)
    build-core-linux: applied 25 patches, 0 rejects
    rejects or .rej files: 0
    drop-list entries still in the tree: 0
P4: 17 passed in 106.70s (0:01:46) (rc=0)
P5: not run (part two)
P6: not run (part two)
P7: Darwin and Windows output before/after diff rc=0, 16 runs
P7: Linux --lazpy-core rc=1: fetch.sh: no Linux file is released: run tools/build-core-linux.sh / make; files made: 0
P8: skips_check self-test: 26 of 26 planted cases gave the wanted exit code (rc=0)
P8: release_check self-test: 66 of 66 cases passed (rc=0)
P8: check_darwin_make: same as v1.5.0 (rc=0)
P8 fast suite, first run: 2 failed, 1390 passed, 56 skipped, 241 deselected; skips_check 4 problems
P8 fast suite, after `make` in the worktree and with a single nice: 1429 passed, 19 skipped, 241 deselected,
    40 warnings in 404.44s (rc=0); skips_check: 1448 tests, 19 skipped, 0 problems (list fast)
The first run was my gate script's fault, not the code's: no host was built in the worktree (test_arguments
test_missing_core_names_the_fix and test_errors test_constructor_turns_a_missing_profile_into_host_error), and nice
was applied twice (test_worker_nice_floor[10-10] and [15-15] skipped). Logs: p8-fast-first.log, p8-fastskips-first.log.
The whole suite was rerun, not only the four tests.

P3 ran the real tarball check, unpack, drop list and all patches in a scratch copy. OpenSSL there was a made-up prefix
with the script's stamp (no script from a download ran); cmake, compilers, ninja and dpkg-query were stubs. Scratch
trees are deleted. P4 (tests/python/test_build_core_linux.py) runs the real script with stub tools: a good build,
configure-only, root, ten refusals each asserted as the only REFUSED line with its own text, and the fetch.sh rows.

## Where the script differs from the brief's wording
- Key data by dependency files: Ninja keeps them in its own log, so there are no .d files. The script reads
  `ninja -t deps` and wants at least 1000 lists.
- Link check: no link.txt with Ninja, so it reads LINK_LIBRARIES in build.ninja.
- Version: "2126.2" and "-lazpy.5" are two strings in the binary. The script checks the suffix in the .so (and no other
  suffix) and the tag in scm_rev.cpp.
- OpenSSL: ENGINESDIR, MODULESDIR and openssldir are set to Ubuntu's folders so the build path stays out of the core.
- The workflow sets LAZ_CORE_OLD to a path that does not exist: the default "old core" is the freshly built lazpy.5,
  which would fail the old_core fixture instead of skipping.

## Only CI can show
- The core configures, compiles and links with gcc-12 on x86-64; whether more apt packages are needed.
- Export visibility (25 retro_, 21 lazpy_), the NEEDED list, no RPATH, at least 1000 dependency lists.
- Whether a /home/ text survives -ffile-prefix-map (or is a legitimate string in Azahar); either refuses the build.
- The OpenSSL build and its three folders; the 16-byte key window search on the .so.
- The host on Linux (make check, make, C tests), the fast tier and linux.txt. The list is from reading the tests.
- The slow tier on lavapipe and linuxlive.txt (never run anywhere). Load-dependent skips that are not listed could
  show on a runner: test_api long batch, test_reset_live.py:100 and test_raw_state_live.py:76 (load at or over 10).
- Step times against the 15 and 120 minute limits.

## Found on the way (not mine to change)
- docs/USING.md near line 517 says "On Linux a worker ends only between batches". python/libazahar/_worker.py:448 watches
  the parent by pidfd or getppid on Linux, so that sentence looks stale. test_live_parent_death_mid_batch runs on Linux
  in core-live and will settle it.
- tests/fetch_fallback.sh still names lazpy.3 zips; not run and not touched.

## Step 7 texts (not committed; true only after a green CI run)
- README.md:23, replace "Linux is not supported." with:
  "Linux x86-64: built and tested in CI on Ubuntu 24.04, with software Vulkan. Other distributions and real GPUs are
  not tested. No Linux file is released: you build the core (`tools/build-core-linux.sh`) and the host (`make`)."
  README.md:3 ("on macOS arm64 and Windows x64") and :15 need the same decision.
- STATUS.md "What does not work yet" (line 131): "macOS before 15 and Intel Macs. The core needs macOS 15 (see Known
  limits)." plus "- Linux x86-64: built and tested in CI on Ubuntu 24.04, with software Vulkan. Other distributions and
  real GPUs are not tested. No Linux file is released."
- STATUS.md "Considered and dropped" (line 235, "Linux: macOS arm64 first..."): replace with "- Linux releases: no Linux
  file is released; the core and the host are built from source."
- docs/USING.md near line 490 (install part): the same sentence as README, and fix the line 517 claim above if CI agrees.
- README trademark paragraph (line 201): add "Linux is a registered trademark of Linus Torvalds. Ubuntu is a trademark
  of Canonical Ltd."
- No claim about local wireless on Linux (its test app needs devkitARM) and none about sockets.

## For the main loop
Push (NOT run; needs Guy's yes; up to 5 pushes of branch linux-ci per the brief), one gated command from the worktree,
private words on stdin only:
  cd <MAIN>/.claude/worktrees/p16-l3 && <list-on-stdout> | python3 -I tools/pushcheck.py --needles - --base origin/main --out <MAIN>/runs/p16/l3/push-1.txt && git push origin HEAD:linux-ci
The local ref origin/main is 198 commits behind the base b384309 (not fetched again), so this push would publish those
too, with the 6 here, on the public repo. Say so when asking.
The test-linux `push:` trigger and test-windows' `branches-ignore` are for the trial; the trigger is removed at the merge.

docs/map rows (tools.md), then `python3 -I tools/mkmap.py` and map_check:
- `tools/build-core-linux.sh`: the Linux x86-64 core (`build-core/azahar_lazpy_libretro.so`): gcc-12, Ninja, static
  OpenSSL; `--configure-only`, `--build`, `--detach`; refuses a core with wrong exports, extra libraries, an RPATH, key
  data, a build path or a wrong version. Tested by `tests/python/test_build_core_linux.py`.
- `.github/workflows/test-linux.yml`: jobs host and core-live on ubuntu-24.04 (lavapipe); skip lists
  `tests/data/allowed-skips/linux.txt` and `linuxlive.txt` (`skips_check.py --list linux|linuxlive`).

docs/storage/in-use.tsv rows (path, owner, made, frees_when):
runs/p16/l3	lane l3 laz-1650 gate logs	2026-12-22	part two of laz-1650 is merged
.claude/worktrees/p16-l3	lane l3 laz-1650 (holds a built host in build/)	2026-12-22	branch p16-l3 is merged
/tmp/libazahar-py-p16-l3-report.md	lane l3 report	2026-12-22	the main loop has acted on it
