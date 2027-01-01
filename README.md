# libazahar-py
A headless host for Azahar's 3DS libretro core on macOS arm64, Windows x64 and Linux x86-64 (Linux: proven only in CI on software Vulkan, see Status), plus a Python layer: no window, several copies at
once, buttons and touch, screenshots, savestates, and guest memory on our own core. It is for automated tests of 3DS
homebrew, and it is named after libmgba-py. Short text steps (`press A; wait 30`) drive it from Python or the command
line, and a big game file can stay outside the saved states (`examples/steps_and_states.py`).
Unofficial: not affiliated with or endorsed by the Azahar project. Report libazahar-py issues here, not to Azahar.

Agents: read [docs/AGENTS.md](https://github.com/GuyShtainer/libazahar-py/blob/main/docs/AGENTS.md) first. Everything else: [docs/USING.md](https://github.com/GuyShtainer/libazahar-py/blob/main/docs/USING.md).

## Free to use, free to change

Use libazahar-py for whatever you like, and change it however you like. It is open source, and you do not need to ask.
It is made for testing 3DS homebrew: it has no console keys and does not run encrypted titles.

If it helped you develop something, I would like a credit, for example in your README or on your credits screen. This is a
request, not a condition of the licence. A line you can copy:

> Developed with the help of [libazahar-py](https://github.com/GuyShtainer/libazahar-py) by Guy Shtainer.

GitHub's "Cite this repository" button gives the same as a citation.

The licence is GPLv3 or later (`LICENSE`). If you use or change libazahar-py only for yourself, the licence asks nothing of you.
If you pass it on, changed or not, GPLv3 applies: include or offer its full source, include the licence, keep the notices, and
say that you changed it and when. An app that you only test with it keeps the licence you choose. If you pass on a script that
imports libazahar-py, or an app that contains parts of it, that script or app must follow GPLv3 too. The prebuilt cores are
under GPLv3 too. They contain code of Azahar and other projects, so keep the notices that come with them (`NOTICES.md`).
`LICENSE` has the exact terms; this is only a summary.

## Status

v1.23.0 is the latest published release, with semantic versioning from 1.0.0 (`docs/USING.md` says what is covered). 1.23.0 adds how often each screen shows something new, what the app asked of the SD card, a warning for a thread that is ready and gets no time, free memory over a run and a check of the sound, on new cores (lazpy.17, host ABI 20; `docs/release-notes/v1.23.0.md`). 1.22.0 adds a count of badly aligned 64-bit atomics (with a switch that makes them stop the app), a stop before a chosen system call or service request, and the source lines that ran as an lcov file, on new cores (lazpy.16, host ABI 19; `docs/release-notes/v1.22.0.md`). 1.21.0 adds an app's variables by their C names, waiting until a variable or the picture is right, a pytest plugin and a worn pad, on 1.20.0's cores (`docs/release-notes/v1.21.0.md`). 1.20.0 adds a stick path, also from a file, and a smoothness number for the top screen, live or from a recording, on 1.19.0's cores (`docs/release-notes/v1.20.0.md`). 1.19.0 adds a console's times for drawing (off by default), more backwards debugging (the last access, a step back, GDB's reverse commands), scripted keyboard answers, SD card failures on request and time by function, on new cores (lazpy.15, host ABI 18; `docs/release-notes/v1.19.0.md`). 1.18.0 adds a console's times for four system calls and for the processor's waits, both off by default, and backwards debugging (who wrote a value last), on new cores (lazpy.12, host ABI 15; `docs/release-notes/v1.18.0.md`). 1.17.0 adds settings, off by default, that refuse what a console refuses and give SD card work a console's times, on new cores (lazpy.11, host ABI 15; `docs/release-notes/v1.17.0.md`). 1.16.0 adds a guide for agents, crashes that let a run go on, HOME held, a network switch and faults on request, on new cores (lazpy.10, host ABI 15; `docs/release-notes/v1.16.0.md`). 1.15.0 adds which code ran, busy ticks and the New 3DS's fast mode and fixes three crashes, on new cores (lazpy.9, host ABI 14; `docs/release-notes/v1.15.0.md`). 1.14.0 adds a map of the screens a hunt reached, two builds side by side, a speed watch, the choice of an Old or a New 3DS, Linux files and a pip package (`docs/release-notes/v1.14.0.md`). 1.13.0 adds a crash hunter and fixes a crash of the emulator host after loading a state, on the same cores (`docs/release-notes/v1.13.0.md`). 1.12.0 adds a library of saved states, two live-session options and start-up arguments, on the same cores (`docs/release-notes/v1.12.0.md`). 1.11.0 adds text steps from Python, big data files that stay outside the saved states, and fixed console ids, on the cores of 1.10.0 (`docs/release-notes/v1.11.0.md`). 1.10.0 makes saving a state faster, on new cores (lazpy.8, host ABI 13; `docs/release-notes/v1.10.0.md`). 1.9.0 adds a log of the calls your app makes to the system and a list of what each frame drew, as debugging tools for your own app, on new cores (lazpy.7, host ABI 13; `docs/release-notes/v1.9.0.md`). 1.8.0 adds system controls (lid, battery, POWER, 3D slider, steps), a switch for each sound voice and each cheat, pictures of textures and depth, sound written voice by voice and more live commands, on new cores (lazpy.6 on both systems, host ABI 12; `docs/release-notes/v1.8.0.md`). 1.7.0 adds scripting calls such as callbacks and recording, going back to an earlier frame, disassembly, call stacks and a GDB server, IPS and BPS patches and unencrypted homebrew `.cia` files, and much cheaper pictures on Windows, on the core of v1.6.0 (`docs/release-notes/v1.7.0.md`). v1.1.0 added Windows; v1.2.0 added
a command line (`python -m libazahar doctor` and `run`), audio capture, image compare with a pass/fail example, and
errors that name their log; v1.3.0 adds the host prebuilt (no compiler needed), a recipe for running your own app in
GitHub Actions (`docs/CI.md`) and a gymnasium-style example; v1.4.0 adds exact-frame inputs, a guest fault record, a guest-exit watch, an ELF symbol reader, new cores (lazpy.3 on both systems) and host ABI 6 (`docs/USING.md` and `STATUS.md` list them). v1.5.0 adds live sessions (an emulator that stays open between calls), memory search, reset and in-memory states, motion, cheats and keyboard text, the right eye and a WAV microphone feed, HOME, and registers, single step, breakpoints and exact watchpoints on new cores (lazpy.4 on both systems, host ABI 10). v1.6.0 adds emulated cameras, NFC tags (made-up plain test tags), local wireless between copies in the emulator and states that follow their working folder, all on new cores (lazpy.5; the core of v1.5.0 does not have them), a live step that holds touch, sticks and buttons together, and Linux x86-64 built from source. It runs 3DS homebrew headless, with inputs, shots, SD files, savestates, many instances at
once and guest memory reads on our core; `STATUS.md` lists each item with the work that proved it. What does not work:
macOS before 15 and Intel Macs, audio playback (capture works on Windows and macOS: `docs/USING.md` section 12b), anything with a window,
and anything that is not homebrew.

New in 1.13.0: `python -m libazahar hunt states.ini` plays your app at random from your saved states and
reports crashes, fatal errors and screens that look stuck, each with its steps and pictures (`docs/USING.md` section 10c).
It has run on a Mac with this project's own test apps and two larger apps; on Windows only in the project's own tests, on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS.

New in 1.12.0: one INI file lists your saved states, and `states make` makes again only those that a
rebuild made old; `live start` takes `--fixed-ids` and `--leave-links-out`; `Emulator(args=)` gives a `.3dsx` app its
`argv` (`docs/USING.md` sections 2b, 10 and 10a). They have run on a Mac and one Windows PC with this project's
own test app; on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS.

New in 1.11.0: `emu.do("press A; wait 30")` and `run --steps` run text steps in one call, `sd_links=`
places a big data file that a saved state can leave out, and `fixed_ids=True` gives every new working folder the same made-up console ids
(`docs/USING.md` sections 2b, 10 and 10a). They have been tried on a Mac and one Windows PC with this project's own test
apps; on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS.

New in 1.10.0: saving a state is faster, and every rewind point is such a save (`docs/USING.md`,
"Lighter points"; core lazpy.8). On one quiet Windows PC, with development builds of the core, a save to a file took
0.32 s instead of 0.65 s in a large 3D scene. Not measured on a Mac or on Linux; no real 3DS.

New in 1.9.0: the call log and the draw list (`docs/USING.md` sections 12u and 12v; core lazpy.7). The log hides
nothing, so read it before you share it. They have been tried on a Mac and one Windows PC with this
project's own test app; on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS.

New in 1.8.0: system controls, voices, textures and cheat switches (`docs/USING.md` sections 12o, 12p and 14a), texture
and depth pictures, sound per voice and more live commands (sections 2b and 12q to 12t). Most need core lazpy.6. They have
been tested on a Mac and one Windows PC with this project's own test apps; on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS. `docs/USING.md`
says which calls are not tested on the real core. New in 1.7.0: the calls of sections 12h to 12n.

**Windows: proven on one PC.** The native Windows build (core, host library and Python layer, no WSL) was tested on
one machine: Windows 10 Pro 22H2, x64, an NVIDIA GeForce RTX 3060 with driver 610.88, and Python 3.10.11. CI adds Windows
Server 2025 for the build, the fast tests and a load test of the core, and since v1.3.0 the emulator tests on a software
Vulkan driver (best effort). Windows 11 and AMD and Intel GPUs are untested.
You build the host yourself in MSYS2, or take the prebuilt one ("No compiler" below); the core comes from the release. A GPU driver with Vulkan is required.

**Linux x86-64: proven in CI only**, on GitHub's machines with software Vulkan. From 1.14.0 the release has a Linux core
and host, and `fetch` downloads them. They need glibc 2.39 or newer (Ubuntu 24.04, Debian 13), the system's Vulkan loader
(`apt install libvulkan1` or `dnf install vulkan-loader`) and a Vulkan driver. What is not proven:
never run on a real graphics card or its driver (NVIDIA, AMD, Intel) on Linux; not run on a Linux desktop, on ARM Linux,
or in WSL; states and picture sums were compared only on software Vulkan. The camera, NFC tags and local
wireless passed this project's tests there; several copies started through `Pool` were not tested there. Linux is new in 1.6.0 (from source); v1.5.0 does not build there.

## Measured numbers

| What | Value | Scene | Load | Date | Source |
|---|---|---|---|---|---|
| Our core, 1 instance | 36.39x real time (2177.4 fps) | test app, light scene, core lazpy.1 | 10.9/9.4 | 2026-11-13 | docs/research/speed-table-e.md:27,3 |
| Our core, 3 instances, each | 19.71x, 19.76x, 19.70x real time (1179.4, 1182.0, 1178.5 fps) | test app, light scene, core lazpy.1 | 15.1/14.5 | 2026-11-13 | docs/research/speed-table-e.md:29,3 |
| Our core, 3 instances, peak memory each | 787, 807, 781 MB | test app, light scene, core lazpy.1 | 15.1/14.5 | 2026-11-13 | docs/research/speed-table-e.md:29,3 |
| Our core, host share of a batch without shots | 0.1% | test app, light scene, core lazpy.1 | 10.9/9.4 | 2026-11-13 | docs/research/speed-table-e.md:27,3 |
| Azahar's own core, 1 instance | 27.61x real time (1652.2 fps) | test app, light scene, core lazpy.1 | 16.6/32.8 | 2026-11-13 | docs/research/speed-table-e.md:36,3 |
| Azahar's own core, 3 instances, each | 15.48x real time (926.1, 926.3, 926.1 fps) | test app, light scene, core lazpy.1 | 35.9/36.3 | 2026-11-13 | docs/research/speed-table-e.md:38,3 |
| Our core, real scene, 1 instance | 550.4 fps, 9.33x real time | a large homebrew app drawing a 3D scene (not part of this project) | 3.1/4.8 | 2026-11-13 | docs/research/real-scene-v3.md:34,3 |
| Our core, real scene, 2 instances at once, total | 1057.9 fps (528.2, 529.7 each) | a large homebrew app drawing a 3D scene (not part of this project) | 5.5/4.8 | 2026-11-13 | docs/research/real-scene-v3.md:36,3 |
| Our core, real scene, 3 instances at once, total | 1586.4 fps (528.9, 528.9, 528.6 each) | a large homebrew app drawing a 3D scene (not part of this project) | 4.8/5.7 | 2026-11-13 | docs/research/real-scene-v3.md:37,3 |
| Our core, real scene, 4 instances at once, total | 2071.4 fps (517.6, 514.2, 520.0, 519.6 each) | a large homebrew app drawing a 3D scene (not part of this project) | 5.7/5.9 | 2026-11-13 | docs/research/real-scene-v3.md:38,3 |
| Our core, real scene, 4 instances, peak memory each | 952, 958, 956, 968 MB | a large homebrew app drawing a 3D scene (not part of this project) | 5.7/5.9 | 2026-11-13 | docs/research/real-scene-v3.md:38,3 |
| Azahar's own core, real scene, 1 instance, same window | 533.6 fps, 8.80x real time | a large homebrew app drawing a 3D scene (not part of this project) | 4.8/5.5 | 2026-11-13 | docs/research/real-scene-v3.md:35,3 |
| Our core, real scene, 1 instance | 561.4 fps, 9.38x real time | a large homebrew app drawing a 3D scene (not part of this project), core lazpy.1 | 3.85/4.43 | 2026-11-13 | docs/research/real-scene-j.md:22,1 |
| Our core, real scene, guest memory read | 0.024 ms per 4 KiB | a large homebrew app drawing a 3D scene (not part of this project), core lazpy.1 | 3.85/4.43 | 2026-11-13 | docs/research/real-scene-j.md:22,1 |
| Azahar's own core, real scene, 1 instance, quiet machine | 564.2 and 541.7 fps, 9.43x and 9.05x real time | a large homebrew app drawing a 3D scene (not part of this project) | 4.65/3.87, 4.24/4.37 | 2026-11-13 | docs/research/real-scene-j.md:20,21,1 |
| Azahar's own core, real scene, 1 instance | 334 fps, 5.6x real time | a large homebrew app drawing a 3D scene (not part of this project) | 26.7 (16:07) | 2026-11-12 | docs/research/spike-2-real-scene.md:32,1 |
| Azahar's own core, real scene, 1 instance, busy machine | 129 fps, 2.2x real time | a large homebrew app drawing a 3D scene (not part of this project) | 68-96 (16:09-16:11) | 2026-11-12 | docs/research/spike-2-real-scene.md:34,1 |
| Azahar's own core, real scene, 3 instances, each | 136-138 fps, 2.3x real time | a large homebrew app drawing a 3D scene (not part of this project) | 58 rising to 90 | 2026-11-12 | docs/research/spike-2-real-scene.md:35,1 |

Speed depends on the scene and the machine's load; the light rows are the test app on the earlier core lazpy.1,
the real-scene rows are the 3D scene of a large homebrew app. The 1-to-4-instance rows ran on an Apple M3 Pro (12 cores,
18 GB) with macOS 15.8.1; they set the default cap of 4 instances (`docs/research/real-scene-v3.md`). Load is the 1-minute load average (at the start and the end of a row; one number is the
start only). On the real scene at equal, low load the two cores match (all quiet runs 536-571 fps); the 2026-11-12
rows ran on a busy machine. The light rows of Azahar's own core ran at a higher load than ours, so the gap between
them is not a clean comparison.

## Requirements

macOS 15 or later on Apple silicon; Xcode command-line tools; Python 3.10 or newer (tested on 3.14 here; CI checks 3.10 from the first push; python.org or Homebrew; macOS's
own `python3` is 3.9); `curl`, `shasum` and `unzip` (stock). devkitARM is needed only to build the test app yourself.

Windows: x64 Windows, a GPU driver with Vulkan (the host loads `vulkan-1.dll` from System32; no Vulkan is shipped),
MSYS2 with its MINGW64 shell, and Python 3.10 or newer from the python.org Windows installer. The Makefile refuses the other MSYS2
shells.

## Install

### With pip, without a checkout (from 1.14.0)

From 1.14.0 you can install the package with pip, on macOS 15 or later on Apple silicon, on Windows x64 or on Linux x86-64
(see Status), with Python 3.10 or newer. You need no clone and no compiler. Use a virtual environment.

```sh
pip install libazahar-py
python -m libazahar fetch --testapp     # once: downloads the emulator files of this version and the test app
python -m libazahar doctor              # the last line reads "doctor: ok"
```

The package holds no binary. `fetch` downloads the host, our core and (on macOS) MoltenVK from their releases, checks each
file's size and sha256, and puts them in your user cache folder, about 69 MB of downloads on macOS and 15 MB on Windows.
It prints where the licences and the source are. Nothing is downloaded at any other time. The Linux files are
proven in CI on software Vulkan only (see Status). The [guide](https://github.com/GuyShtainer/libazahar-py/blob/main/docs/USING.md#1-install) says more. The routes below work from a clone.

### From a clone

1. `git clone https://github.com/GuyShtainer/libazahar-py && cd libazahar-py`
2. Run these commands from the repository folder:

<!-- docs_check: steps -->
```sh
sh tools/fetch.sh --moltenvk --headers --lazpy-core --testapp   # MoltenVK, headers, our core, the test app (sha256-pinned)
make                                                            # build/libazhost.dylib and build/azhost
python3 -m venv .venv && .venv/bin/pip install -e .             # the Python layer (from the repository)
.venv/bin/python examples/quickstart.py                         # prints "quickstart ok" (on our core, the default)
```

### No compiler (the prebuilt host)

A release from v1.3.0 on carries the host, already built: `libazhost` and `azhost`, attested by the release workflow
(in 1.12.0 and 1.13.0 the macOS zip was built on the maintainer's Mac and is not attested).
`fetch.sh --host` downloads the zip for your system, checks its sha256 against a pin in `tools/fetch.sh`, and puts the
two files where the Python layer looks for them (`build/`). You then need no compiler and no `make`
(no Xcode command-line tools to build with, no MSYS2 compiler), only `git`, `curl`, `unzip` and Python 3.10 or newer.
On a stock Mac, `git` and `python3` are shims for the command-line tools (the first `git clone` offers to install them,
and their Python is 3.9, too old): get git from Homebrew or take the repository as a GitHub source zip, and Python 3.10+
from python.org or Homebrew. On Windows this route passed a fresh-clone check of the full suite on the PC named below (a machine that also has a
compiler, so it shows that no build step runs, not that none is installed). On macOS it passed on a hosted runner from the
published v1.3.0 and v1.4.0 releases (the full emulator suite, no `make`; `STATUS.md` has the runs). A checkout from before v1.3.0 has no pins for
it: `--host` stops with one line saying so, and the build routes above still work.

macOS 15 or later on Apple silicon, from the repository folder:

<!-- docs_check: steps-nocc -->
```sh
sh tools/fetch.sh --moltenvk --host --lazpy-core --testapp      # MoltenVK, the prebuilt host, our core, the test app (sha256-pinned)
python3 -m venv .venv && .venv/bin/pip install -e .             # the Python layer (from the repository)
.venv/bin/python examples/quickstart.py                         # prints "quickstart ok" (on our core, the default)
```

Windows x64, in a shell that has `sh`, `curl` and `unzip` (the MSYS2 MINGW64 shell, or Git Bash), from the repository folder
(the python.org Python 3.10 or newer must be first on `PATH`):

<!-- docs_check: steps-nocc-win -->
```sh
sh tools/fetch.sh --host --lazpy-core --testapp                 # the prebuilt host, the Windows core, the test app (sha256-pinned)
python -m venv .venv && .venv/Scripts/pip install -e .          # the Python layer (from the repository)
.venv/Scripts/python examples/quickstart.py                     # prints "quickstart ok"
```

### Windows

Open the MSYS2 MINGW64 shell (not MSYS, UCRT64 or CLANG64). Clone into a short path with ASCII letters only, such as
`C:\src`: paths must be under 260 characters. Install the tools once, then run the steps from the repository folder
(the python.org Python 3.10 or newer must be first on `PATH`):

<!-- docs_check: steps-win -->
```sh
pacman -S --needed git make zip unzip curl mingw-w64-x86_64-gcc mingw-w64-x86_64-zlib   # once
cd /c/src && git clone https://github.com/GuyShtainer/libazahar-py && cd libazahar-py
sh tools/fetch.sh                                               # the libretro headers, the Windows core, the test app (sha256-pinned)
make                                                            # build/libazhost.dll and build/azhost.exe
python -m venv .venv && .venv/Scripts/pip install -e .          # the Python layer (from the repository)
.venv/Scripts/python examples/quickstart.py                     # prints "quickstart ok"
```

`USING.md` section 15 lists the Windows differences (file names, slot folder, priority, paths).

Build the test app yourself, instead of `--testapp` (needs devkitPro):

<!-- docs_check: steps-build -->
```sh
DEVKITPRO=/opt/devkitpro DEVKITARM=/opt/devkitpro/devkitARM PATH=/opt/devkitpro/devkitARM/bin:/opt/devkitpro/tools/bin:$PATH make testapp   # build/testapp.3dsx
```

## Example

<!-- docs_check: quickstart -->
```python
"""Boot the test app, hold A, take a shot, check what happened. Run from the repo root: python examples/quickstart.py"""
import shutil
import struct
import sys
from pathlib import Path

from libazahar import Buttons, Emulator

app = sys.argv[1] if len(sys.argv) > 1 else "build/testapp.3dsx"
work = Path("runs/quickstart")
shutil.rmtree(work, ignore_errors=True)
with Emulator(app, work) as emu:
    result = emu.run(300, inputs=[(150, Buttons.A)], shots=[300])      # A is held from batch frame 150 on
    log = (emu.sd / "testapp/log.txt").read_text().splitlines()
shot = result.shots[300]
sizes = [struct.unpack(">II", p.read_bytes()[16:24]) for p in (shot.top, shot.bottom)]
keys = [int(w[2:], 16) for line in log if line.startswith("f=") for w in line.split() if w.startswith("k=")]
if result.frames != 300 or result.stopped_by != "frames":
    sys.exit(f"quickstart failed: ran {result.frames} frames, stopped by {result.stopped_by}")
if sizes != [(400, 240), (320, 240)]:
    sys.exit(f"quickstart failed: screen sizes {sizes}")
if not keys or keys[0] & 1 or not keys[-1] & 1:
    sys.exit("quickstart failed: A is not in the app's log after the press")
print("quickstart ok")
```

## Two cores

| | Our core | Azahar's own core |
|---|---|---|
| Where it comes from | our release (`sh tools/fetch.sh --lazpy-core`), or `tools/build-core.sh` | Azahar's releases page, by hand, for comparisons |
| Input, shots, SD files, savestates | yes (laz-220, laz-320) | yes (laz-220) |
| Guest memory reads and writes, the watch list | yes (laz-330) | no: `NeedsLazpyCore` |
| Debug-text stop | yes (laz-320) | no: `NeedsLazpyCore` |
| Lid, battery, POWER, 3D slider, steps, voices, textures, cheat switches | lazpy.6 (from 1.8.0); run on a Mac and one Windows PC | no: `NeedsLazpyCore` |
| Call log, draw list | lazpy.7 (from 1.9.0); tried on a Mac and one Windows PC | no: `NeedsLazpyCore` |
| Exact repeats | yes (laz-320) | no: repeats are not exact |
| Poll-exact movies | not tested | no |

The library uses `LAZ_CORE` if set, else `dl/lazpy-core/azahar_lazpy_libretro.dylib` (where `fetch.sh --lazpy-core`
puts our core). After building it yourself, set `LAZ_CORE=build-core/azahar_lazpy_libretro.dylib`. Details are in
`docs/USING.md`.

## Docs

- [STATUS.md](https://github.com/GuyShtainer/libazahar-py/blob/main/STATUS.md): what works, what does not, what was dropped
- [docs/USING.md](https://github.com/GuyShtainer/libazahar-py/blob/main/docs/USING.md): the Python guide
- [docs/HOST-API.md](https://github.com/GuyShtainer/libazahar-py/blob/main/docs/HOST-API.md): the C library and the `azhost` command
- [examples/README.md](https://github.com/GuyShtainer/libazahar-py/blob/main/examples/README.md): three runnable examples
- [core/README.md](https://github.com/GuyShtainer/libazahar-py/blob/main/core/README.md): our patched core, its patches and its build
- [NOTICES.md](https://github.com/GuyShtainer/libazahar-py/blob/main/NOTICES.md): every component in the core

## Licence and credits

libazahar-py is GPLv3 or later (`LICENSE`). Azahar (GPLv2 or later) is by the Azahar and Citra teams. Our patched core binaries (macOS, Windows and Linux) are
distributed under GPLv3, with their complete source on the release page. MoltenVK (Apache-2.0) is downloaded by
`fetch.sh` or `python -m libazahar fetch` from its upstream, never included; the libretro headers are MIT. `NOTICES.md` lists every component in the
core. The idea and the name come from libmgba-py.

## Legal

Made for 3DS homebrew only. This repository and its releases contain no ROMs, game data, Nintendo system files, NAND data, console keys, Nintendo
certificates or encrypted titles. Our core is built without Azahar's built-in key data and default HTTP client certificate, and it loads no keys.
Nintendo 3DS is a trademark of Nintendo; this project is not affiliated with or endorsed by Nintendo or by the Azahar
project.
Windows is a trademark of the Microsoft group of companies. NVIDIA, GeForce and RTX are trademarks of NVIDIA
Corporation. Vulkan is a trademark of the Khronos Group. Linux is a registered trademark of Linus Torvalds. Ubuntu is a
trademark of Canonical Ltd. They are named here only to say what this was tested on;
this project is not affiliated with or endorsed by them.
amiibo is a trademark of Nintendo, named here only to describe the tag format the emulated reader expects.
