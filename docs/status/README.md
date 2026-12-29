---
asof: 2026-12-28 20:18
---
# libazahar-py status: read this first

A headless, scriptable host for the Azahar 3DS emulator's libretro core, plus a Python layer. Public GPLv3, always publish-ready. What to do this hour: `docs/status/lazpy/1-in-progress/HANDOFF.md`.

## Now
- v1.12.0 is published on GitHub (2026-12-28 16:15): one file lists your saved states and one command makes the old ones again after a rebuild; start-up arguments for an app; fixed ids and left-out files in live sessions. The emulator core is the one of v1.10.0.
- It installs from GitHub and runs its example on the Mac and on the PC, and states saved by 1.11.0 load in it. The full suite on the PC: 2157 passed, 0 failed. Not tried on macOS 15, on Linux or on a real console.
- Fixed after it, for the next version: on Windows an app rebuilt twice within a moment could be taken for the old one, and cleaning ended live sessions could skip one that was just made.
- The PC's shared install runs core lazpy.5 from our own build since 2026-12-23.
- Linux x86-64: built in GitHub's CI, where every emulator test with our own test apps passes on software Vulkan (2026-12-29); the first download files come with 1.14.0. Never run on a real graphics card, a Linux desktop or another distribution.
## Next
- Release 1.13.0 (laz-4000) is public since 2026-12-29: the crash hunter and the fix of a crash after loading a saved state. Next: seven ideas in two releases (`docs/plans/roadmap-6.md`). 1.14.0: an explorer, a comparison of two builds, a speed watch, a plain pip install, the choice of Old or New 3DS, Linux if its jobs are green; 1.15.0: which code ran, and the parts that need a new core.
- Small and open: how long a saved state takes on a quiet Mac (laz-1900).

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
- in-progress: `docs/status/lazpy/1-in-progress/4100-explorer.md`
- in-progress: `docs/status/lazpy/1-in-progress/4200-compare-two-builds.md`
- in-progress: `docs/status/lazpy/1-in-progress/4300-pip-install.md`
- in-progress: `docs/status/lazpy/1-in-progress/4600-speed-watch.md`
- in-progress: `docs/status/lazpy/1-in-progress/4700-finish-linux.md`
- in-progress: `docs/status/lazpy/1-in-progress/4900-old-and-new-3ds.md`
- in-progress: `docs/status/lazpy/1-in-progress/5000-release-1-14-0.md`
- next: `docs/status/lazpy/2-next/4500-which-code-ran.md`
- files: 0 in `3-waiting-on-guy/`, 1 in `4-not-started/`, 159 in `5-done/`, 0 in `6-parked/`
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
