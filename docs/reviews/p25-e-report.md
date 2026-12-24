# Phase 25 lane E: drain, slider, steps, cycles, cheats. Verdict: DONE (compiled and patch-checked; not built, not booted)

Branch p25-e (worktree .claude/worktrees/p25-e), tree clean, not pushed:
- fb3c5efe core: patch 0031, the drain without a save (lazpy_drain)
- c6313dd6 core: patch 0032, the 3D slider while running (lazpy_slider)
- c4fe2a51 core: patch 0034, the step counter (lazpy_steps)
- 74c78e70 core: patch 0035, the cycle counter (lazpy_cycles)
- 5fe57bf4 core: patch 0038, cheats on and off (lazpy_cheat_*)

## Exports to add to core/EXPORTS at the join (7, all return int)
drain lazpy_drain
slider lazpy_slider
steps lazpy_steps
cycles lazpy_cycles
cheat lazpy_cheat_count
cheat lazpy_cheat_get
cheat lazpy_cheat_set

Fault names: slider, cheat.

## Check lines (word for word)
-fsyntax-only with A's flags.make, my tree, no precompiled header, LAZPY_FAULTS 0 and 1:
    faults=0 src/citra_libretro/citra_libretro.cpp: rc=0 stderr_lines=0
    faults=1 src/citra_libretro/citra_libretro.cpp: rc=0 stderr_lines=0
    faults=0 src/citra_libretro/lazpy/slider.cpp: rc=0 stderr_lines=0
    faults=1 src/citra_libretro/lazpy/slider.cpp: rc=0 stderr_lines=0
    faults=0 src/citra_libretro/lazpy/steps.cpp: rc=0 stderr_lines=0
    faults=1 src/citra_libretro/lazpy/steps.cpp: rc=0 stderr_lines=0
    faults=0 src/citra_libretro/lazpy/cycles.cpp: rc=0 stderr_lines=0
    faults=1 src/citra_libretro/lazpy/cycles.cpp: rc=0 stderr_lines=0
    faults=0 src/citra_libretro/lazpy/cheats.cpp: rc=0 stderr_lines=0
    faults=1 src/citra_libretro/lazpy/cheats.cpp: rc=0 stderr_lines=0
    faults=0 src/core/hle/service/ptm/ptm.cpp: rc=0 stderr_lines=0
    faults=1 src/core/hle/service/ptm/ptm.cpp: rc=0 stderr_lines=0
A's flags carry -w. A second pass without -w and with -Wextra showed no warning line pointing into my files or ptm.

Patches, `patch -p1 --forward --batch --fuzz 0` on a fresh copy of SRC: each of 0031, 0032, 0034, 0035, 0038 alone
rc=0; all five in name order rc=0, and the result equals the compiled tree (the one later edit, a comment line wrap in
cheats.cpp, was recompiled and re-applied).
0034 also applies (rc=0) on lane B's ptm.cpp/ptm.h as they stood, uncommitted, during my run.

    PASS exports: the .def of the patch series exports the 21 names of core/EXPORTS
    docs_check rc=0
    status_check: OK: 148 status files, 742 ledger rows each claimed once, entry file and page current

## Choices inside the brief
- Step values are `inline s32 lazpy_steps_total / lazpy_steps_per_hour` at the top of ptm.h (not globals in ptm.cpp),
  so no edit of mine lands near lane B's lines.
- lazpy_steps refuses per_hour above 65535 with -3 (the history holds 16 bits an hour). The host's azh__steps_ok only
  checks >= -1, so such a value reaches the core and comes back as bad value. P1/P2 and USING should say 0..65535.
- lazpy_slider(-1) gives back the factor_3d in force at the first lazpy_slider call (the option's value).
- lazpy_cheat_set treats any non-zero `on` as on (the host checks 0/1).
- No "Modified by" lines added to Azahar's files (0026 has them).

## Unproven
- No build and no boot: linking (the glob taking the four new files, the exports once listed), the Windows/MSVC and
  Linux compiles, and every behaviour. L1 (slider, steps, cheat, cycles) and test_raw_state_live.py (drain) are the
  planned proofs. No fault was planted or run.
- I know of no planned row for the step history, or for lazpy_drain's -5 and -2 answers from the real core.

## For the main session
- Add a docs/storage row for this file (/tmp/libazahar-py-p25-e-report.md); I did not edit the map.
- runs/p25/e/ is empty (both source copies, two test copies and my scripts deleted).
- The p22 worktree, this session's start folder, disappeared during my run; I did not remove it.
- Text for core/README.md's patch list: 0031 drain without a save; 0032 3D slider while running; 0034 step counter;
  0035 cycle counter; 0038 cheats on and off.
