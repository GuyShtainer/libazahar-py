---
asof: 2027-01-01 17:34
---
# libazahar-py status: read this first

A headless, scriptable host for the Azahar 3DS emulator's libretro core, plus a Python layer. Public GPLv3, always publish-ready. What to do this hour: `docs/status/lazpy/1-in-progress/HANDOFF.md`.

## Now
- 1.20.0 is public since 2027-01-01 15:43 for the Mac, Windows and Linux (laz-6100): a stick that follows a path, and a number for how even a scrolling picture moves. Every check passed: the installs on the Mac and the PC, GitHub's Windows and Linux tests and the legal check. It installs from GitHub on both computers, its texts are on GitHub's main page and its release branches are deleted.
- The PC's shared install runs core lazpy.5 from our own build since 2026-12-23.

## Next
- Measure the values still missing on the real consoles: the program is ready and Guy allowed installing it; it waits until the consoles are free and he accepts it at the console window (laz-5600).
- The next release, 1.21.0, has a stick that behaves like a real, slightly worn pad, and playing back a stick recording from a console (laz-6100). Built, reviewed twice, corrected and joined; the whole test suite passed. The fresh installs on the Mac and the PC, GitHub's Windows tests and the legal check passed by 17:33; only GitHub's Linux tests still run. It is published once they pass (Guy's yes, 2027-01-01).
- In the same release, approved by Guy in advance on 2027-01-01 (laz-6300): reading an app's variables by their C name (equal to the GDB debugger on all 1,227 values compared), stored pictures with a helper for pytest, and waiting until a variable or the picture is as wanted, also in a live session. All are built, reviewed, corrected and joined; the whole test suite passed (2,250 fast and 108 live tests, 0 failed). Guy allowed publishing it once every check has passed; its branch is being prepared.
- Then a new core (laz-6200): count badly aligned 64-bit atomics, which a real console may refuse, or stop at them; stop at a chosen system call; write which source lines ran. The core is built and passed its tests on the Mac, Windows and Linux; the Python part and the live commands are built and reviewed too; the fault found in the core is fixed and the whole test suite passed. It waits for 1.21.0 and takes along two small parts of laz-6700: one sentence saying a speed is not a console's, and guide text on trying less processor.
- After that: what real consoles showed and the emulator hid (laz-6700): new pictures per screen, a warning for a thread that gets no time, counts of card work. The count of new pictures is built and passed its tests on the Mac; its PC tests are open, and the counts of card work and the warning come next.
- pip install from PyPI: legally checked and allowed by Guy; needs his two accounts (laz-4300).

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
- in-progress: `docs/status/lazpy/1-in-progress/5600-closer-part-two.md`
- in-progress: `docs/status/lazpy/1-in-progress/6100-real-thumb-and-smoothness.md`
- in-progress: `docs/status/lazpy/1-in-progress/6200-aligned-atomics.md`
- in-progress: `docs/status/lazpy/1-in-progress/6300-next-features.md`
- in-progress: `docs/status/lazpy/1-in-progress/6700-what-consoles-showed-first.md`
- waiting on Guy: `docs/status/lazpy/3-waiting-on-guy/4300-pip-install.md`
- files: 1 in `3-waiting-on-guy/`, 1 in `4-not-started/`, 176 in `5-done/`, 0 in `6-parked/`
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
