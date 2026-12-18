# lane rel15 report (laz-1400 step 2), worktree .claude/worktrees/rel15, branch rel15, base 727f833

Commits (repo-relative, none pushed, none on main):
1. e99c9c1 unzip on both Windows msys2 lists; live job route b + skip list + junit + skips step gating RESULT; route-a tests take route_a; route_a skip test
2. df50803 need_source_app helper, USING line, twelve callers
3. 382410c winlive.txt, w7.txt additions, winlive self-test cases
4. 2a5c030 RELEASE_REV 4, stand-ins, commit-map-g13 first (release_check NOTE and mkrelease.sh)
5. 4dd6e50 clone_check --app-dir + tests/python/test_clone_check.py
6. da57c8f mkfixture --app + tests/python/test_mkfixture_args.py + runners.md + storage row
7. 976b2ff runners.md wording (map_check had flagged "make" in a code block)
Tip: 976b2ff

## Steps
1 B1: unzip added to test-windows-live.yml and host-bin.yml (Windows job) lists. Proof only by the next runner log.
2 live job: LAZ_LIVE_ROUTE "b", LAZ_OPTIONAL_INPUTS "probe_app old_core source_app", --junitxml live.xml, step id skips (if !cancelled) runs skips_check live.xml --list winlive, RESULT needs skips step success. macos-live.yml optional inputs updated. skips_check: choices, docstring, 5 new self-test cases.
3 S1: test_live_windows.py: test_a_route_a_holder_shows_no_window_and_no_console and test_a_holder_with_a_console_ends_with_reason_console (it forces route A flags) take route_a and setenv LAZ_LIVE_ROUTE=a. New tests/python/test_route_a_fixture.py (overrides _breakaway_ok False; skip text starts "no breakaway:"). Planted fault (route_a returns instead of skipping): RED (1 failed); reverted, green.
4 S2: tests/data/allowed-skips/winlive.txt. Groups: run 47067692972 skips (23 -rs lines / 28 tests; probe-app and old-core ones as file::*, since their skip is raised in a fixture and the test name is unknown); no-breakaway (fast.txt:20-24 plus the two test_live_windows tests); source_app (one *::* rule on the "(the source-built test app" / "start line does not list hook" text plus "names source_app"); Mac-side tools and by-design Windows skips.
5 B3: w7.txt gained fast.txt:25-28 (test_live_remote::*, test_stage_live::*, test_live_sd clone test) and test_p13_app_symbols::test_the_hook_targets_are_symbols_in_the_elf => ^no arm-none-eabi-nm (same reason as the test_elf nm line). Grep of all skip sites in tests/python: nothing else fires on win32 with all inputs present (load-average skips guard with hasattr getloadavg, so they do not fire on Windows; numpy importorskips: numpy installed; test_p12_mic_host fails, not skips, when mic-gate is missing; test_title and test_p13_app_symbols elf-missing do not fire with the app present). Step 9b of the plan confirms on the PC.
6 N4: conftest.need_source_app(elf=None, hook=None, start=None) (no CORE_FIXTURES change: _missing takes the name directly, no fixture exists). Callers: test_p13_debug_live (boot, was pytest.fail), test_p13_live_live, test_threads_live (test_k_threads), test_p11_mem_live (test_cheatword), test_p12_mic_py_live (boot), test_p12_stereo_py_live (boot and cli test), test_p12_live_live, test_cli (test_live_run_break), test_live_peek_live, test_p11_app_live (run_log, when control keys are given), test_p11_live2a_live, test_p11_live2b_live; also test_p11_bootx (cheat_for, found by re-grep). Fast tests in test_paths.py (ELF missing: skip / skip named / REQUIRE fail / optional-listed skip under REQUIRE; hook missing; hook without start line is ValueError). Planted fault (helper skips without checking LAZ_REQUIRE_EMULATOR): RED, 4 failed; reverted, 19 passed. USING.md LAZ_OPTIONAL_INPUTS line gained source_app.
   Not done: the hook argument is not used by the mic/stereo callers (they have no start line before the run); they check the ELF only.
7 N2: RELEASE_REV "4"; STAND_PIN rev 4; planted-fault texts one revision up (PIN rev 3, lazpy.3 zip, "is not a lazpy.4 zip", fetch.sh lazpy.3 zip); v1.0.0 inherited-asset stand-ins left at lazpy.2 (inherit model untouched). NOTE and mkrelease.sh name commit-map-g13.tsv first.
8 S5: clone_check --app-dir DIR in header, usage and parser; one step "app-dir" copies testapp.3dsx and testapp.elf to build/ after the fetch/build steps and before pytest on every route; Windows paths through cygpath; DIR checked for both files unless --dry-run. Tests: test_clone_check.py (build and --no-build dry runs print the copy before pytest; absent without the flag; missing value exits 2).
9 S4: mkfixture parse_args with --app PATH (default build/testapp.3dsx, app_sha256 from the app used, refuses a non-file); test_mkfixture_args.py; docstring and runners.md updated.

## Gate lines
- fast: `1043 passed, 53 skipped, 193 deselected, 27 warnings in 174.96s` (runs/p14/rel15/fast.log). 0 failed. The worktree has no build/ (the brief links only vendor and dl), so I set LAZ_HOST to main's build/libazhost.dylib. Without it: `2 failed, 1041 passed, 53 skipped` (test_arguments::test_missing_core_names_the_fix and test_errors::test_constructor_turns_a_missing_profile_into_host_error, both host-library-not-found; both pass with LAZ_HOST; kept as fast-nohost.log). The 53 skips (main: 18) are needs_core skips from the missing build/ outputs in this worktree; I did not list them.
- release_check self-test: `release_check self-test: 66 of 66 cases passed`
- skips_check self-test: `skips_check self-test: 22 of 22 planted cases gave the wanted exit code`
- sh -n clone_check.sh mkrelease.sh: clean
- shellcheck: exit 1 from findings that exist unchanged on the base (15 finding blocks before and after; one SC2154 warning on the trap line, the rest info)
- docs_check: rc 0; map_check: OK (134 files read); status_check --strict-handoff: OK
- YAML: PyYAML present in the venv; the three workflows parse.

## Unproven locally
- B1 (unzip): only P1's runner log shows it.
- The live job's route b, winlive skip list against a real runner junit file: plan step 7 and 9c simulations.
- w7 additions: PC at plan step 9b.
- clone_check --app-dir was proven by --dry-run only (not an actual clone on Mac or Windows).
- Full fast count against main's baseline (1058/18) not reproduced because of the missing build/ in this worktree.
- Fast suite before the build/ comparison: not run with main's own build symlinked.
