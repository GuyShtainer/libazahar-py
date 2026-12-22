---
asof: 2026-12-22 17:43
---
# libazahar-py status: read this first

A headless, scriptable host for the Azahar 3DS emulator's libretro core, plus a Python layer. Public GPLv3, always
publish-ready. What to do this hour: `docs/status/lazpy/1-in-progress/HANDOFF.md`.

## Now
- v1.5.0 is published on GitHub (2026-12-22): live sessions, feature parity with libmgba-py, HOME, right eye, microphone,
  registers, step, breakpoints and watchpoints. Its host and core run on the PC's shared install.
- Phase 15 is on GitHub's main and on the PC's shared install: one live step that holds touch, sticks and buttons together.
- Phase 16 is being built, at Guy's word. The plan is reviewed. Done and merged: audio capture on the Mac, the tag file and
  picture readers, the missing licence notices, the host side of camera, tags and wireless, the Linux host code, and the
  wireless test app, the host review's fixes, and the saved-state fix: after loading a state, older ones too, an app opens new
  files in its own folder. The camera and NFC tag core patches are merged too. All reach the shipped core with the rebuild at the end.
- Camera and tags now work from Python, the command line and live sessions (merged). The core patches were reviewed before the one rebuild; its five
  faults and three small wireless ones are fixed. All core patches now build and run together on the Mac and load old states. The Python base for wireless is finished and waits to be merged. Stopped half way for a restart: the Wireless class and the end-to-end checks (written, not yet run on the emulator).
## Next
- Phase 16: finish wireless in Python, and the first real Linux build when the Mac has room. Then one
  core rebuild, the runs on the Mac and the PC, one review, and the docs.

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
- in-progress: `docs/status/lazpy/1-in-progress/530-new-sd-file-after-restore.md`
- in-progress: `docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md`
- in-progress: `docs/status/lazpy/1-in-progress/1620-local-wireless.md`
- in-progress: `docs/status/lazpy/1-in-progress/1630-camera.md`
- in-progress: `docs/status/lazpy/1-in-progress/1640-nfc-tags.md`
- in-progress: `docs/status/lazpy/1-in-progress/1650-linux.md`
- in-progress: `docs/status/lazpy/1-in-progress/1660-amiitool-notice.md`
- files: 0 in `3-waiting-on-guy/`, 0 in `4-not-started/`, 124 in `5-done/`, 0 in `6-parked/`
<!-- generated:end -->

## How to change a status (one step)
`git mv` the item file to its new state folder, fill its Evidence, then run
`python3 -I tools/mkprogress.py && python3 -I tools/status_check.py --strict-handoff && python3 -I tools/map_check.py`
and republish `docs/progress.html` with `~/.claude/bin/republish.sh --apply docs/progress.html https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH`
(only inside the progress command or when Guy asks).
The Now and Next lines above are written by hand; they are the page's Now block, and Guy says when they change.

## Where everything else is
- `docs/map/README.md`: the map index (code, tools, plans, rules, runners).
- `docs/status/lazpy/<state>/`: one file per phase, step or ask. Open one only when you work on it; its last
  section holds the lessons and notes.
- `docs/status/templates/`: the format (from 3DPlatinum's design, via Gen3D).
- `docs/progress.html` is generated for Guy. Never read it to orient, never edit it.
