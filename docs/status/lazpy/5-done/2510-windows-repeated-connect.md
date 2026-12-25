---
id: laz-2510
title: lazpy
order: 2510
kind: phase
page: Windows only: an app that repeats a non-blocking TCP connect gets the wrong error
hours: -
---
# A repeated TCP connect on Windows gives the app the wrong error

## What it is
An app that opens a non-blocking socket and calls connect again until it is through works on the Mac and fails on a Windows host. Windows answers the
repeated call with other error numbers than a Mac or a 3DS, and the core passes them on unchanged. Reported by the native Gen-5 port on 2026-12-25.
The fix is a small Windows-only core patch (`SOC_U::Connect`), on its own branch cut from `p26`.

## Exit gate
On the PC, a guest app that connects without blocking to a listener on the same PC gets EINPROGRESS, then EALREADY (or EISCONN at once), then EISCONN;
to a closed port it gets ECONNREFUSED. On the Mac the same, and after a refusal a repeat never reads as connected. All patches apply with fuzz 0.

## Evidence
- 2026-12-25 01:43 measured on the PC with plain sockets (no emulator): the first connect gives 10035 (would block), a repeat while it is pending 10022 (invalid argument), a repeat once through 10056 (is connected). To a closed port, one call every 700 ms: 10035, 10022, 10022, 10035, 10022, 10022, with SO_ERROR 10061. So the app sees EAGAIN, then EINVAL, and a refusal never reaches it.
- 2026-12-25 02:24 patch 0041 is built and proven on the PC (branch p25-c 0024be91, c3015c9e): with the old DLL the two rows fail (EAGAIN, then EINVAL), with the new one (bc283b23…) they pass (EINPROGRESS, EALREADY, ECONNREFUSED; EINPROGRESS, EISCONN), and `test_p25_live.py` passes 17 of 17. Read by the main loop: sound.
- 2026-12-25 02:24 found by the same lane: on a Mac a refused connect is answered with EISCONN on the repeat (plain sockets, 3 of 3), so a program believes it is connected. The exit gate's "same words on the Mac with the unchanged core" was wrong. The patch is widened: the SO_ERROR step runs on every host. The same agent does it.
- 2026-12-25 02:45 the widened patch is proven on both machines and merged into `p26` (45254201, 37 patches, licence sweep 0 gaps). A refused connect gave EISCONN on the Mac before and ECONNREFUSED after; on the PC EAGAIN/EINVAL before, EALREADY then ECONNREFUSED after; to a listener EINPROGRESS, EISCONN on both. `test_p25_live.py` on the PC 17 of 17. Dev cores only. Report: docs/reviews/p25-connect-report.md. Chosen: it goes into 1.8.0, so the Mac release core is made again after one review.
- 2026-12-25 02:53 the review (docs/reviews/p25-connect-review.md, 02:52) says the core may not be built yet. On a Mac every connect after the first refusal still reads as connected, and the worker thread writes into a socket record that a close may have freed. Measured on the PC at 02:52, twice the same: SO_ERROR keeps 10061 after it is read and through the next attempt, `select` with exceptfds tells the two apart. The patch is rewritten (docs/briefs/p25-connect-2.md): getpeername on a Mac, select on Windows, nothing on Linux.
- 2026-12-25 02:58 the rewrite is built and proven on both machines, dev cores only (branch p25-c 7c108610, report docs/reviews/p25-connect2-report.md). Closed port, after the refusal two more calls. Mac: EISCONN, EISCONN with the first 0041 (red), ECONNABORTED, ECONNABORTED with the new one. PC: the old refusal again (red), then EINPROGRESS, EALREADY. 37 patches at fuzz 0, licence sweep 0 gaps, `test_p25_live.py` on the PC 17 of 17. Not run: Linux; the race with a close is shown by reading only, the refusal between two calls without a pause by plain sockets only.
- 2026-12-25 03:00 the re-check of 7c108610 says the core may be built, nothing new to change (docs/reviews/p25-connect-review.md, last section); merged into `p26` as 15f870d3 (37 patches, licence sweep 0 gaps). Left as it is: two guest threads repeating connect on one socket could get one old EINVAL on Windows. Closes when the connect rows pass on the release core.
- 2026-12-25 04:02 done: the connect rows (listener and closed port) ran and passed in the full suite on the Mac release core e0cce535… (built from 15f870d3); on the PC they are green on the PC's own core with the same patch. The shipped Windows DLL comes from GitHub in phase 27 and runs the same rows there.

## Pointers
- Brief: `docs/briefs/p25-connect.md`
- Lessons: the toolkit's learn skill, headless-host-run-lessons, last section

## Lessons and notes
- Plan: map 10035 from connect to EINPROGRESS; keep a "connect pending" mark in SocketHolder outside the saved state; while pending read SO_ERROR first and return it, then map 10022 to EALREADY; clear the mark when the connect ends. Windows only, connect only.
- Workaround told to the app's session, not tried: poll for POLLOUT, then read SO_ERROR.
- Taking it into 1.8.0 changes the patch series, so the Mac release core and its gates have to be made again. Unmerged until that is decided.
- For a new item, not this patch: GetSockOpt hands the app the host's own SO_ERROR number (61 or 10061, not the console's 14 for a refused connect), so an app can use it only as "is it 0".
