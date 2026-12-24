# laz-1903 lane report
## Step 1 (code) - done
New host/memtype.c (pure, azh_pick_memory_type), vk.c uses it, log line has type and flags, tests/host/test_memtype.c (3 lists).
Red with the old choice: "FAIL the cached type wins (got 3)", 309654 checks, 1 failed. Green: 309654 checks, 0 failed.
## Step 2 (Mac) - done
make check, make, test-version, test-host green. testapp-3d, frames 301/400/600, both screens: 6 of 6 raw pictures byte-identical
(published v1.6.0 host vs new). Mac new host picks memory type 1 (flags 0xf). Files: runs/p19/1903/ (mac.sh, pics.py, old/, new/).
## Step 3 (PC) - done, PASS
make check / all / test-version / test-host rc 0 (test-host 308444, 0 failed). Old host d65d85e6, new ee6b5afa, core ffc7e9fd.
Pictures: 6 of 6 byte-identical old vs new (also identical to the Mac's). Memory type 4 (flags 0xe).
picture_cost, quiet: (c) lowest/median testapp-3d 454.8/468.8, REAL 151.9/152.2 fps (were 24.5, 22.5); picture 1.5 / 2.5 ms. PASS.
Outputs: runs/p19/1903/pc/. D:/lazpy/p8/p19-1903 deleted; p19 left (112M).
## Commits (branch p19-1903)
50d6cd17 code; second commit: item Evidence + M3 line.
## Open for the main loop
Merge; item move; hours.tsv row; Mac speed not timed (quiet Mac). Storage: in-use.tsv rows for the report added.
