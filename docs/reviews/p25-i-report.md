# Lane p25-i, part one (no emulator booted, no machine lock)

Commit (branch p25-i): e98976fa "phase 25 lane I part one: live rows L1 to L5, and the state test against lazpy.5".
Files: tests/python/test_p25_live.py (new),
.../tests/python/test_state_cores_live.py (modified).

## Lines, as printed (worktree, `python3 -m pytest`, both files)
- --collect-only -q: "18 tests collected in 0.37s"
- -q -rs, no core: "18 skipped in 0.29s"  (needs_core: .../dl/lazpy-core/azahar_lazpy_libretro.dylib is missing)
- -q -rs, LAZ_CORE and LAZ_CORE_OLD5 = lazpy.5: "18 skipped in 0.34s"  (17 "set LAZ_CORE to a lazpy.6 core"; the
  state test stopped earlier, at build/testapp.3dsx missing in the worktree)
- docs_check: PASS; status_check --strict-handoff: OK. Host built here with `make` (build/, untracked).
- The quiet-crash snippet, alone, without a core: a SIGSEGV after faulthandler.enable() gave exit 11.

## Part two environment (M = the main checkout)
LAZ_CORE=<new core, "lazpy" in its file name> LAZ_CORE_OLD5=M/runs/p25/core-lazpy5/azahar_lazpy_libretro.dylib
LAZ_P25_APPS=M/runs/p25/H LAZ_P25_RUN=M/runs/p25/i LAZ_P25_STATES=M/runs/p25/states
Without these the paths default to the worktree's own runs/ (apps fall back to build/).
The state test also needs build/testapp.3dsx in the tree it runs from (`make testapp`, or the H copy there).
Faults: LAZPY_FAULT=... `-k l1_` / `l2_` / `l3_` / `l4_` / `l5_`; L2 also LAZ_P25_ASLEEP=M/runs/p25/states/asleep.
A fault run writes under <run>/fault-<names>/ and never over the kept asleep state.

## Must go red
battery -> test_l1_battery; slider -> test_l1_slider; cheat -> test_l1_cheat; accept -> test_l1_sleep;
host fault H6 -> test_l1_code_write (no env var: rebuild the host); allow -> test_l2_allow_again;
power -> test_l3_power_home; mix -> test_l4_ramp; cube -> test_l5_list (test_l5_read goes red too: it takes the
face addresses from the list).

## Where the code differs from the plan
1. L1's order changed for the rewind check: saving an in-memory state breaks rewind's journal, so it is
   ready frame -> own values -> set -> back() -> own values again -> in-memory state -> set -> load -> ...
   The one point is from frame 1 (Rewind(every=100_000, keep=2)). No new boot.
2. Rewind also sees a log file the script cut short and breaks its journal, so L1 reads the log uncut until the
   back() check is done. After that each window empties the log first: a load does not take the file back.
3. L5 "a length that wraps" (0xFFFFFFFF) is refused by the Python check (_controls.Gpu.read), so it never reaches
   the host or the core. Both it and "one past" expect ValueError.
4. Not from this lane: docs/map/gen/targets.md is stale at 13061689 (target test-sleep-rule is missing);
   map_check fails on it. Not touched.
5. No docs/storage/in-use.tsv rows added: this report, /tmp/libazahar-py-p25-i-make.log, the worktree's build/
   and M/runs/p25/i/ (empty so far).

## Guesses that only a real run can settle (do not loosen without saying so)
- L5 depth: viewport (0,0,240,400) and format D16.
- L4 ramp: exact bytes from the first sample after the unmute; if the core's audio queue still holds muted samples
  on a GOOD core, this shows as a difference at sample 0. Level thresholds in mute and after_sleep.
- L1 cycles: 4481136 a frame, within 1 %.
- L2: the app is below its frame 120 after reset + 60 frames (the test asserts it).
- L1 asleep state is saved under rewind, about 30 frames after the lid closes.
