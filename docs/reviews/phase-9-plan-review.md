# Phase 9 plan review (rev 0)

Reviewer: opus, adversarial, read-only, 2026-12-03. Reviewed `docs/plans/phase-9.md` rev 0 against the repo at
da34838, the laz-900/833/829 item files, and the pinned core source. Source line numbers below are from our unpacked
build tree `dl/azahar-src/build-src/azahar-unified-source-2126.2/src/` (written `src/` below). That tree has patches
0000-0011 applied, but none of them touch the files cited here. Nothing was built or run, and no key-bearing file was
opened.

## Verdict: BLOCK (revise, then build)

Two findings block building. B1: the core claim of X1 ("zero jitter") does not follow from the design as written,
and its gate cannot catch the case where it fails. B2: rev 0 contradicts two of Guy's recorded answers (no Docker; hold
the release until the leak is fixed), and those answers change the structure of the plan, not just its wording. The
rest of the plan is sound and the scope earns its place. A rev 1 that applies B1, B2 and the majors can go to the
builders without another review.

## Findings

### B1. blocker: "zero jitter" depends on when the guest reads input, and the gate cannot fail on it
- Plan: section 2, X1 (b), lines 75-80; the X1 gate in step 904, line 127; the X1 row, line 45 ("zero jitter").
- Evidence:
  - The HID poll period is `BASE_CLOCK_RATE_ARM11 / 234` (`src/core/hle/service/hid/hid.h:342`), about 4.27 ms, so
    there are 3-4 polls per 16.7 ms frame.
  - IR_RST polls at `msToCycles(update_period)` with a period the guest chooses (`src/core/hle/service/ir/ir_rst.cpp:144,
    156`).
  - VBlank is a CoreTiming event that signals PDC0/PDC1 and then presents the frame (`src/video_core/gpu.cpp:488-497`),
    and `retro_run` loops until a frame has been submitted (`src/citra_libretro/citra_libretro.cpp:295`).
- The rule as written: each poll at time t takes the scripted state of "the frame whose VBlank is the first after
  t + P" (P is the poll period). Under that rule, the polls of one frame interval do not all carry the same frame:
  - Polls early in (V(N-1), V(N)) take frame N.
  - The last poll before V(N) (the one with t + P > V(N)) takes frame N+1.
  - So frame N's state is visible only in the window [V(N-1)-ish, V(N) - up to P).
- What follows from that:
  - A guest that reads HID late in its frame sees the next frame's state, depending on phase. That is the case for a
    heavy scene, or a 30 fps app whose input read comes after rendering (Gen3D's voxel world is the likely case).
    Late means more than about 12.4 ms after VBlank for the pad, and more than (16.7 - period) ms for IR_RST.
  - If the guest picks an IR_RST period of 16.7 ms or more, some frames get no IR_RST poll at all, and a one-frame
    change of ZL/ZR or the C-stick can be lost entirely.
  - The plan's sentence "the last poll before VBlank N always carries frame N's state" also contradicts its own
    formula.
- The gate: the test app reads input right after `gspWaitForVBlank`, so the gate cannot fail in the late-read case.
  "Zero jitter" would then be frozen into the 1.x promise at v1.4.0 without being proven.
- Fix:
  1. 902 replaces the rule. Each poll takes the state of the frame of the **last VBlank at or before now**. The patch
     also writes one pad/touch entry and one IR_RST entry **at the VBlank tick**, ordered before the PDC0 signal (a
     hook in `GPU::VBlankCallback`, or an event scheduled at the same tick). Then every read in (V(N), V(N+1)) sees
     frame N, whatever the read time and the guest's IR_RST period.
  2. The note also covers what that extra entry does to the ring index and to `index_reset_ticks` (hid.cpp:276-279,
     309-312), and to the circle-pad average.
  3. The gate gains a late reader: the probe app (905) reads HID and IR_RST at three fixed offsets after VBlank (about
     0, 8 and 15 ms, by busy-waiting on `svcGetSystemTick`), and starts IR_RST with a period of 20 ms in one run. The
     gate needs zero jitter at every offset. A planted fault (the rule moved back to "t + P") must make the 15 ms
     offset go RED.
  4. If 902 keeps rule (b) as written, the promise must name the read window ("guests that read input within N ms
     of VBlank") instead of saying "zero jitter".

### B2. blocker: rev 0 contradicts Guy's recorded answers
- Plan:
  - Docker: 908(a) line 131, Q2 line 197, risk 4 line 185, section 6 line 175. The PC gates of 904 and 906 (lines
    127, 129) take their DLL from the Docker build.
  - The leak: Q3 line 198, section 2 line 101 ("v1.4.0 ships without L1"), step 906 line 129 ("Not found in 3 h:
    the xfail stays"), risk 3 line 186.
- Evidence: `docs/status/lazpy/1-in-progress/900-phase-9-plan.md`, Lessons and notes, Guy's answers word for word:
  - Docker: "No, use the PC or GitHub".
  - The leak: "Hold the release".
  - The branch: "Yes, branch p9 only".
- Fix:
  - Remove 908(a), Q2 and risk 4. Re-plan every Windows dev-core need (the X1 PC gate, the L1 ladder, each candidate
    leak fix) as `core-win64.yml` rounds on p9, or price a native MSYS2 core route on the PC as a new build route (M3).
  - Make L1 an exit condition of v1.4.0: no "ships without". Add a checkpoint for Guy after a fixed number of hours
    (say 4 h of search), with what was ruled out, so the hold is a decision he makes rather than an open-ended loop.
  - Remove Q2 and Q3 from section 8, and record Q1 as answered.

### M1. major: the release cores are built before the patch set is final
- Plan: step 903 (line 126) builds the Mac lazpy.3 core with patches 0012, 0014 and 0015. Step 906 (line 129) adds
  patch 0013 later. Step 908(b) (line 131) dispatches "after 903 and 906 merge", but the merging happens in 909 (line
  132). The opus as-built review of the patches is in 909, after both release cores are built. 911.7 (line 151)
  allows wording fixes after the audit.
- Evidence:
  - `tools/build-core.sh:82-84` keys the build tree on a hash of every patch.
  - `build-core/build.inputs` records each patch's sha256.
  - mkrelease builds from `build-core/`.
  - So the 903 core can never be the release core once 0013 exists, and any review or audit edit to a patch (the
    headers in 0000 included) makes both the attested DLL and the Mac dylib stale.
- Fix: split dev cores from release cores.
  - Lanes use dev builds.
  - After 909's as-built review of the **patches only**, the patch set is frozen and any legal wording in the patch
    headers is checked then.
  - Only then do the one Mac release build (in the main tree) and the one `core-win64.yml` release dispatch run.
  - State that nothing under `core/` changes after that, or both cores are rebuilt.
  - Fix the 908(b)/909 ordering.

### M2. major: the new core exports are missing from five exact-set lists
- Plan: 903's gate "`gate_f2 --only keyblob,symbols` PASS" (line 126); 908's "exports include `lazpy_exact_inputs`"
  (line 131). E1 also needs at least one new export (to arm the hook and read the record), but no line names it.
- Evidence:
  - `tests/gate_f2.py:255` (`LAZPY_EXTRA`, exactly four names) and `:319` ("the 25 retro_* names plus the N lazpy_*
    names").
  - `tools/release_check.py:69` (`EXPORT_EXTRA`).
  - `.github/workflows/core-win64.yml:280` (a fixed tuple of four names).
  - `src/citra_libretro/libretro.osx.def` (each export patch appends to it, for example 0006 around its line 84).
  - `docs/map/runners.md:106` (the Windows export list).
- Consequence: 903's own gate goes RED on a correct core, and the CI load test checks only the old four names.
- Fix:
  - 902 lists every new `lazpy_*` symbol.
  - The core9 lane updates all five places, and tests/gate_f2_pe.py if it lists names.
  - A planted fault (a missing `.def` line) must make `symbols.ours` go RED.
  - All of this lands on p9 before any 908(b) dispatch.

### M3. major: Windows iteration cost, and the hours
- Plan: section 6, lines 156-176 (12.9 h, range 9.4-22); 906's "sonnet 0.5, main 0.8".
- Evidence:
  - With Docker refused, the only Windows core route is CI. `tools/build-core-win64.sh:2-3` is "a mingw-w64 cross
    build on Debian or Ubuntu", and `core-win64.yml:20` runs on `ubuntu-latest`.
  - The leak is Windows-only (laz-829), so every candidate fix, and rung 3's "dev DLL map", needs a CI round. Per the
    plan's own grounding (line 160) that is about 1.5 h of main loop and about 2 h unattended, plus one expected-green
    push each.
  - `core-win64.yml` strips the DLL and produces no map, so rung 3 also needs a workflow change (an unstripped or
    `-Wl,-Map` artifact that still passes the leak-check job).
  - Actuals: phase 7 had its main loop estimated at 4.2 h against 13.1 h taken; phase 8 took 18.65 h in all
    (hours.tsv: 8 + 8a + 8b + 8c + 8d).
- Fix:
  - Price at least three CI rounds: an X1 PC check, one or two leak candidates, and the release.
  - Add the workflow change for rung 3.
  - Re-range the total to about 18-30 h, with the leak search as an open item behind Guy's checkpoint (B2).
  - State that each round needs a push to p9.

### M4. major: core builds collide and every patch iteration is a full build
- Plan: lanes core9 and leak9 both build Mac cores (lines 114, 117); 903 runs `--detach` in a worktree.
- Evidence:
  - `tools/build-core.sh:82-110`: any change to the patches deletes `dl/azahar-src/build-src` (`rm -rf
    "$BUILD_SRC"`), unpacks again and applies the patches, and the configure uses LTO (`build.inputs` cmake line,
    `-DENABLE_LTO=ON`). So each X1 or L1 iteration is a full build of 1-2 h.
  - `dl/` is ignored, so a worktree has none. Linking it shares one `build-src`, which a second lane's build wipes,
    and `mknotices --tree` reads that same tree at release time.
  - `build.pid`, `build.exit` and `build.inputs` sit in `build-core/` of whichever root runs the build.
- Fix:
  - Dev iteration happens in a scratch root (`LAZ_ROOT`, its own `dl/` copy or `build-src`) with `LAZ_CORE_LTO`-style
    LTO off and incremental `cmake --build`.
  - One core build at a time, under the Mac lock, which a detached build must release when it ends.
  - The release Mac core is built only in the main tree, after M1's freeze.

### M5. major: E1's claims and gate
- Plan: E1 row, line 49 ("the single `MemorySystem::UnmappedAccess` choke point"); 904's E1 gate, line 127;
  `MemoryFault(addr, pc, write, frame)`, line 92.
- Evidence:
  - CPU accesses do go through `UnmappedAccess` (`src/core/memory.cpp:569`, called at :626, :721, :776; the dynarmic
    callbacks are at `src/core/arm/dynarmic/arm_dynarmic.cpp:44-60`).
  - The HLE block paths have their own unmapped branches and never reach it: ReadBlock :191, WriteBlock :250,
    GetPointer :856, ZeroBlock :1170, CopyBlock :1229. These are the paths a bad pointer passed to a service takes.
  - The `pc` comes from `jit->Regs()[15]` (`arm_dynarmic.cpp:214-215`), which dynarmic does not update for each
    instruction inside a block, so it is not the faulting instruction.
  - The gate has no negative control. If ordinary homebrew or the loader touches unmapped memory at boot,
    `stop_on_fault=True` stops every run.
- Fix:
  - Word E1 as "CPU loads and stores", or hook the block paths too.
  - Document `pc` as "the JIT block's PC, approximate", or have the gate check it falls inside the probe function's
    address range.
  - Add a negative control on both machines: the main test app runs 600 frames with `stop_on_fault=True`, with no
    fault and the same log as without the flag.
  - Add a planted fault: the hook disabled makes the probe test go RED.

### M6. major: E2 has no gate
- Plan: E2 row, line 50; 903 (line 126) builds patch 0015; 905 (line 128) logs "svc 0x11's value". No step has an E2
  test, an expected value, a planted fault, or a run on the PC.
- Evidence: `src/core/hle/kernel/svc.cpp:2258` (`{0x11, nullptr, ...}`); the other gates are in step 904, line 127.
- Fix:
  - 902 fixes the return value (the running core's id, `system.GetRunningCore()`, 0 for the app core) with
    `file:line`.
  - Add a `test_svc11_live.py` (probe app) on both machines.
  - Planted fault: the handler returns 7, and the test goes RED.

### M7. major: branch pushes publish before any privacy or legal check
- Plan: Q1 (line 196) and 908(b) (line 131) push p9; 911.3 (line 144) needs host-bin on the candidate, which also
  means a push; the audit comes only at 911.7 (line 151).
- Evidence:
  - The repo is public, so a pushed branch is published: the new patches, the probe app and the docs.
  - `.github/workflows/test-windows.yml:7-9` runs on **every** push, so each p9 push is also a CI run that can go red
    and mail Guy. rules.md 4 and the global rule want checks before publishing.
- Fix: before each p9 push, run and record a pre-push subset:
  - `git ls-files` against the rules.md 1 stop list;
  - `release_check.py` check 13 (the key-bytes history scan) on the Mac;
  - a grep for home paths, emails and console identifiers;
  - `status_check.py --strict-handoff`.
- Also: say in Q1's record that each push triggers test-windows.yml, and never rebase or squash p9 commits after a CI
  build. `release_check.py:203` requires the built commit to be an ancestor of the tag.

### M8. major: the E4-E6 public API is not settled before the extras lane starts
- Plan: 902's question list (line 125) covers X1, ABI 6, E1, E3 and L1 only. The extras lane "runs first, with no
  core dependency" (line 176). E4 says "`watch`, `memory.read` and the CLI accept names" (line 130) but not where the
  ELF comes from (`Emulator(elf=...)`? a resolver argument? a `(str, words)` watch entry?).
- Evidence: every new name and argument freezes at v1.4.0 (line 36; `docs/USING.md:8-13`). Risk 7's guard (line 188)
  depends on 902 having decided these shapes.
- Fix: 902 writes the exact E4-E6 signatures and errors, and the main loop checks them against USING before the
  extras brief goes out.

### m1. minor: `--sd-seed` already exists
- Plan: E6, line 54 ("gains `--sd-seed`").
- Evidence: `python/libazahar/_cli.py:362`; `docs/USING.md:633`.
- Fix: drop it from E6.

### m2. minor: the PNG reader needs numpy
- Plan: E5, line 53 ("reuses the host-PNG reader", "no numpy").
- Evidence: `python/libazahar/images.py:71-73`. `_read_png` calls `_numpy()` first and builds a numpy array.
- Fix: split a stdlib decode (bytes and rows) out of `_read_png` and keep `compare` exactly as it is. Add a test that
  `stats` runs with numpy blocked from import.

### m3. minor: the exact path must map values like the normal path, and survive `load_state`
- Plan: section 2, X1 (b) and X2, lines 75-80 and 46.
- Evidence on value mapping:
  - The analog deadzone: `host/options-default.txt:30` (`citra_analog_deadzone=15`).
  - The touch float truncation (STATUS "Known limits", rows 63/125/126/127).
  - The circle-pad rounding (`hid.cpp:227-228`).
  - `citra_analog_function` (`options-default.txt:29` is `c_stick`, but the core's default
    `c_stick_and_touchscreen` also moves the touch pointer: `src/citra_libretro/core_settings.cpp:1197-1205`).
- Evidence on `load_state`: a load runs `Shutdown(true)` and then `Init` (`src/core/core.cpp:958-965`), which resets
  `service_manager`, `kernel` and `memory` (`core.cpp:786-803`). A table, flag or fault record kept in the HID or
  IR_RST service, or in `MemorySystem`, is lost on load.
- Fix:
  - 902 states that `exact_inputs=True` and `False` give the same guest values for the same script, apart from timing.
  - Put the table and E1's state in the libretro frontend (or another object that is not recreated).
  - Test it: run one batch after `load_state` with each flag.

### m4. minor: probe-app coverage on clones, and one binary for both machines
- Plan: 905 (line 128), "same frames on both machines" (line 127), 911.4 (line 145).
- Evidence:
  - No release ships the probe app (same as the tone app: `tests/data/allowed-skips/w7.txt` "no release ships it").
  - The Mac's system devkitARM has gcc 16.1.0 (r68), while the PC pin is r67.1 (`docs/map/runners.md:102`).
- Fix:
  - The w7 list gains the probe-test skips, each naming the PC lane evidence.
  - Build the probe app once with r67.1 and copy the same binary to the other machine; the cross-machine comparison
    needs one binary.
  - Add a live `NeedsLazpyCore` refusal test on a real lazpy.2 core (`LAZ_CORE_OLD`), and record where it runs.

### m5. minor: the OpenSSL hold must last until pre-push
- Plan: 901, line 124 ("no `brew upgrade` until the core build is done").
- Evidence: `tools/release_check.py:352-362` fails at `--pre-push` when the keg no longer matches `build.inputs`.
  `openssl@3` 3.6.5 is brew-pinned today.
- Fix: keep it pinned through 911.5, and record the pin in 901.

### m6. minor: E3 runs inside a constrained exit path
- Plan: 902 (line 125) asks only whether guest memory is still mapped.
- Evidence: `host/env.c:43-64`. The exit path runs inside a core callback during `retro_run` with "no stdio and no
  mutex", then `_exit`.
- Fix: 902 also states that the exit-time watch read takes no lock, makes no allocation and writes only to the
  `host.map` ring. 904 adds a test where the guest exits while a watch read is due.

### m7. minor: the archive planted fault is expensive and may not go RED
- Plan: 903 (line 126), "an archive change in a patch makes the fixture test RED".
- Evidence:
  - A planted core patch costs a full core build (M4).
  - Boost class versioning can accept an appended field, so the plant may stay green.
- Fix: plant on the input side instead (a fixture copy with one archive byte flipped after the zstd header, which must
  be refused), or fold the plant into a dev build that is being made anyway.

### m8. minor: the fixture fixed point is stricter than the promise
- Plan: line 37 and risk 2 (line 184).
- Evidence:
  - The promise says "a state may not load across core versions" (`docs/USING.md:13, 524`), and the v1.2.0 Windows
    rebuild alone broke loading of older states (STATUS "Known limits").
  - Only `runs/release-fixtures/v1.0.0` exists on the Mac.
- Fix:
  - 901 lists the fixtures on each machine.
  - The plan says what happens when a rebuild with no archive-touching patch still refuses an old Windows fixture
    (the same stop-and-ask rule).
  - Gen3D is told to remake its states either way.

### m9. minor: a concrete first suspect for the leak
- Plan: L1 rung 1, line 96.
- Evidence: a load is `Shutdown(true)` plus `Init` of the whole System (`src/core/core.cpp:958-965`). `Shutdown(true)`
  skips `app_loader`, `perf_stats` and `lle_modules` (`core.cpp:777-784`).
- Fix: rung 1 starts with what `Init` creates that `Shutdown(true)` leaves alive, or leaks through a `shared_ptr`
  cycle. That means host-side `Common::Event`, `ThreadWorker`, the renderer or scheduler threads, and the DSP HLE.

### m10. minor: two steps need a push but are not marked
- Plan: 909's "`test-windows.yml` on the branch" (line 132) and 911.3's host-bin dispatch (line 144).
- Fix: mark both "needs a p9 push (Q1)".

### m11. minor: privacy wording
- Plan: line 21 names Guy's other private work ("other work comes first").
- Evidence: the file is tracked in a public repo (`git ls-files docs/plans/phase-9.md`).
- Fix: say "other work on the Mac comes first". The `D:` paths already appear in runners.md and are low risk.

## The riskiest assumption

The riskiest assumption is B1: that a poll-time lookup gives zero jitter for every input kind. It is true only if
every guest reads its input soon after VBlank, and only if every IR_RST period is shorter than a frame. Neither holds
for the heavier scenes the sibling projects run. The fix moves the frame boundary to the VBlank tick itself and proves
it with a late reader and a long IR_RST period. Until 902 shows that design (or the promise names the read window),
the X1 claim should not be frozen into 1.x.
