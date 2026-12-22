# laz-1600: early review of the phase 16 core patches (opus, read-only, before the one core rebuild)

Why now: a core fault found after step B costs a second rebuild on two machines. This is the core part of `docs/briefs/p16-r.md`, taken forward. The final review R does not repeat it; it only checks that your findings are closed.
Read first: `docs/map/rules.md`; `docs/briefs/p16-rev.md` (rulings, they win); `docs/plans/phase-16-a.md` sections 2, 3, 4.1, 4.2 and `docs/plans/phase-16-b.md` sections 2, 3 where they speak of the core; the reports `docs/reviews/p16-c1-report.md`, `p16-c2-report.md`, `p16-w2-report.md`, `p16-sd2-report.md`.
`<MAIN>` = the main checkout, the first path `git worktree list` prints.

**What to review:** `core/patches/0021-lazpy-camera.patch`, `0022-lazpy-nfc.patch`, `0025-lazpy-state-paths.patch` on main, and `git show p16-w2:core/patches/0023-lazpy-net.patch` (not merged on purpose). Read them in place in the patched sources:
`<MAIN>/runs/p16/devcore-a` holds a tree with 0000-0022 and 0025, `<MAIN>/runs/p16/w2` and `<MAIN>/runs/p9/devcore-mac` hold 0023 (find the source folder inside; read only, another lane loads the built core from the first one). Read the code around each hunk, not the hunk alone.
You change nothing in the repo or in `runs/` outside `<MAIN>/runs/p16/rcore`: no commit, no push, no core build, no emulator, no PC, no agents. Small C++ or Python programs that copy one function out and feed it inputs are welcome, in that folder.
Not in scope: the host C code (reviewed in `docs/reviews/p16-hrev-report.md`), Python, the known clash of 0023 with 0021 (three hunks, the rehearsal lane re-makes them), style, naming.

## What to attack, in this order
1. **Old states.** Every serialized type the four patches touch: is a field added, moved, or read with a new meaning? What does the new core do with a lazpy.3 or .4 state that has a stock tag on the reader, a capture running, or wireless open? Is stock behaviour unchanged when camera, tag and net were never used?
2. **State paths (0025).** `RebasedPath` / `RebaseUserPath`: a guest-controlled path that contains the marker; two markers; none; Windows separators, drive letters, case; a workdir inside another workdir; a path with `..`. Can a loaded state make the core write outside the new workdir, or still into the old one? Is an archive type missing (the mods folder is a documented exception)? Try the function with real strings.
3. **Threads.** Camera: who owns the picture while a capture completes; `set_camera` during a capture; a save during a capture; a state loaded over a pending event; the removed `launch::async`. Net outbox: its mutex against `retro_run`, reset and unload. Name the two threads and the order of events, or mark it as read only.
4. **Tag bytes.** Are they held in a place that is saved twice, or lost or kept wrongly at reset, unload or a second game? Does a state hold a file name, a folder or anything of the machine? Can a guest write reach outside the 540 bytes? Is there any path to the encrypted form?
5. **Net pieces.** Outbox limits, a record cut short, sizes from the caller, `put` while a state loads, the rejoin after an eject (piece 7), and: does any code path open an internet socket when net is enabled, or when it is not? Answer this one with file and line; the docs will claim "No internet socket is opened for it".
6. **Windows.** Anything in the four patches that only works with clang and libc++ on a Mac, or with `/` as separator. The PC has not built them yet.
7. **Edges at the new exports.** NULL, wrong length, calls before the first frame, after unload, twice in a row.

## Severity
Blocker: a wrong result without an error, damaged user data, an old state refused or loaded wrongly, a write outside the workdir, a crash or hang in ordinary use. It needs a concrete input and a run or the exact path through the code. Should fix: wrong only with unusual but legal input. Nit: at most ten, one line each.

## Hand-back
Report to `/tmp/libazahar-py-p16-rcore-report.md` (public repo later: `<MAIN>` for the home path, no hardware addresses, no other project names): verdict GO / GO AFTER FIXES / STOP for the rebuild; each finding with severity, file:line, the input that goes wrong, the smallest fix, which patch it belongs in, and proven (how) or read only; the socket answer; what you checked and found sound; what you did not get to.
Reply in about 15 lines: verdict, blockers and should-fixes one line each, the socket answer, the report path.
