---
asof: 2026-12-31 19:29
---
# libazahar-py status: read this first

A headless, scriptable host for the Azahar 3DS emulator's libretro core, plus a Python layer. Public GPLv3, always publish-ready. What to do this hour: `docs/status/lazpy/1-in-progress/HANDOFF.md`.

## Now
- 1.17.0, closer to a real console (refusals and SD card times), is public since 2026-12-31 for the Mac, Windows and Linux. 3DS-MCP's own tests passed on it, with one emulated console and with three.
- 1.18.0, with system call and processor times and the first part of backwards debugging, passed every check on 2026-12-31: GitHub's Windows and Linux tests, fresh installs on the Mac and the PC, and the legal check. It is being published, as Guy approved.
- The version after that holds the rest of backwards debugging, the faster drawing times and the four features Guy chose. Its tests are done on Windows and Linux. 1.18.0 is joined into it, and the joined code is waiting for its tests on the Mac.
- The PC's shared install runs core lazpy.5 from our own build since 2026-12-23.

## Next
- Finish publishing 1.18.0 and the texts that go with it (laz-5600).
- Test the joined branch on the Mac, then prepare its release; publishing it needs Guy's own yes (laz-6000).
- Measure the values still missing on the real consoles: the program is being built; it needs the Mac on the consoles' Wi-Fi and Guy's yes to install it (laz-5600).
- Then plan the three things one of our 3DS ports asked for: a stick path, a pad profile and a measure of smooth motion (laz-6100).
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
- in-progress: `docs/status/lazpy/1-in-progress/4300-pip-install.md`
- in-progress: `docs/status/lazpy/1-in-progress/5600-closer-part-two.md`
- in-progress: `docs/status/lazpy/1-in-progress/5700-backwards-debugging.md`
- in-progress: `docs/status/lazpy/1-in-progress/5800-drawing-times-made-fast.md`
- in-progress: `docs/status/lazpy/1-in-progress/6000-four-chosen-features.md`
- files: 0 in `3-waiting-on-guy/`, 2 in `4-not-started/`, 173 in `5-done/`, 0 in `6-parked/`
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
