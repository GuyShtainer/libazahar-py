---
asof: 2026-12-26 12:27
---
# libazahar-py status: read this first

A headless, scriptable host for the Azahar 3DS emulator's libretro core, plus a Python layer. Public GPLv3, always publish-ready. What to do this hour: `docs/status/lazpy/1-in-progress/HANDOFF.md`.

## Now
- v1.9.0 is published on GitHub (2026-12-26 09:31), with a new emulator core and host for the Mac and Windows: a log of the system calls an app makes, and a list of what each frame drew.
- The published version installs from GitHub and runs its example on the Mac and on the PC; the same files passed the full suite on the PC (2010 passed, 0 failed). The new features were not tried on Linux or on a real console.
- v1.8.0 (2026-12-25) brought lid and sleep, battery, POWER, the 3D slider, single sound channels, textures and depth as pictures, and code changes that work at once.
- The PC's shared install runs core lazpy.5 from our own build since 2026-12-23.
- Linux x86-64 builds in GitHub's CI: 1736 fast tests and 105 emulator tests pass on software Vulkan. 14 more need a test app that machine does not have, so that job is red. Not tested there: other distributions, real graphics cards, camera, tags, wireless, several copies at once.
## Next
- The next version, 1.10.0: saving a state is faster, which also helps rewind. On one quiet Windows PC, with development builds, a save to a file took 0.32 s instead of 0.65 s in a large 3D scene; copying the SD folder is unchanged. New cores and the release tests are under way (laz-3200).
- Small and open: how long a saved state takes on a quiet Mac (laz-1900). The call log is measured: about 5 % of the speed while it is on, nothing measurable while it is off (test app, PC).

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
- in-progress: `docs/status/lazpy/1-in-progress/3400-phase-34-steps-linked-game-file-fixed-ids.md`
- in-progress: `docs/status/lazpy/1-in-progress/3500-phase-35-release-1-11-0.md`
- files: 0 in `3-waiting-on-guy/`, 1 in `4-not-started/`, 152 in `5-done/`, 0 in `6-parked/`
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
