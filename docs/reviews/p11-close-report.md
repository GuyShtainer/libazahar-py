# p11-close report (PC, main 2d7b474)
Verdict: raw-state RSS gate PASS x3, teardown+session 19 passed, E2E 7/8 (check 3 fails every run).
DLL sha 2a5b5bda...9238d checked on the PC; copied to repo/build/libazhost.dll (tests read build/, LAZ_HOST alone is not enough: first two attempts failed with "build\libazhost.dll is missing", logs job-attempt1/2-nodll.log).
RSS (word for word): run1 "peak rss growth over 100 raw cycles: 7.4 MB" 3 passed in 175.69s; run2 9.4 MB 3 passed 179.45s; run3 9.0 MB 3 passed 174.95s.
Teardown: test_live_teardown.py + test_live_session.py: 19 passed in 19.34s (also 19 passed in the earlier no-dll attempt).
E2E: "E2E: 7/8 PASS" on three runs. Failing: "E2E 3 domains+search: FAIL CheckFailed: search 0xbadf00d gave ['0x123000', '0x8007ab0'], symbol 0x123000". Others PASS (1,2,4-8). Mac passed 8/8 twice per item 1100 evidence; I could not rerun on the Mac (no dl/lazpy-core dylib in main). Likely a second copy of the cheat word at 0x8007ab0 (heap) on PC: test assumes exactly one hit. Not fixed.
Output copied to runs/p11-e2e/pc/ (28 MB). Logs: runs/p11/close/ (job.log, job-attempt1-nodll.log, job-attempt2-nodll.log, up/ scripts incl. staged tree runs/p11/close/up/repo).
Cleanup: D:\lazpy\p8\p11-close deleted, lock released and absent, no python/azhost/fakeholder processes left.
Left: storage rows for runs/p11-e2e/pc and runs/p11/close (tracked file, not touched); runs/p11/close/up/repo is a full tree copy (delete when done); /tmp/p11c-mac scratch empty; E2E check 3 on PC.
