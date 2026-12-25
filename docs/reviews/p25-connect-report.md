# laz-2510 lane p25-c: repeated TCP connect (Windows words, Mac refusal)

## Verdict
Fixed and proven on both machines: a repeated connect answers EINPROGRESS, (EALREADY,) then EISCONN or ECONNREFUSED.
Red before and green after on the PC (dev DLL) and on the Mac (dev dylib). PC test_p25_live 17/17. Not on a release core.

## Commits (branch p25-c, not pushed)
- 0024be91 core: patch 0041 first version (Windows only) + its row in core/README.md
- c3015c9e testapp-connect/ (3DSX), make targets, docs/map, tests/python/test_p25_connect_live.py
- 5fff3eb3 storage rows for this worktree and report
- 3844b01a patch 0041 on every host (SO_ERROR first), README row, test's closed row on a closed port
(The subject of 0024be91 says "a 3DS's words"; nothing was compared with a console. Reword it at merge if it matters.)

## Errno words
PC before (DLL add80ded4289f3498a8b502c89ed41691c4891857350e7c5ad21c5ff34c1f301):
- listener: EAGAIN, EISCONN
- closed:   EAGAIN, EINVAL x10, EAGAIN, EINVAL x8   (test: 2 failed)
PC after (DLL 9b0f0fd085e168b760375c62d57ebc8eb83ce6d19e8ddb8425c9bef1d4c05c52):
- listener: EINPROGRESS, EISCONN
- closed:   EINPROGRESS, EALREADY x10, ECONNREFUSED  (2 passed)
Mac before (dev core 4a9a8addaa6dfdb058c87ef04e82288d1c59976c9cc694d8b15e0dcae95b737b):
- listener: EINPROGRESS, EISCONN
- closed:   EINPROGRESS, EISCONN   (refused, read as connected; 1 failed 1 passed)
Mac after (dev-0041 dylib 60cd4daab5d7a5c84d897fad4695871c2b0e0276bd32f02cd87f08d5bc675cf1):
- listener: EINPROGRESS, EISCONN
- closed:   EINPROGRESS, ECONNREFUSED   (2 passed)

## The test's closed row changed
The first version kept a socket bound but not listening. A Mac never refuses that: EINPROGRESS, then EALREADY for all 20
calls, SO_ERROR 0 (emulator run on the unchanged core, and plain Python sockets). The row now binds, closes, then boots.
Against a closed port plain sockets on the Mac give EINPROGRESS, then EISCONN with SO_ERROR 61 still waiting.

## Gates
- patch series on a fresh unpack of the pinned source (sha256 checked): 37 patches (0041 last) at fuzz 0
- licence-sweep.py HEAD (3844b01a): "37 patches, 23 files made, 67 changed, 0 gaps"
- map_check OK (160 files)
- PC build: incremental, soc_u.cpp.obj recompiled, 0 "warning:" lines in build.log
- PC test_p25_live.py once on the new DLL: 17 passed; guard quiet
- Mac build: incremental in MAIN/runs/p25/devcore-mac, soc_u.cpp.o (and ac.cpp.o, service.cpp.o) recompiled, 0 warnings in soc_u;
  under tools/maclock.sh
- devcore-mac is NOT the same as p26 in 3 of its 36 patches: 0026 and 0030 differ in change-notice lines and hunk counts
  only; 0032 is the older one (no immediate shared-page write of the 3D slider). None touches soc.
- devcore-mac left as found: dylib build-core/azahar_lazpy_libretro.dylib untouched (4a9a8add...), 0041 reversed out of
  the source and rebuilt (bin/Release is without 0041 again). The dylib with 0041 was deleted after the rows.

## PC: what is left and what was put back
- C:/lazpy/w/p26: 0041 taken out of the source again, test file removed, build-dev DLL restored (add80ded...), lock free.
  Its ninja tree now has newer soc_u sources, so the next `build` there recompiles soc and relinks.
- D:/lazpy/p8/p25-connect (164 MB): dll-0041.dll, dll-before.dll, 0041 patch, job.sh, logs
- Not touched: D:/lazpy/tools, rosalina-mcp, WSL, shared install. No restart.

## Mac files
- MAIN/runs/p25/connect/ (2 MB: a/, b/, pc-up/, pc-job.log, pc-*.log, mac*.log, edit.py, redo.py, compile.py, mac-job.sh); unpacked source and the 0041 dylib deleted
- lane: git-ignored links vendor, dl, build-core/azahar_lazpy_libretro.dylib; build/ (host + testapp-connect)

## Unproven / open
- A refusal that lands between the SO_ERROR read and ::connect is not caught by that call: a Mac host would answer EISCONN
  once (by the plain-socket measurement), Winsock would start a new attempt. Not seen, not tested.
- Linux hosts were not measured or run.
- A Winsock that answers a repeat with WSAEALREADY itself (not seen) would clear the mark.
- A real Azahar release build of Windows (cross build) with 0041 was not made; only the PC dev build.
- A saved state taken during a pending connect: the mark is not saved, on purpose; not tested.
- Taking it into 1.8.0 needs the Mac release core and its gates made again (item note).
- Not done here: item file, handoff, hours (main loop). Storage rows: .claude/worktrees/p25-c and this report are
  committed in the lane; the PC folder above has no row.
