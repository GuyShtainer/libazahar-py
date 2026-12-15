---
id: laz-1104
title: lazpy
order: 1104
kind: step
parent: laz-1100
page: -
hours: -
---
# In-memory save and load state

## What it is
S-M host+Py: state to and from a bytes buffer for fast branching and RL environments; base for rewind. (rank 5 of the inventory's top 15.)

## Exit gate
Set by the phase 11 plan.

## Evidence
- 2026-12-15 07:23 filed from docs/research/feature-gap.md (laz-1010).
- 2026-12-15 09:41 wave 2 lane started (brief docs/briefs/p11-host7b.md).
- 2026-12-15 10:18 L2b merged e608d66 (lane adaba0b..b991479, ABI stays 7): lane test-host 308061 checks 0 failed, fast 703 passed, make check rc 0; live 2 passed 1 skipped (load_raw_state then 60 frames equals the load_state file route: frame_total, PNG hashes, log lines); planted faults RED: ABI in header, cut buffer, other app, counters not restored; SURVIVED: save drains twice (test app drain runs 0 frames, needs an app whose drain runs frames). After merge on main: test-host 308061/0 failed, fast tier 740 passed 16 skipped. 100-cycle RSS gate deferred to D2 (load 56-95). Report /tmp/libazahar-py-p11-host7b-report.md.
- 2026-12-15 11:02 done: D2 on the PC (main ebbb875f34, DLL D:\\lazpy\\live\\host\\ebbb875f34, sha 82463944...): test-host 308070 checks 0 failed; check_layout passed (host abi 7, python abi 7, 165 fields); PC not-slow tier 745 passed 27 skipped; the 17 phase 11 test files with slow 225 passed 1 skipped (no lsof on Windows); 100 raw save/load cycles +10.6 MB of 20 MB (test_raw_cycles_do_not_leak; its load check now guarded for Windows).

## Pointers
- docs/research/feature-gap.md (rank 5 and its area table, with citations).

## Lessons and notes
- None yet.
- 2026-12-15: the "save drains twice" planted fault SURVIVED: the test app's drain runs 0 frames (file route k is 0 too),
  so a second drain changes nothing visible. Catching it needs an app whose drain runs frames. The app hash is taken once
  at boot; an app file rewritten after boot is not rehashed.
