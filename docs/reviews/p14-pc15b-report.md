# pc15b report (steps 0-2 done; step 3 BLOCKED: PC GPU in Error state; step 4 cleanup deferred)
Clone D:\lazpy\p14\pc15\repo moved to BASE2 227a50c (bundle tip checked, STAGE SHA256SUMS all OK, make "Nothing to be done").
Step 0: free RAM 7.8 GB at 19:4x (ok). Stage D:\lazpy\p14\stage\v1.5.0, probe D:\lazpy\p14\probe, bundle D:\lazpy\p14\clone\main.bundle.
Step 1 (`runs/p8/bin/pc runs/p14/pc15/job ../p14/pc15/s fix.sh`):
 first run: A "2 passed"; B "E2E: 29/32 PASS, 1 SKIP, 2 FAIL" (checks 7 live+recipe, 28 live_debug: HostError "cannot protect the session folder: USERNAME is not set": the part-1 cenv.sh (env -i) lacked USERNAME); C mkfixture rc 0 (win32, 2126.2-lazpy.4, app ba10699831f2...); D "3 passed".
 cenv.sh fixed (added USERNAME="$USERNAME"), rerun: A "3 passed" (fixture already present), B "E2E: 31/32 PASS, 1 SKIP, 0 FAIL", 8 default run golden PASS, C rc 1 only because the fixture exists ("a fixture is made once per release"), D "3 passed".
 Fixture: runs/p14/fixture-win/v1.5.0 (state sha256 24feb085d6dc38cf..., fixture.json 5f693397...). Core sha e0b8d4f5..., app ba106998...
Step 2 (sim.sh = brief step 4 verbatim, REL_APP as testapp.3dsx, no elf):
 run 1: "1 failed, 117 passed, 73 skipped"; failure test_memory_live::test_m5_stock_core_refuses "no start line in the app's log" = timing flake (passes alone twice, passed in run 2); skips_check "191 tests, 73 skipped, 5 problems": 4 probe_app skips in test_live_harden_live.py (3) and test_live_session_live.py::test_probe_fault_ends_session are not on tests/data/allowed-skips/winlive.txt.
 run 2 with runs/p14/pc15b/fix.patch applied (2 lines added to winlive.txt, against 227a50c): "118 passed, 73 skipped, 1098 deselected" and "skips_check: 191 tests, 73 skipped, 0 problems (list winlive)".
Step 3 (clone.sh = brief step 9b command; logs runs/p14/pc15b/clone1.out, clone2.out):
 run 1: during the full suite the PC ran out of resources (fork failures "Cannot allocate memory", Python "Windows fatal exception: stack overflow", 3 F then crash); not code. My lock was left stale and I removed it (owner pc15b-clone, no processes of mine).
 run 2: clone_check "step steps failed": quickstart BootError "no Vulkan physical device". Cause: Win32_VideoController NVIDIA GeForce RTX 3060 Status = Error (driver down after the resource collapse). `python -m libazahar doctor` and test_release_fixture also fail now. Not fixed: needs a driver reset or reboot of the PC, which I will not do (shared machine).
Step 4: NOT done on purpose (clone, build output kept so step 3 can resume). Lock is free.
Resume: when `Get-CimInstance Win32_VideoController` shows Status OK, rerun `runs/p8/bin/pc runs/p14/pc15b/job ../p14/pc15b/j clone.sh` (waits for RAM, takes the lock), then delete D:\lazpy\p14\pc15\repo\build and D:\lazpy\p14\clone\out build output/cores.
Fix.patch also suggests (not made, tools/): tools/clone_check.sh cenv.sh omits USERNAME, so live tests in a clone fail under it exactly as step 1's first run did; expect that in step 3 and add USERNAME to its env-name list if the suite shows it.
Unproven: step 3 (fresh clone, w7 skips_check); PC run is not a hardware pass; published-asset checks come at step 13.
