# p12-d2 report
Verdict: PARTIAL. Build, test-host (incl. test_mic), layout gate, host mic and stereo checks pass. Two Windows gaps found (no code changed):
1. Windows Makefile half has no `build/mic-gate(.exe)` rule and no `test-savedrain` target (Mac half only). `make build/mic-gate.exe` -> "No rule to make target"; `make test-savedrain` likewise.
2. tests/python/test_p12_mic_host.py cannot run on Windows: it looks for build/mic-gate (no .exe suffix), and tests/mic_gate.c uses POSIX `system("mkdir -p ...")`. With a hand-built mic-gate.exe and a lane-copy test pointing at it: "The syntax of the command is incorrect. mic_gate: control file failed (-1)" (3 failed, both runs).
Details: make check (llvm-mingw first) passes (rc=0); make, make test-version ("test-version ok"), make test-host: "test-host: 308268 checks, 0 failed".
Layout gate: "layout gate: check_layout passed, host abi 9 py abi 9 rows 174".
DLL: D:\lazpy\live\host\f4e122a459\libazhost.dll sha256 f4e122a4597c69af27cc9498e0be61d5b680183722d33ae554b04a401f068c6a
3a azhost --mic ramp (5 s, 48 kHz): "frames=300 ... stop=frames", log mic rows: f=20 n=782, f=30 n=1652, f=40 n=2435 ... f=290 n=24271 (about 87 samples/frame).
3b stereo side-by-side-full factor 2: shot_000120_right.png 400x240 (top 400x240, bottom 320x240).
Pytest (4 files, LAZ_REQUIRE_EMULATOR=1, new DLL): run 1 "3 failed, 32 passed in 37.69s", run 2 "3 failed, 32 passed in 57.87s"; the 3 failures every run are the test_p12_mic_host.py ones (mic-gate missing). stereo_host_live, p11_golden, p12_app all pass.
Cleanup: D:\lazpy\p8\p12-d2 deleted (logs in runs/p12/d2/); new host folder kept; no python/azhost/fakeholder/mic-gate of mine left. A stray upload of /tmp to a lane dir (my slip) was killed and its PC dirs removed.
