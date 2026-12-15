---
id: laz-1009
title: lazpy
order: 1009
kind: step
parent: laz-1000
page: -
hours: -
---
# Live save-state and load-state on a big SD

## What it is
A live `save-state` copies the whole SD folder (host/state.c ~230-360, <path>.sd/), and its wait is fixed at
`timeout + STATE_EXTRA_S` = 40 s (python/libazahar/emulator.py ~635). With a 1.1 GB SD on the PC's D: drive the copy
outlasts it: `HostTimeout: save_state timed out after 40.0 s`, then the session ends `ended:timeout`. Fix: the
state wait scales with the SD's bytes (a measured D: copy rate), `live save-state` / `load-state` take `--timeout`,
the reply's `sd_bytes` and USING warn that each state costs the SD's size on disk. Also: `tools/live_remote.py put`
resolves relative local paths.

## Exit gate
Fast tests for the scaled wait and the flags; a PC check that a save-state with a ~1 GB linked SD file succeeds and
load-state restores it; USING updated.

## Evidence
- 2026-12-15 06:58 the requester's report: two PC sessions (SD ~1110 MB each per `live list` size_mb, 3127 and 5049 frames)
  ended `ended:timeout` on save-state; everything else, cstick indoors included, worked; `put` needs absolute paths.

- 2026-12-15 07:03 the requester: the big file is a ~512 MB read-only game file passed with --sd-link (the rest: a ~7 MB .3dsx, settings, a 512 KB save via --sd-file); 1110 MB likely had it twice (linked + inside a seed). Brief docs/briefs/p10-S.md written: Windows hard link of multi-link files in snapshot/restore, SD-scaled wait, --timeout, relative put, tests that stop their holders.
- 2026-12-15 07:03 main: 176 fakeholder.py processes found on the Mac (52-74 min old, only the main thread left: the pre-F1 watchdog died when _end raised, F1 m3 fixed that); a repro with current code ends both a kept and a deleted-dir holder on idle. 153 stuck ones (over 35 min) stopped; ours, started by this project's test runs.

- 2026-12-15 08:12 merged fd327b4 (lane agent a12fea138fe58593a, 7 commits): Windows hard link of multi-link files in SD snapshot/restore (win_sdcopy.c), wait = timeout + 10 s + one-link bytes / 20 MB/s, `--timeout` on live save-state/load-state, `sd_linked_bytes`, relative paths in `put`, an autouse fixture that stops each test's holders, m4 test timing (the guard was right). Gate: Mac `test-host: 308016 checks, 0 failed`; PC `test-host: 308025 checks, 0 failed`; PC fast `633 passed, 26 skipped, 122 deselected`; Mac fast `1 failed, 641 passed` (test_a_do_longer_than_the_idle_limit, fails at baseline under load too); Mac live slow files BootError at load >100 (baseline too, unproven). PC proof, 1 GB --sd-link: OLD DLL save 24.7 s / load 47.7 s / 1024 MB per state; NEW DLL save 0.7 s / load 1.3 s / 0 MB. 6 planted faults RED. Left: deploy the new host DLL to the PC live install (it still points at deploy-py-0bc0268abc's DLL).

- 2026-12-15 08:18 PC deploy (lane agent ac75d7a73d394a85b): fadead6103 built on the PC, `test-host: 308025 checks, 0 failed`, DLL D:\lazpy\live\host\fadead6103\libazhost.dll sha256 5de136789fa324178cf439dd36b4149715ad3cf88db2267beb07291ac618f7ab; 1 GB --sd-link proof on it: start 4.1 s, save-state 1.4 s, load-state 2.2 s, all exit 0. Live install restaged 8778ea7b68 host=5de13678 (install.sh repointed); smoke with a 20 MB --sd-link file put by a relative path: save-state 0 with sd_linked_bytes 20971520 of sd_bytes 20973735, load-state 0, stop 0.

## Pointers
- Plan risk R9 (`docs/plans/phase-10.md` section 8): states on the PC copy linked files.
- Later, a host change (not this step): the snapshot hard-links the SD's linked read-only files instead of copying them.

## Lessons and notes
- Measured 2026-12-15 (PC, NTFS): a state's SD copy of a 1 GB file takes ~25 s to save and ~48 s to restore; a hard link of a file that already has >1 link (what --sd-link makes) takes under 1 s and no disk. The Mac never had the problem: copyfile CLONE on APFS.
- The live stage (stage_live.py install) points at a fixed host DLL path; a host C change reaches the PC only after a new DLL is built there and install.sh's --host-dll/--host-sha are changed. Merging is not deploying.
- Mac load ~100-120 (other sessions' jobs) makes the live slow files fail with BootError at the load warning and breaks timing tests at baseline; check `uptime` and rerun when load is low before calling a red gate.
- The leak fixture's Windows branch can miss a holder that is still booting (one left, killed by pid); Windows process listing via WMI needs no embedded double quotes.
- Tests in test_live_recipe.py (and others) start live sessions and never stop them; each holder then lives its 30 idle minutes (the LAZ_LIVE_IDLE_S seam is stripped without LAZ_LIVE_TESTING). Before F1's m3 fix a holder whose tmp dir pytest had rotated away lost its watchdog thread and lived forever (measured 2026-12-15: 176 left).
- Measured 2026-12-15 on the PC: a ~1.1 GB SD makes a live save-state exceed the fixed 40 s wait (30 s timeout + 10 s
  STATE_EXTRA_S); the session is ended, not just the reply.
