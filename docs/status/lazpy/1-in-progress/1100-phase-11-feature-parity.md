---
id: laz-1100
title: lazpy
order: 1100
kind: phase
page: Feature parity: what libmgba-py has plus 3DS extras (memory domains and search, reset, in-memory states, motion, cheats, keyboard text, title info, live parity); HOME, registers, breakpoints, 3D eye and mic deferred
hours: phase-11
---
# Phase 11: feature parity with libmgba-py and the 3DS extras

## What it is
The gaps found by the feature inventory (docs/research/feature-gap.md, laz-1010): 132 features, 58 have, 25 partial,
43 missing, 4 not possible on this core. Ranks 2-15 are the steps below (rank 1, live memory, is laz-1008 in phase 10).
After them, in order: camera still image, local wireless between copies, GDB stub, .ctm movies (laz-833), NFC/amiibo,
disassembly helper, IPC log.

## Exit gate
An opus plan and one review loop pick and order the steps; each step's gate is set in that plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (Guy's ask 2026-12-15, laz-1010).
- 2026-12-15 10:29 deploy D2 started from main ebbb875f34 (brief docs/briefs/p11-d2.md): PC DLL build, layout gate, PC tests of waves 1-2, deferred RSS gates; the live install restage follows in the main loop.
- 2026-12-15 11:02 D2 on the PC (main ebbb875f34, DLL D:\\lazpy\\live\\host\\ebbb875f34, sha 82463944...): test-host 308070 checks 0 failed; check_layout passed (host abi 7, python abi 7, 165 fields); PC not-slow tier 745 passed 27 skipped; the 17 phase 11 test files with slow 225 passed 1 skipped (no lsof on Windows); RSS at PC load 0-8%: 10 resets +13.4 MB (limit 50), 100 raw cycles +10.6 MB (limit 20). L7a merged 6a880e0, main fast tier 779 passed. Report /tmp/libazahar-py-p11-d2-report.md.
- 2026-12-15 18:23 D2 finished: PC live install restaged from main 77c560abb8 (code 77c560abb8, host DLL ebbb875f34 sha 82463944, core cf1319aa; live.env.json read back); `live list` on the PC answers ok (no session running, none touched). 3DP session told: install id, ABI 7, live protocol 3, new verbs.

- 2026-12-15 08:28 opus plan launched (agent a6026199841ff8c44): docs/plans/phase-11.md; then one opus review, revise, execute.
- 2026-12-15 08:43 plan written: docs/plans/phase-11.md (7 lanes in 3 waves; 1108/1111/1112 deferred to one core revision, 1113/1114 to phase 12). Opus adversarial review launched (agent a53c7f6d77c6ebb64): docs/reviews/phase-11-plan-review.md.
- 2026-12-15 08:55 review: docs/reviews/phase-11-plan-review.md go-with-fixes (1 blocker: gyro scaled by host wall-clock frame time, not deterministic; 11 majors; 22 minors). Rev 1 by the plan agent (a6026199841ff8c44) launched.
- 2026-12-15 09:02 plan Rev 1 (docs/plans/phase-11.md, Rev 1 changes table) fixes B1, M1-M11 and the 22 minors; 5 waves, 10 sonnet lanes, deploy steps D1-D4 on the PC, 19.5 agent h + ~6 main h. Revision is the green light. Gyro scale pin filed as laz-1115. Step 0: maclock.sh wait added (maclock_test: 15 cases passed, planted fault rc=1).
- 2026-12-15 09:16 step 0 golden digests merged 892110e (lane p11-gold b0e3a80): tests/python/test_p11_golden.py + tests/data/p11-golden.json; golden test 1 passed twice (9.62 s, 8.28 s), two records byte-identical; planted log-line and PNG-hash faults RED; Mac fast tier 658 passed, 19 skipped at load ~76. Strips t= and the start line's addr_global/addr_heap/size (build-specific).
- 2026-12-15 09:52 deploy D1: phase 11 test app built on main (make testapp rc 0, g_cheat_word at 0x00122000; runs/p11/d1/). Golden test first FAILED: PNGs equal, log differed only in s= (guest ticks shift by a few per frame from the hook checks). Re-recorded with the phase 10 host (7738606) + phase 11 app; the ABI 7 host's record is byte-identical (cmp). test_p11_golden + test_p11_app_live: 6 passed. PC copy of the app goes with D2.
- 2026-12-15 19:00 wave 3 L5a+L5b (motion, laz-1105) merged c224336, main green (1105 Evidence). Deploy D3 launched: one sonnet (a6a619085f56b2074), brief docs/briefs/p11-d3.md, ABI 8 DLL into D:\\lazpy\\live\\host\\c2243364d8, PC tests of wave 3; the live install restage follows in the main loop.
- 2026-12-15 22:44 E2E check 3 fixed (32f7ee4): the phase 12 test app leaves a second copy of 0x0BADF00D in its heap (0x8007ab0), so the check now wants the ELF symbol among at most 4 hits. Mac `E2E: 8/8 PASS` (runs/p11/close/mac-e2e2.log), PC `E2E: 8/8 PASS` twice (runs/p11/close/pc-e2e2.log). PC live install restaged to 32f7ee4 with host DLL 05b43d3157 (`stage: ok sha=32f7ee4bc8 host=2a5b5bda core=cf1319aa`, runs/p11/close/pc-restage.log); 3DP told. Mac full suite running in worktree .claude/worktrees/p11-full at 32f7ee4.

## Pointers
- docs/research/feature-gap.md "Top 15 gaps to build, ranked" and the per-area tables.

## Lessons and notes
- Cheats through the libretro API are a no-op in this core; only the cheat file can work (cited in the research).
- 2026-12-15 09:41 (measured) A lane that hands back while its own background gate still runs gets its second hand-back
  refused; the result reaches the main loop only through its report file. Briefs now say: hand back once, after the gate.
- 2026-12-15 09:41 (measured) The pre-commit storage check also runs on merge commits: a lane report that appears in /tmp
  while a merge is staged blocks the merge commit. Map each lane report as soon as the lane hands back.
- 2026-12-15 09:41 (measured) A worktree without the dl/ link fails every boot with BootError "cannot load MoltenVK" (runners.md).
- 2026-12-15 09:52 (measured) The test app's guest tick field s= depends on the app's own code, not only the host: any test app change shifts it. A golden baseline must pair the old host with the new app.
- 2026-12-15 (waves 2-3, D2): a lane that covers several items moves ALL of them to in-progress at launch (1102 sat in
  not-started while L1 built it). The storage check refuses a commit while a new /tmp report is unmapped, and also
  refuses a row whose file does not exist yet ("in-use path gone"): map a report when it lands, never ahead.
  `storage_check.py --unuse` needs the path in in-use.tsv first (add the row, then unuse, delete, drop). Never merge into
  the main checkout while its fast tier runs there: wait, then merge. Merging is not deploying: D2 built the ABI 7 DLL
  (D:\lazpy\live\host\ebbb875f34, sha 824639442c313053e86430f1fa8351c24cbd04390b4e0fa7cad66d791e2d698f), but the live
  install still runs 8778ea7b68 until the restage. L7a raised the live protocol to 3, which is Python only (the DLL is
  unchanged since ebbb875f34), so the restage stages current main with that DLL.
- 2026-12-15 (D2 restage, measured): `stage_live.py stage --out DIR` refuses a non-empty DIR ("is not empty"), and a
  chained `&& ... locked-install.sh` does not run, but a `;`-chained one re-uploads and installs the OLD stage
  ("ok sha=<old>"): move the old stage/ out first and check the installed sha against main. Read back
  D:\lazpy\live\live.env.json to confirm. Over ssh from PowerShell, `cmd /c "...live.cmd live list 2>&1"` returns 101 with
  no output (quoting); `cmd.exe /d /c D:\lazpy\live\live.cmd live list` works; the verb needs the `live` prefix.
- 2026-12-15 (merge gate, measured): test_p11_app_live and test_p11_motion_live write runs/p11-app and runs/p11-motion
  in the main checkout by default (LAZ_P11_RUN_DIR overrides); the storage check then refuses every commit until they
  are cleared: set LAZ_P11_RUN_DIR to a scratch folder in main-loop gates (lane F fixes the default).
- 2026-12-15 (storage map, measured): a row for a path not made yet fails the check ("in-use path gone"): add the
- 2026-12-15 19:25 R (opus as-built review of phase 11, 2bdfb6a..7028228308) launched: ad407ae8e44cb7261, brief docs/briefs/p11-R.md, report /tmp/libazahar-py-p11-R-report.md (moves to docs/reviews/phase-11-as-built.md).
- 2026-12-15 19:32 R handed back: SHIP WITH CHANGES, no blockers (docs/reviews/phase-11-as-built.md). Majors: default search leaves out the stack (memory.py:35); search builds every hit before limit (memory.py:351/:372; 32 MiB zeros 8.4M hits 2.1 s ~483 MB); reset's host claims have no committed test (gate.py asserts end in `or True`). 12 minors, all the known lane F notes real. No re-check needed (no blocker). 19:33 lane F launched as two sonnets in parallel: part a p11-fix (a4fe280799c2b156a, Python/docs: F1 F2 F4 F6 F9 F11-F14) and part b p11-fix2 (a18a7e7eb665ff7df, reset live test, hook rename, ABI Y rows, ssh check poll: F3 F5 F7 F8 F10 F15); briefs docs/briefs/p11-fix-a.md, p11-fix-b.md.
- 2026-12-15 19:49 lane F merged: part a p11-fix (7 commits 91a348e..44a07ce; F1 F2 F4 F6 F9 F11-F14; planted faults all RED, F14 after moving its test to the 128 MiB window; F13 is a C fake-core test build/test-savedrain under make test-host; F9: the cli teardown ran `list`, not a verb, so it never killed anything) then part b p11-fix2 (fd78dbc, 60d260f, 455ef51; F3 F5 F7 F8 F10 F15; test_reset_live.py five tests; layout table 172 rows; planted faults all RED). Main gate c00a7c2 at load 16-17: "test-host: 308088 checks, 0 failed", "test-savedrain: 0 failed"; fast "839 passed, 17 skipped, 156 deselected"; under the Mac lock 10 live files "35 passed, 3 skipped" (skips: the 10-reset RSS and raw-state RSS gates, load 22-24, deferred to D4/quiet; stock-core compare). Open: the RSS gates at load < 10; Windows halves (holder leak, savedrain) in D4. Worktrees, branches and run folders removed.
- 2026-12-15 20:43 final D4 launched: one sonnet (a17379b53c3e277ef), brief docs/briefs/p11-d4-final.md (DLL from main a4f499f, layout 172 rows, full suite on the PC, reruns the load-sensitive m4 test alone if it fails).
- 2026-12-15 20:44 Mac full suite (slow included, LAZ_REQUIRE_EMULATOR=1) started in the background under the Mac lock (main loop). tests/p11_e2e.py did not exist: E2E script lane launched, one sonnet (a0be321b22de6f124), brief docs/briefs/p11-e2e.md, worktree p11-e2e.
- 2026-12-15 20:53 Mac full suite (main 722605d, slow included, LAZ_REQUIRE_EMULATOR=1, 20:43-20:53, load 9-13): "1 failed, 974 passed, 34 skipped, 3 errors in 597.21s". Errors: three lazpy.2-vs-lazpy.3 tests need LAZ_CORE_OLD=runs/p9/core-lazpy2/... (setup only). FAILED test_raw_state_live::test_raw_cycles_do_not_leak: "peak rss growth over 100 raw cycles: 276.6 MB" (limit 20 MB; the gate skips at load >= 10, so it had not run since L2b). Rerun started.
- 2026-12-15 20:55 E2E script merged (397d405; lane a0be321b22de6f124, commit a091ae6): tests/p11_e2e.py, 8 checks; Mac "E2E: 8/8 PASS" twice; planted wrong cheat word -> "E2E: 7/8 PASS", exit 1. Deviation: check 3 asserts both frame-counter addresses among at most 8 hits (the app's hooks add frame words). Outputs runs/p11-e2e/mac (25 MB, mapped). Fast gate in lane "842 passed, 16 skipped"; test_p11_e2e_cli "2 passed" on main.
- 2026-12-15 20:59 Raw-state leak confirmed: test_raw_cycles_do_not_leak reruns alone on main 722605d gave 467.8 MB (load 8.96) and 415.1 MB (load 9.66) over 100 raw cycles, limit 20 MB (L2b measured 10.6 MB at e608d66; the test skips at load >=10 so it never ran in between). Lane p11-rawleak (af634420f0a12b421, brief docs/briefs/p11-rawleak.md) bisects and fixes.
- 2026-12-15 21:15 Final D4 on the PC (a17379b53c3e277ef, main 05b43d3157, 20:42-21:15): "test-host: 308097 checks, 0 failed"; "LAYOUT check_layout passed; host abi 8 python abi 8 n_fields 172"; DLL D:\lazpy\live\host\05b43d3157\libazhost.dll sha256 2a5b5bda5e83f4d05bb32483b75a364884939eddb311e0daca0d4ce80749238d. Full suite "1 failed, 955 passed, 34 skipped, 21 errors in 1485.54s" (RSS gates ran); 19 errors were the probe app not shipped (rerun with it: "1 failed, 30 passed, 2 errors", the 2 need LAZ_CORE_OLD). Real failure: test_live_teardown::test_a_stopping_holder_and_its_child_are_killed 4/4 on PC (new lane F test, Mac green); one real-session holder from test_d_wait_timeout_is_exit_120 left running (the agent's own, killed). The load-sensitive test_k passed 4/4. Lane p11-winreap (a6301d155e29aadbe, brief docs/briefs/p11-winreap.md) fixes the Windows teardown. Report docs/reviews/p11-d4f-report.md.
- 2026-12-15 22:00 Windows teardown merged 6b9ea35 (lane a6301d155e29aadbe, 21:16-21:59, commits 9eca4f1 a9f5f9b). Cause 1: a venv python.exe on Windows is a launcher, so the holder tree is 4 deep; reap killed parents first, a launcher's death took its child, the later os.kill raised OSError and was skipped (probe "reap signalled: [19504, 2476] missing: [9888, 14420]"). Fix: descendants keeps only children created at/after their parent (GetProcessTimes), reap ends deepest first and raises on a refused kill of a live pid. Cause 2 (leaked test_d holder): conftest ran a bare powershell (not on PATH under cenv.sh), swallowed the error, gated on holder.lock; now full path, gate 'no end.json', raises. Planted faults RED x3. PC teardown+session "19 passed in 20.01s"; PC test-host "308097 checks, 0 failed"; PC full "3 failed, 977 passed, 33 skipped, 3 errors in 1354.20s" (3 load flakes: 3 passed alone twice; 3 errors LAZ_CORE_OLD); lane Mac fast "828 passed, 33 skipped, 155 deselected". Report docs/reviews/p11-winreap-report.md. Main gate after merge: Mac fast "843 passed, 18 skipped, 156 deselected" (22:00-22:08, load 75-90).
- 2026-12-15 22:26 Raw-state growth is NOT a per-cycle leak (lane af634420f0a12b421, 20:59-22:24): the raw state is 208201 bytes; peak RSS (a high-water mark) steps up once while the core settles, then stays flat (probe on main: boot 532 MB, save 970, load 1069, cycle 1 1236, cycle 2 1476, cycles 3-15 1476.1; another run +188.5 MB by cycle 10 then flat to 100); e608d66 shows the same shape, so no bisect; host/state.c:627 and _worker.py:102-110 free their buffers. Step size 85-467 MB, grows with load. Fix merged 2d7b474 (cc45279, test only): warm up until the peak holds for 3 cycles (max 30), same 100 cycles and 20 MB limit. Planted 5x copy in _op_raw_save -> RED 211.7 MB. Lane test-host "308088 checks, 0 failed", fast "840 passed, 18 skipped, 155 deselected". Quiet-load gate never reached (Mac load 17-138); the deciding RSS runs go to the PC (lane p11-close ab9ccfecc908ac66a, brief docs/briefs/p11-close.md, with E2E on the PC). No C changed: PC DLL 05b43d3157 stays. Report docs/reviews/p11-rawleak-report.md.
- 2026-12-15 22:38 PC close (ab9ccfecc908ac66a, 22:26-22:38, main 2d7b474, DLL 05b43d3157 sha 2a5b5bda...): RSS gate 3/3 "peak rss growth over 100 raw cycles: 7.4 MB", "9.4 MB", "9.0 MB" (the growth question settled); teardown+session "19 passed in 19.34s"; E2E "E2E: 7/8 PASS" x3: check 3 "search 0xbadf00d gave ['0x123000', '0x8007ab0'], symbol 0x123000" (a second copy of the word; the PC ran the L0 test app). Mac E2E with the L0 app running to compare. Tests read build/libazhost.dll (LAZ_HOST alone is not enough). Report docs/reviews/p11-close-report.md.
  /tmp report row when the report exists, make runs/<phase>/<lane> before mapping it.
