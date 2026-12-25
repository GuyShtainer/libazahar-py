# laz-2510 second part: core patch 0041 rewritten (lane p25-c)

## Verdict
B1, B2, S1, S2, S4, S5, S6, N1 done. Red with the old 0041, green with the new one, on both machines (dev cores).
PC test_p25_live 17/17 on the new DLL. No release core built here.

## Commits (p25-c on top of p26 45254201, not pushed)
- 3ba71970 app: two calls after ECONNREFUSED, ECONNABORTED named; test regex by host; N1; clone_check + test_clone_check (S4, S5)
- 7c108610 patch 0041 rewritten; core/README.md row; one line in docs/release-notes/v1.8.0.md (B1, B2, S1, S2, S6)

## Words (closed row; "r" = ECONNREFUSED)
| run | listener | closed |
|---|---|---|
| Mac, old 0041 (dylib 60cd4daa...) | EINPROGRESS, EISCONN | EINPROGRESS, r, EISCONN, EISCONN (FAILED) |
| Mac, new (dylib 751f2563...) | EINPROGRESS, EISCONN | EINPROGRESS, r, ECONNABORTED, ECONNABORTED (passed) |
| PC, old (DLL 9b0f0fd0...) | EINPROGRESS, EISCONN | EINPROGRESS, EALREADY x10, r, EINPROGRESS, r (FAILED) |
| PC, new (DLL 314972c7...) | EINPROGRESS, EISCONN | EINPROGRESS, EALREADY x10, r, EINPROGRESS, EALREADY (passed) |

## The patch
As the review's lines, with your one change: on Windows, while pending, `::select` with a zero timeout and the socket in
exceptfds comes first; SO_ERROR is read only when it reports the socket. The comment says why.
B2 by reading: the waiting part uses only `async_data` (copies `socket_fd`, `connect_pending`, address); no SocketHolder
pointer is left in AsyncData. The mark is written in the result part, on the emulator thread, after `created_sockets.find`.
No test, as the brief says.

## Gates
- fresh unpack of the pinned source (sha256 checked): 37 patches at fuzz 0; soc_u.cpp/h equal the edited copies
- licence-sweep.py HEAD: "37 patches, 23 files made, 67 changed, 0 gaps"
- map_check OK (160 files); tests/python/test_clone_check.py: 45 passed; make testapp-connect: no warnings or errors
- Mac and PC builds: 0 warnings in soc_u (PC build.log: 0 "warning:" lines)
- PC test_p25_live.py once: 17 passed; guard quiet

## Unproven / open
- The Linux branch is not compiled or run (no code of ours runs there beyond the copies and the mark's write-back).
- Close of a socket while connect waits (B2), a connect answered WSAEALREADY by Winsock itself (S2), a blocking socket's
  repeat on a Mac, the no-gap repeat of B1: no test on an emulator. The gap is proven by plain sockets only (the review's).
- Windows: a refusal between select and ::connect starts a new attempt; told at the next refusal. Left as is.
- A saved state during a pending connect: not tested.
- No release core, no Windows cross build.
- For the main loop: phase-27.md (N2, and `testapp-connect` in the make line), item 2510 exit gate (N4) and a line that
  the gap is proven by plain sockets only, hours. GetSockOpt's untranslated SO_ERROR is the review's new item.

## What is left
- PC: D:/lazpy/p8/p25-connect (164 MB): dll-0041.dll (NOW the new patch, 314972c7...), dll-before.dll, patch, jobs, logs.
  C:/lazpy/w/p26 as found: source without 0041, DLL add80ded..., no extra files, lock free. Its next build recompiles soc.
- Mac: runs/p25/devcore-mac as found (dylib 4a9a8add... untouched, 0041 reversed and rebuilt); lock free.
  runs/p25/connect/ 1.3 MB (jobs, logs, a/ b/, old-0041.patch).
- /tmp/libazahar-py-p25-c-report.md is the first part's report.
