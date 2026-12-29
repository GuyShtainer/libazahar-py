---
asof: 2026-12-29 14:25
---
# libazahar-py status: read this first

A headless, scriptable host for the Azahar 3DS emulator's libretro core, plus a Python layer. Public GPLv3, always publish-ready. What to do this hour: `docs/status/lazpy/1-in-progress/HANDOFF.md`.

## Now
- v1.14.0 is published on GitHub (2026-12-29 11:56): an explorer that finds new screens by itself, a comparison of two builds of an app, a speed watch, the choice of Old or New 3DS, and the first Linux x86-64 files. The emulator core is the one of v1.10.0.
- It installs from GitHub on the Mac and on the PC. The full suite on the PC: 2237 passed, and one test that lacked its two test apps passed when run again with them. Never run on a real console, a Linux desktop or a real graphics card under Linux.
- 1.15.0 is built and merged here, not released: which functions and files a test reached, how busy each processor core is, the New 3DS's fast mode, and fixes for three crashes of the emulator core. The new core costs under 1 % more instructions, and its speed on a quiet Mac is within the limit.
- Its as-built review says "ship with changes": one fix in the core, two in Python, and guide text.
- The PC's shared install runs core lazpy.5 from our own build since 2026-12-23.
## Next
- First: say plainly that everyone may use and change it as they like, and ask for credit when it helps their development (laz-5100).
- 1.15.0: put in the review's fixes, build the core again for the three systems, check it once on the Windows PC, then release.
- pip install from PyPI: after 1.15.0 and a clean legal audit; it also needs Guy's accounts.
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
- in-progress: `docs/status/lazpy/1-in-progress/4300-pip-install.md`
- in-progress: `docs/status/lazpy/1-in-progress/4500-which-code-ran.md`
- in-progress: `docs/status/lazpy/1-in-progress/4600-speed-watch.md`
- in-progress: `docs/status/lazpy/1-in-progress/4900-old-and-new-3ds.md`
- in-progress: `docs/status/lazpy/1-in-progress/5100-free-to-use-with-credit.md`
- in-progress: `docs/status/lazpy/1-in-progress/5200-release-1-15-0.md`
- in-progress: `docs/status/lazpy/1-in-progress/5300-practice-console.md`
- files: 0 in `3-waiting-on-guy/`, 1 in `4-not-started/`, 163 in `5-done/`, 0 in `6-parked/`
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
