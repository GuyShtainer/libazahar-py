---
id: laz-3800
title: lazpy
order: 3800
kind: phase
page: Two small Windows faults found by GitHub's tests after 1.12.0: a very quick rebuild not noticed, a just-made session not cleaned
hours: phase-38
---
# Two Windows clock faults found after 1.12.0

## What it is
GitHub's test-windows failed once on each of the two last commits of 1.12.0 (c8c20a60 on Python 3.10, b2a93a4b on 3.14), each time another test, which passed in the other run. Both point at how Windows keeps file times.

## Exit gate
A test per fault that fails on the old code every time, the touched test files green on the Mac and the PC.

## Evidence
- Fault 1, proven: `_links.Store.sha` knew a file by size and time. On the PC 353 of 1500 quick rewrites of the same size kept their time; the old code missed 8 of 1000 rewrites, the new code 0 of 1000. Now a sum is kept only for a file older than 2.5 s when it was summed.
- Fault 2, likely: `live.clean` compared a folder's age with 0, and a new folder can lie just ahead of Python's clock (85 of 1500 on 3.10, by less than 0.01 ms; 0 of 1500 on 3.14). Not reproduced through `clean` itself on the PC (0 of 1000); a refused lock was ruled out there (0 of 3000 takes). Now an age below 0 counts as 0.
- Mac: 131 passed in the four touched files' set; the two new tests fail on the old code. PC, Python 3.10: 53 passed in test_p36_library.py, the new tests pass.
- GitHub at d6fb0da2: test-windows passed on Python 3.10 and 3.14. test-windows-live: 115 passed, 0 failed.
- Its live job was red since 1.11.0 (the run still says success): six skips for the apps that machine cannot have (phase 34's tests) were not on `winlive.txt`. Added 2026-12-28; five of them passed in the PC suite of 1.12.0, the sixth is the Mac's second run.

## Pointers
- Tests: `tests/python/test_p34_links.py`, `tests/python/test_live_harden.py`; GitHub runs 52313155635 and 52313543041

## Lessons and notes
- 1.12.0 has both faults. Neither harms a saved state, and a real rebuild takes longer than one tick, so no release for them alone.
- GitHub's Windows runs of the release commit were still going when 1.12.0 was published; read them before publishing next time.
- Read the job's result, not the run's: `gh run view <id> --json jobs`; test-windows-live always ends as success.
- GitHub at 93bdd8fd: test-windows and the live job are both green, the live job for the first time since 1.11.0.
- 2026-12-28 cleared 465 MB of finished runs (91 `host.map` files, the release clones in runs/p24, p32 and p35); the project is 5.92 GB.
