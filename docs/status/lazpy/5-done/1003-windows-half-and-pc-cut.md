---
id: laz-1003
title: lazpy
order: 1003
kind: step
parent: laz-1000
page: Windows half and PC cut (lane p10-pc, L2)
hours: -
---
# Live session on the Windows PC over ssh

## What it is
Detached holder on Windows by L0's route, named pipes, D: sessions, hard-linked game file, ALONE marker, live.cmd for the requester.

## Exit gate
The lane's gate in `docs/plans/phase-10.md` section 5 L2 (rev 1).

## Evidence
- 2026-12-15 05:02 part 1 (acd3fbd30230d41b9) PARTIAL: branch p10-pc 9e552b6..08d4b66, Mac suites pass, 3 planted faults RED; PC gate, 35-min check, PC faults, copy-sd, cleanup left; slot-HANDLE bug in Holder._end on Windows. Part 2 brief dd044f8, builder a0385407c1279e785.
- 2026-12-15 05:53 part 2 (a0385407c1279e785) DONE, merged 835c27a (branch tip 6a58f68): PC fast a 545 passed/51 skipped, b same; PC slow 8 passed; `ssh-check: ok route=a start=6.5s do=2.3s survive35m=yes do35=ok stop=clean gone=yes route=b=ok idle=ended`; `stage: ok sha=6a58f6856e host=8194f28b core=cf1319aa`; copy-sd over scp byte-equal (3473 B); planted faults RED; Mac fast tier on merged main `580 passed, 16 skipped, 122 deselected`. Report /tmp/libazahar-py-p10-pc2-report.md.

## Pointers
- Plan section: `docs/plans/phase-10.md` section 5 L2
- Brief: `docs/briefs/p10-L2.md`, part 2 `docs/briefs/p10-L2b.md`
- Review: `docs/reviews/phase-10-plan-review.md`

## Lessons and notes
- Without DETACHED_PROCESS (ROUTE_A_FLAGS=0) the console guard fires first: `ended during boot: console` at 1.3 s (measured 2026-12-15).
- The worker carries a hidden conhost.exe (CREATE_NO_WINDOW in _client.py); the holder has none and no top-level window exists; test_live_windows allows it under the worker only.
- scp refuses `user@host` when the user name has a space: bare host plus `-o User="name"` in the scp argv (live_remote.py docstring).
- `live clean` prints `_ended\name` with a backslash on Windows (live.py; the test normalises it). Minor, for laz-1006.
- 6 orphan fake-holder python processes from part 1's run are left on the PC (2 entries in D:\lazpy\p8\p10-pc\tmp); the permission check refused the builder's kill, so they wait on Guy.
- test_k_a_client_killed_mid_do failed once under load, passed on every rerun (flake to watch).
- A new /tmp lane report must get its docs/storage/in-use.tsv row before the next commit: the pre-commit storage_check refuses an unmapped /tmp/libazahar-py-* path (measured 2026-12-15).
