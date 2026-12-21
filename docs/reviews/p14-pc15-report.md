# pc15 report (partial: steps 1-2 done, steps 3-4 blocked on PC RAM)
BASE e50429b; bundle runs/p14/pc15/up/main.bundle tip e50429bba951... (checked). Shas verified: DLL e0b8d4f5f01cfa89, SRC_APP f076f4a2c53f, SRC elf 410f4b437e8d, REL_APP ba10699831f2.
PC clone: D:\lazpy\p14\pc15\repo (HEAD e50429b), venv .venv (Py 3.10.11, pip -e . pytest numpy), cenv.sh / cenv-llvm.sh in D:\lazpy\p14\pc15\, uploads in up\, scripts in s\ (lock.sh, build.sh, fix.sh = steps 3 in one script, ready to rerun), fixtures copied from D:/lazpy/p8/fixtures into repo runs/release-fixtures (v1.2.0, v1.2.0-oldcore).
Step 1 ship/setup: done. (setup.sh ran without the lock because lock.sh was not yet uploaded; it only did file ops and a fetch --headers.)
Step 2: `sh cenv-llvm.sh make check` rc 0 (log D:\lazpy\p14\pc15\make-check.log). `sh cenv.sh sh -c 'make && make test-version && make test-host'` rc 0: "test-version ok", "test-host: 308317 checks, 0 failed" (make-gcc.log). Lock taken and released.
Steps 3-4: NOT RUN. Rule: free RAM >= 2.6 GB before an emulator start. PC free RAM was 0.27-0.47 GB (Available ~535 MB) for ~15 min (15:3x-15:47); a process 'vmmem' (~9.8 GB, not ours) holds it. Not killed. fix.sh waited 12.5 min then exited 70 (no emulator started).
Nothing unproven in steps 3-4 has been tried; no fix.patch; no fixture copied to runs/p14/fixture-win/v1.5.0 (empty).
To resume: when PC free RAM >= 2.7 GB, rerun `runs/p8/bin/pc runs/p14/pc15/job ../p14/pc15/s fix.sh` (steps 3a-3d), then a step-4 script (not written yet). Clone and build output left in place for that; delete when done.
Unproven in any case: PC run is not a hardware pass; published-asset checks come at step 13.
