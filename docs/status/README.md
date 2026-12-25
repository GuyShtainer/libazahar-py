---
asof: 2026-12-25 03:00
---
# libazahar-py status: read this first

A headless, scriptable host for the Azahar 3DS emulator's libretro core, plus a Python layer. Public GPLv3, always publish-ready. What to do this hour: `docs/status/lazpy/1-in-progress/HANDOFF.md`.

## Now
- v1.6.0 is published on GitHub (2026-12-24): emulated cameras, NFC tags, local wireless between 2 to 8 copies, audio capture on the Mac, saved states that follow their folder, Linux, and one live step that holds several inputs together.
- The published version passed on GitHub's Windows machines, on a GitHub Mac with the released files, and as a fresh install on the PC (1663 passed, 0 failed). Not run: a build from source on a GitHub Mac, none was free.
- The PC's shared install runs core lazpy.5 from our own build since 2026-12-23.
- Linux x86-64 builds and passes in GitHub's CI since 2026-12-23: 1437 fast tests and 104 emulator tests on software Vulkan. Not tested there: other distributions, real graphics cards, camera, tags, wireless, several copies at once.
## Next
- Nine phases for every remaining gap, planned, reviewed and revised on 2026-12-24 (`docs/plans/roadmap-2.md`): measure first; callbacks and video; rewind; debugging tools; patched files; release 1.7.0; one core rebuild (lid, battery, POWER, single sound channels); viewers; release 1.8.0.
- Now: phases 20 (callbacks, freezing a value, key presses, recording), 21 (rewind), 22 (debugging tools) and 23 (patched files, `.cia`) are on `main`; their joined tests pass on the Mac and the PC; 22 and 23 are closed, 20 and 21 wait only for speed figures from a quiet Mac. The new core of phase 25 (lid, battery, POWER) passes its live tests on the Mac.
  Phase 24 (release 1.7.0): its plan is final, its tools and texts are on `main`, the history clean-up is done, its release scripts are practised, and the audit before the push says it can ship; the push waits for Guy's word. Phase 25 (core rebuild): the new core passes all 17 live rows and the state test on the Mac, and its 8 planted faults are caught; on the Windows PC it builds, starts and passes the same 17 rows. Its release build for the Mac ran the full gates (2022 passed; the 8 red rows are none of the core's). A network fix (repeated connect) passed its review and joined it; that build is being made once more. Phase 26 (viewers, a live film): built, reviewed and fixed on its branch; its 14 tests pass on the real new core on the Mac and the PC. The legal look at the new core's patches is done and its fixes are in; its first Mac release core passed its tests. A fault in repeated TCP connects (Mac and Windows) is being fixed a second time after a review found two faults in the first fix; then that core is built again and all its tests run once more. Phase 27 (release 1.8.0): its scripts are ready and its release notes are written, with marked gaps for results that are not in yet.
  First answers: saving a state did not change the run (Mac and PC); a load and the same input give the same memory, byte for byte (Mac); a changed instruction in a running app takes effect only after a breakpoint is added and removed (Mac and PC).
- Fixed on `main`, goes out with 1.7.0: the memory search skipped the linear heap, an area every app uses.

## Features
- Run: boot a 3DS homebrew app with no window, on macOS (Apple silicon) and Windows, many copies at once.
- Control: buttons, touch, circle pad, C-stick, motion (tilt and gyro), HOME button, frame-exact input scripts.
- See and hear: screenshots of both screens, the right-eye image of 3D apps, audio capture, a WAV file as microphone.
- Stop rules: stop on a frame count, a file on the SD card, text in a log, a crash or a timeout, with clear exit codes.
- States: savestates to files and in memory, boot from a state, reset, and runs that repeat exactly.
- Memory and debug: read and write guest memory, memory domains and value search, CPU registers, single step,
  breakpoints and watchpoints that stop on the exact instruction, ELF symbols by name.
- Game extras: cheats, on-screen keyboard text, title info, SD card seeding and files.
- Live sessions: keep one emulator open and drive it step by step from separate calls or another machine over ssh.
- Tools: a command line (doctor, run, live), a Python API, a prebuilt host, a CI recipe and a GPU-less Windows CI.
## Where each item is
<!-- generated:begin (python3 -I tools/mkprogress.py; do not edit by hand) -->
### libazahar-py (`docs/status/lazpy/`)
- in-progress: `docs/status/lazpy/1-in-progress/500-phase-5-user-asks.md`
- in-progress: `docs/status/lazpy/1-in-progress/1900-phase-19-measure-first.md`
- in-progress: `docs/status/lazpy/1-in-progress/1903-picture-40-ms-on-windows.md`
- in-progress: `docs/status/lazpy/1-in-progress/1904-file-states-slow-on-windows.md`
- in-progress: `docs/status/lazpy/1-in-progress/2000-phase-20-everyday-scripting.md`
- in-progress: `docs/status/lazpy/1-in-progress/2100-phase-21-rewind.md`
- in-progress: `docs/status/lazpy/1-in-progress/2400-phase-24-release-1-7-0.md`
- in-progress: `docs/status/lazpy/1-in-progress/2500-phase-25-core-rebuild.md`
- in-progress: `docs/status/lazpy/1-in-progress/2510-windows-repeated-connect.md`
- in-progress: `docs/status/lazpy/1-in-progress/2600-phase-26-viewers.md`
- in-progress: `docs/status/lazpy/1-in-progress/2700-phase-27-release-1-8-0.md`
- files: 0 in `3-waiting-on-guy/`, 1 in `4-not-started/`, 137 in `5-done/`, 0 in `6-parked/`
<!-- generated:end -->

## How to change a status (one step)
`git mv` the item file to its new state folder, fill its Evidence, then run
`python3 -I tools/mkprogress.py && python3 -I tools/status_check.py --strict-handoff && python3 -I tools/map_check.py`
and republish `docs/progress.html` with `~/.claude/bin/republish.sh --apply docs/progress.html https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH`
(only inside the progress command or when Guy asks).
The Now and Next lines above are written by hand; they are the page's Now block, and Guy says when they change.

## Where everything else is
- `docs/map/README.md`: the map index (code, tools, plans, rules, runners).
- `docs/status/lazpy/<state>/`: one file per phase, step or ask. Open one only when you work on it.
- `docs/status/templates/`: the format (from 3DPlatinum's design, via Gen3D).
- `docs/progress.html` is generated for Guy. Never read it to orient, never edit it.
