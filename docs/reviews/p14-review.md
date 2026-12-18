# Review: docs/plans/phase-14.md (release v1.5.0), Rev 0

Reviewer: opus, read-only, 2026-12-18. Read against main b2f1783/f077a6e, the v1.4.0 items 911/912, the tools'
usage headers, the workflows, and the live GitHub run logs (gh run list / view only; nothing dispatched).

**Verdict: go after fixes.** The route is the proven v1.4.0 one and most pins, paths and flags check out. But three
steps fail as written (B1-B3), and the plan misses one live CI defect that already breaks every runner fetch.

## Blockers

**B1. Windows runners no longer have `unzip`: host-bin (step 4b) and every live run fail.**
- Plan: D4, steps 4b, 7, 13; section 5 L1 leaves host-bin.yml out.
- Fact: every test-windows-live push run since faaeddd (12-17) dies at "tools/fetch.sh: line 222: unzip: command not
  found". The newest is run 50258213478 on 0ae6332: the fetch step failed, every later step was skipped, and the
  result step failed. The run still shows "success" only because of continue-on-error. The 12-03 dispatch 47067692972
  passed the same step, and the yml has not changed since 6e9aaec, so the runner image dropped unzip.
  host-bin.yml:30-35 installs `zip` but not `unzip`, and :61 `set -eu` then :82 `unzip -l "$name"` will exit 127, so
  4b goes red. The step-7 PC simulation cannot see this (the PC has unzip). "Windows CI green" is true for
  test-windows only.
- Fix: in L1, add `unzip` to the msys2 `install:` list of test-windows-live.yml and of host-bin.yml's Windows job, and
  add host-bin.yml to L1's files. Proof: P1's push-time test-windows-live log gets past the fetch step (it fetches the
  v1.4.0 zips), and 4b is green.

**B2. The step 4c command does not detach.**
- Plan: step 4c, `nice -n 10 tools/build-core.sh --build --detach`.
- Fact: tools/build-core.sh:12-13 reads only `$1` as MODE (`--configure-only | --build | --detach`), so `--detach` is
  ignored. The 30-55 min LTO build then runs in the foreground, where it is killed by the tool timeout or blocks the
  main loop. `--detach` already adds `nice -n 10` and nohup (:26-27).
- Fix: `sh tools/build-core.sh --detach`, then wait on build-core/build.pid with `kill -0` (911 lesson).

**B3. w7.txt needs the phase 10-13 Windows skips, or the step 9b gate fails.**
- Plan: section 5 L1, "w7.txt gains nothing (the PC clone has the source app)".
- Fact: these tests skip on win32: tests/python/test_live_remote.py:14 and test_stage_live.py:13 ("macOS-side tool:
  ..."), and test_live_sd.py:33 ("cp -c is an APFS clone"). 817b22b added them to fast.txt only. w7.txt last changed
  in 50047bc (12-03), and no `--list w7` run appears in any phase 10-13 item. tools/skips_check.py:9 fails on any
  skip that is not listed.
- Fix: L1 copies fast.txt's Mac-tool and APFS lines into w7.txt. 9b then confirms or corrects the list. Expect more:
  phase 10-13 also touched skips in test_live_session, test_live_teardown, test_p12_mic_host and test_cli.

## Should-fix

**S1. test_live_windows.py:44 fails under `LAZ_LIVE_ROUTE=b`.**
- The test relies on the default route and asserts `win-a-breakaway` (:46). On the PC, breakaway is allowed, so the
  route_a fixture does not skip it, and step 7 (with b set) goes RED.
- Fix: also `monkeypatch.setenv("LAZ_LIVE_ROUTE", "a")`, as test_live_exits.py:330 and test_live_spawn_win.py:192 do.

**S2. winlive.txt cannot be "built from the step-7 run".**
- The PC has a GPU and allows breakaway, so the runner's "no breakaway:" skips (the fast.txt:20-24 set plus
  test_live_windows) and the lavapipe-only skips never appear there.
- Fix: seed the list from the -rs lines of the last green runner dispatch, 47067692972 (28 skipped), plus the
  no-breakaway lines. Lines that do not show up do no harm.

**S3. The app input for steps 6 and 9b.**
- Step 6 never says where the PC gets the source app. A clone of 4d runs fetch.sh, which gives the v1.0.0 app with no
  ELF, so `p11_e2e --phase 13` has no symbols (tests/p11_e2e.py:83-87).
- Step 9b builds the app on the PC with r67.1. But tests/data/p13-golden.json pins absolute addresses of f076f4a2
  (bp_arm pc 0x1019d4, watch addr 0x125dac), and the golden moved when the app moved (1300 Evidence, 12-17 00:13).
  The Mac's devkitARM is GCC 16.1.0, and the two builds are not known to be byte-equal.
- Fix: ship the Mac's build/testapp.3dsx and .elf (f076f4a2) to the PC for both steps.

**S4. The two v1.5.0 fixtures would be made with different apps.**
- tools/mkfixture.py:41 always uses build/testapp.3dsx. On the Mac that is f076f4a2 (the source app). In the PC's 4d
  clone it is ba106998 (the release app). v1.4.0 used ba106998 on both machines (911.2, 911.4).
- Fix: put the release app in place, or give mkfixture an `--app` flag, so both fixtures use ba106998.

**S5. Step 13's PC `clone_check --no-build` will fail.**
- It gets the v1.0.0 app with no ELF, and cenv (`env -i`, clone_check.sh:121-139) passes no LAZ_OPTIONAL_INPUTS. Under
  LAZ_REQUIRE_EMULATOR=1, the source_app, probe_app and old_core tests fail.
- Fix: pass the same deviations as 9b (`--app-dir`, `--probe-app`, `--old-core`, `--stock-core`, `--fixture`). L1's
  `--app-dir` must also work on the `--no-build` path.

**S6. No Mac runner simulation.**
- macos-live runs every test, not just `-m slow`, with the release app. Step 7 covers Windows only, and 912's lesson
  asked for a check of both before the tag.
- Fix: after 9a passes, in the same clone: `fetch.sh --testapp --force` (release-base), `rm build/testapp.elf`, then
  run macos-live's pytest line with the new LAZ_OPTIONAL_INPUTS. About 15 min.

**S7. Run the legal audit's source half early.**
- Patches 0016-0020 have had no legal read yet: docs/reviews has p9-legal-patches.md but nothing for phase 13. A
  finding inside core/ restarts steps 4-11 (+1.5 h). Today the audit runs last.
- Fix: run the source half (patches, app hooks, examples/debug_break.py, the notes draft) right after 3m, beside
  4a-4c. Keep the staged-assets half at step 11.

**S8. Words the plan assumes from Guy.**
- The PC STAMP switch (step 14) has needed Guy's own word every time: 900 Evidence 12-15 ("the PC STAMP redeploy
  wait on Guy") and 1300 Evidence 12-16 20:56.
- A post-publish CI fix (P4) waited for Guy in 912 ("The next push waits for Guy (a red CI run)").
- Line 7's quote sits next to "do we need a release?", and the memory rule is that publishing a release is a separate
  word from pushing.
- Fix: one AskUserQuestion at step 1 that covers publish, P4 and the STAMP switch, or flag each at its step.

**S9. No fallback if the Mac stays loaded.**
- Exit line 2 needs the Mac clone to pass before publishing. In v1.4.0 the quiet Mac run waited from 12-03 to 12-15,
  and publishing went ahead with time-bound-only failures (911 Evidence).
- Fix: state that fallback (publish on time-bound-only failures, rerun from a bundle of the tag later), or accept
  that the release may wait.

## Nits

- N1. Exit line 1 leaves out `--gate-f2 runs/p14/attested/gate_f2.txt`. Without it, inherit mode fails check 1 (911
  lesson; release_check.py:5). Step 10's pre.sh does pass it.
- N2. fetch.sh:216's comment ("the lazpy.3 cores exist only in this release") also needs to move in step 8.
- N3. Step 9b: the staged folder must be copied to the PC, and `--release-base` must be a PC file:// path. "Same
  flags" would pass a Mac path.
- N4. Build the `source_app` helper on tests/testapp_log.py:88 `hook_skip_reason`, which exists but is unused by the
  live tests. The known-caller list misses:
  - test_p12_mic_py_live and test_p12_stereo_py_live (no skip at all);
  - test_p12_live_live:41, test_cli.py:507, test_live_peek_live:53;
  - test_p11_app_live, test_p11_live2a_live and test_p11_live2b_live.
  All are slow, so step 7 would find the Windows ones anyway.
- N5. The risk row says a new check-12 hit "is fixed before P2". A hit in commits public since 12-17 can only go with
  a force push, which is Guy's call.
- N6. D3 is sound for the tests: the inherit route is unchanged, and mkrelease.sh:142 sets APP_SRC_TAG to v1.0.0 by
  itself. Its cost to users: examples/debug_break.py:8 needs build/testapp.elf plus the new hooks, so the headline
  v1.5.0 example cannot run on the no-compiler or Windows routes. The notes and USING should say "needs
  `make testapp` (devkitARM)".
- N7. Push-time live runs on P1 (lazpy.3 core under lazpy.4 tests) and P2 (the v1.5.0 assets are not there yet, so a
  404) will say NOT A PASS by construction. Say so in the plan, so nobody reads them as results.
- N8. Fixes found by step 7 land after P1. Say they ride in the step-8 commit: they touch only tests and workflows,
  not host/, the Makefile or core/, so release_check row 1c and the cores still hold.
- N9. Cost. L1 is light at 45 min with B1, B3, S1 and S2 added (say 75). Every v1.4.0 gate was repeated at least once
  (911.4 PC took 5 runs), and the suite has doubled (1223 tests on the Mac). A realistic wall time is 8-10 h, not 6-7.

## Test plan sizing

The table proves each shipped binary once, on its own system. The PC E2E on the attested DLL is justified (phase 13
ran the PC E2E only on dev DLLs). Leaving out gate_c and G is fine, and so is having no separate phase 11 or 12 runs.

It is too narrow in one place: no row runs on a GitHub runner before publishing, so the one defect that exists today
(B1) is invisible to every proof in the table. Add a row: "the live job's fetch step works on a runner", read from
the P1 push-time test-windows-live log. Add S6's Mac row too. Nothing is overkill.

## Checked and correct

- D1: core-win64 run 47047057862 is the newest (12-03, p9), and core-win64.yml:280-281 lists the 12 exports.
- core/PIN and PIN-nokeys say LAZPY_REV=4. Patches run 0000-0020, and NOTICES.md stops at 0015 (N1 is real).
- release_check.py:75 still has RELEASE_REV "3" (N2 is real). The :290 and mkrelease.sh:291 commit-map lines exist.
- The mkrelease inherit and host-artifact flags and the "each folder holds exactly one zip" rule (:89-90) are right.
- The artifact names (core-win64, host-win64), the gh run download and attestation flags, and the pushcheck
  `--needles -` flag are right.
- The section 6 line numbers check out.
- The route_a fixture is at conftest.py:272. test_p13_debug_live.py:36 is a hard pytest.fail.
- 14 assets / 13 digests match v1.4.0's layout.
