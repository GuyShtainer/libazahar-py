# laz-2510: a repeated TCP connect on Windows gives the app the right words (lane p25-c, worktree .claude/worktrees/p25-c, branch p25-c from p26 4f2eb3c0)

Standing rules: `docs/map/rules.md` first (privacy, identity, no window). Before editing read `~/.claude/c-golden-rules.md`; for a PC run read the toolkit's
`.claude/skills/learn/references/remote-windows-worker.md`. Commands: `docs/map/runners.md`. Item: `docs/status/lazpy/1-in-progress/2510-windows-repeated-connect.md`
(the measurement and the plan). Never commit on main; commit in the lane per step. The main checkout is read-only, except your one output folder `runs/p25/connect/`.
Do not touch the worktree `core-180` (test runs are going there), only read its patched source `dl/azahar-src/build-src/azahar-unified-source-2126.2`.
Never open the key headers under `dl/azahar-src`. Never spawn agents. Stop rule: if the code contradicts an anchor below, stop and report.

## Steps
1. **Patch** `core/patches/0041-lazpy-connect.patch`, on `src/core/hle/service/soc/soc_u.cpp` (`SOC_U::Connect`, about line 1785) and `soc_u.h` (`struct SocketHolder`, line 25). Windows only (`#ifdef _WIN32`), connect only:
   - a `bool connect_pending = false;` in SocketHolder, NOT in `serialize` (say why in one comment);
   - in the async part, when pending: read SO_ERROR with getsockopt first; if it is not 0, that is the result (ret -1, that error), the mark is cleared and `::connect` is not called;
   - after `::connect`: WSAEWOULDBLOCK becomes WSAEINPROGRESS and sets the mark; WSAEINVAL while pending becomes WSAEALREADY and keeps it; every other result clears it;
   - the mapping stays inside Connect. Do not change `error_map` or any other call. No new export, so `core/EXPORTS` stays.
   Shape, header text and the "Modified by libazahar-py" notice line as in `0040-lazpy-sleep.patch` and as `core/README.md` asks. Add its row to the table in `core/README.md` and correct each count of patches in tracked texts
   (`grep -rn '36 patches'` and the like). Prove: the whole series applies with fuzz 0 to a fresh unpack of the pinned source, and `python3 -I <MAIN>/runs/p27/licence-sweep.py HEAD` run in the lane says 0 gaps.
   On the Mac compile only this one file if it is cheap (the compile line is in core-180's build-core tree); no Mac core build.
2. **Guest app**, the smallest that shows it: a console-less 3DSX (devkitARM, libctru `socInit`) that reads a port and a mode from a text file on its SD card, makes one non-blocking TCP socket to 127.0.0.1, calls connect up to 20 times 100 ms apart, and
   writes each result's errno NAME to an SD file, then exits. Put it where the test apps live, as its own small folder, with a make target like the others. No second feature in it.
3. **Test** `tests/python/test_p25_connect_live.py`, two rows, one boot each: a listener opened by the test on a free port (expected: EINPROGRESS or success, then only EALREADY, then EISCONN or success), and a closed port (ECONNREFUSED within the 20 calls, and never EINVAL
   or EAGAIN in either row). Follow `test_p25_live.py` for finding the core, the apps and the skip rules. Reuse its helpers; no new framework. A Mac connect to 127.0.0.1 may finish on the first call: accept that.
4. **Mac run** of the test with the dev core `runs/p25/devcore-mac/build-core/` under the Mac lock (`sh tools/maclock.sh wait p25-c 3600`, `release p25-c`). It has no patch 0041; nothing Mac-side changes, so it must pass. Load on the Mac is high: allow long timeouts, do not repeat for speed.
5. **PC run**. State first (`runs/p26/pcdev/up/job.sh` shows the lock, room and boot checks to copy). Red first: the test against the DLL as it is now in `C:/lazpy/w/p26/build-dev` (sha256 add80ded4289f349...). Copy that DLL aside. Then apply 0041 to that tree's patched
   source and build incrementally ("Build again, incrementally" in `docs/reviews/p25-pcdev-report.md`, with `LAZ_ROOT=/c/lazpy/w/p26`; only soc files recompile plus the link; do not run `src` or `configure`). Run the test again: green. Then `test_p25_live.py` once on the new DLL as the one check that
   nothing else moved. One emulator copy at a time, below-normal priority, lock released at the end. Never touch `D:/lazpy/tools`, `D:/lazpy/build/rosalina-mcp`, WSL or the shared install. Never restart the PC. If another job holds the lock, wait for it.
Tests are sized on purpose: two rows are the two code paths. Add none.

## Hand-back
Full report to `/tmp/libazahar-py-p25-c-report.md`: commits, the errno lists word for word (Mac, PC before, PC after), gate lines, DLL sha256, what stays unproven, what you left on the PC. Reply in about 15 lines with the verdict and the report path.
