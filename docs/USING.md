# Using libazahar-py

**Agents: read [AGENTS.md](AGENTS.md) first** (`python -m libazahar guide` prints it): one call per task, what
proves it, and the traps.

A headless Azahar for 3DS homebrew: no window, many copies at once, inputs, screenshots, SD files, savestates, and
guest memory on our own core. Plain sections. This guide makes no speed claim; the README's table has the numbers, each
with its scene, load and date. "The stock core" means Azahar's own libretro core; "our core" is the patched build
(`azahar_lazpy_libretro`, section 17).

You may use and change libazahar-py freely; a credit is welcome when it helped you develop something (the README's
"Free to use, free to change" has a line to copy).

The promise (semantic versioning from 1.0.0): until 2.0, these change only in compatible ways, and additions come in
minor releases. They are `libazahar.__all__` (names, arguments, return types, error classes), the C functions in
`host/azhost.h` at source level (names and meaning; struct layouts may grow, so C callers rebuild for each release),
the `azhost` command line with its exit codes and summary keys (section 3), the input-script format (section 4a), the
option-profile format (section 14) and the first table of section 15. The host library and the Python package are one
unit: use both from one checkout or one release. A savestate loads in later 1.x releases on the same core revision.
The modules `libazahar.images` and `libazahar.elf` are outside `__all__`, yet the names listed under them in section 20
are promised too, from 1.4.0.
The additions of 1.5.0 (live sessions, the phase 11 and 12 methods, the debugging calls) are promised from 1.5.0. Those marked lazpy.4
in their sections (HOME, `regs`, `step`, `breakpoints`, `watchpoints`, `exact_watch`) need that core and raise
`NeedsLazpyCore` on an older one; the rest works on the cores it says. v1.4.0's Python refuses a lazpy.4 core, so use the 1.5.0
Python with it.
The additions of 1.6.0 (the camera and NFC tag calls, local wireless, the live `combo` step) are promised from 1.6.0. The
camera, tag and wireless calls need core lazpy.5 and raise `NeedsLazpyCore` on an older one. v1.5.0's host refuses a
lazpy.5 core, so use the 1.6.0 Python and host with it.
The additions of 1.7.0 (callbacks, freeze, `press`/`release`/`keys`, recording, `username=`, `birthday=`,
`patch=`, `mods=`, `save_dir`, `.cia` files, `save_state(thumbnail=True)`, the new `stopped_by` values, `disasm`,
`backtrace`, `gdb_server` and rewind; sections 10, 12h to 12n, 14a) are new in 1.7.0 and promised from 1.7.0.
`STATUS.md` says what has been tried.
The system controls, voices, textures and cheat switches (sections 12o, 12p and 14a) and the texture, depth
and sound files (sections 12q to 12s) are new in 1.8.0 and promised from 1.8.0, as are the new `run` flags and live commands (sections 2a and 2b).
The calls that need core lazpy.6 raise `NeedsLazpyCore` on an older one. v1.7.0's host refuses a lazpy.6 core, so use the 1.8.0 Python and host with it. They have been tested on a Mac and
one Windows PC with this project's own test apps; on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS. Not every call is covered: the sections say what is not
tested on the real core.
The call log, the draw list, the live verbs `calls` and `draws`, `set calls=` and `draws=` and `run --calls` (sections
12u, 12v, 2a and 2b) are new in 1.9.0 and promised from 1.9.0. They need core lazpy.7; an older core raises
`NeedsLazpyCore`. v1.8.0's host refuses a lazpy.7 core, so use the 1.9.0 Python and host with it. They have been tried
on a Mac and one Windows PC with this project's own test app; on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS. The
sections say what is not tested.
1.10.0 adds no call. The additions of 1.11.0 (`Emulator.do` and `run --steps`, `sd_links=` and `leave_links_out`,
`fixed_ids`; sections 2a, 2b, 10 and 10a) are promised from 1.11.0.
The library of saved states (`StateLibrary`, the fields of `StateStatus` and `MadeState` in `libazahar.library`, the
`states` command and its INI file; section 10), `args=` (section 10a) and `live start --fixed-ids` and
`--leave-links-out` (section 2b) are new in 1.12.0 and promised from 1.12.0. They need no new core; `args=` needs the
lazpy core. They have been tried on a Mac and one Windows PC; on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS.

## 1. Install

`python3 -m venv .venv && .venv/bin/pip install -e .` (the worker runs `python -I`, so a venv, not the user site).
From a clone, install it editable: the package then finds the repo (`build/`, `dl/`, `host/`) from its own folder
(a plain install of a clone must set `LAZ_ROOT`). Without a clone, see "An installed package" below. Needs macOS 15 or later on Apple silicon, Windows x64 (section 15a) or Linux x86-64 with glibc 2.39 or newer, and Python 3.10 or newer (macOS's own `python3` is 3.9).
Linux x86-64 is proven in CI only (software Vulkan). From 1.14.0 the release has Linux files, which `fetch` downloads; they
need the system's Vulkan loader (`apt install libvulkan1` or `dnf install vulkan-loader`; `doctor` names it when it is
missing) and a Vulkan driver (`mesa-vulkan-drivers`). Never run on a real graphics card or its driver (NVIDIA, AMD, Intel)
on Linux. Not run on a Linux desktop, on ARM Linux, or in WSL. States and picture sums were compared only on software
Vulkan. From a clone you can also build both yourself: the core with `tools/build-core-linux.sh --build`, the host with
`make`, and the headers and the test app with `sh tools/fetch.sh`.
`make` builds the host; `sh tools/fetch.sh --moltenvk --headers --lazpy-core --testapp` fetches MoltenVK, the headers,
our core and the test app, each sha256-pinned. The README's Install section is the full route, with its own Windows steps.
`fetch.sh` takes these flags: `--moltenvk` (macOS only), `--headers`, `--lazpy-core`, `--testapp`, `--host` and
`--force`. `--host` (from v1.3.0) downloads the prebuilt host for your system, checks it against its pinned sha256 and
puts `libazhost` and `azhost` in `build/` (`.dylib` and no suffix on macOS, `.dll` and `.exe` on Windows), so no
compiler is needed; it is never part of the default set, and a plain `--host` replaces a host you built with `make` (a host already identical to the release's is left alone). The README's
"No compiler" section has the steps.

### An installed package (from 1.14.0)

The wheel holds the Python code, the list of pinned files and the two option profiles. It holds no binary. After
installing it, run this once:

```sh
python -m libazahar fetch [--testapp] [--force]
```

- It downloads the host, our core and (on macOS) MoltenVK; `--testapp` adds the test app, which `doctor` boots.
- Each file is checked by size and sha256 before it is opened. A file that is already good is not downloaded again;
  `--force` downloads all of them again.
- The files go to `bin-<version>` in your cache folder: `~/Library/Caches/libazahar-py/` on macOS,
  `%LOCALAPPDATA%\libazahar-py\` on Windows, `$XDG_CACHE_HOME/libazahar-py/` or `~/.cache/libazahar-py/` on Linux. The licences are in `licences/` there; the last line of `fetch` also gives
  the release page with the source.
- You can delete that folder at any time. Run `fetch` again to get it back.
- A new version of the package uses a new folder, so host and core never mix. Delete old folders when you are done.
- A savestate needs the same core. A newer version may bring a newer core, and then your states must be made again.
- It exits 0, or 1 with one line that names the address and the reason. On Linux with a release that has no Linux files (before 1.14.0) it
  exits 1: build from source. In a clone it exits 1 too: there, `tools/fetch.sh` is the way.
- `import` and `Emulator()` never download. The `LAZ_*` variables (section 15) still win over these files.

### Run from a release, not from the working tree

Scripts that run from a checkout you also edit or pull get every change at once, half-done ones too. Give them a second
clone at a release tag, one folder per version (`vX.Y.Z` is the tag you want):

```sh
git clone --branch vX.Y.Z https://github.com/GuyShtainer/libazahar-py libazahar-py-X.Y.Z
cd libazahar-py-X.Y.Z
sh tools/fetch.sh --moltenvk --host --lazpy-core --testapp     # macOS; on Windows leave out --moltenvk
python3 -m venv .venv && .venv/bin/pip install -e .            # Windows: python, and .venv/Scripts/pip
.venv/bin/python examples/quickstart.py                        # Windows: .venv/Scripts/python
```

Your scripts run with that folder's `.venv`, so the folder they use is the version they use. `LAZ_ROOT`, `LAZ_HOST`,
`LAZ_CORE` and `LAZ_MVK`, when set, point away from it: unset them. To change over, make the new version's folder beside
the old one, run your tests with its `.venv`, then point your scripts at it and keep the old folder until you are done
with its states (a state may not load on another core).

A host and a Python layer of different versions are refused with `ABI mismatch: ... the host and the Python code are of
different versions: run `make` or `tools/fetch.sh --host``. Run one of the two in the folder of the Python code you use:
`make` builds the host from that checkout, `sh tools/fetch.sh --host` fetches the release's host.

## 2. Paths and environment

Every variable is in the table in section 15. An instance folder `workdir/` holds `host.log`, `host.map`, `shots/` and
`sys/Azahar/sdmc/` (the SD card; `emu.sd` is that path). `sd_seed` is a folder (never named `sdmc`) whose contents are
copied onto the SD card: before boot, or with `state=` after the restore, so seed files land on top of the snapshot.
Reusing `workdir` keeps everything under `sys/`, the SD included; `sd_seed` is copied on top and nothing is cleared. For
a warm shader cache and a clean SD, pass `fresh_sd=True`: it empties `workdir/sys/Azahar/sdmc/` before the seed is
copied and keeps the rest of `sys/` (it refuses an SD folder that is a symlink).

## 2a. The command line

`python -m libazahar --help` lists these commands (`doctor`, `run`, `info`, `make-test-tag`, `fetch`, `live`, `states`, `sound` (section 12zg), and `compare`, `speed`, `hunt` and `reached`, sections 21, 22, 10c and 12w), and each has its own `--help`. Nothing here needs more than the
standard library. The package declares no console script, so use `python -m libazahar`.

`python -m libazahar doctor` prints the OS, Python, the host library (path and ABI number), the core (path), the slots
in use and, if the test app is present (`build/testapp.3dsx` in a clone, else the one `fetch --testapp` stored), a 60-frame boot of the test app with the core's name and version and the
Vulkan device lines from that boot's `host.log` (`vulkan: unknown` when there was no boot or the log has none). It exits
0 when every part works, else 1. Without the test app the boot is skipped, the core's version is not shown, and the last
line reads `doctor: ok (boot skipped: no test app)`. The slot check tries one slot at a time and lets go of it at once,
so at most one is held, for a moment; an acquirer with a zero timeout can still lose that moment. The PIDs of the
holders come from `lsof` on macOS and Linux and from the Restart Manager on Windows, and read `unknown` when neither
can tell. v1.6.0 and earlier print `unknown` on Windows.

`python -m libazahar fetch` (from 1.14.0) downloads the emulator files for an installed package (section 1).

`python -m libazahar info APP [--json]` prints the title information of a `.3dsx`, `.cia`, `.cxi` or `.3ds` file without
booting anything: `path`, `kind`, `short_title`, `long_title`, `publisher` (the SMDH, English first, else the first
language that has a title), `title_id` and `product_code` (an NCCH header; a `.3dsx` has neither, and v1.6.0 and
earlier give none for a `.cia`). A file without an SMDH gives empty names. `--json` prints `{"ok", "exit_code", "title"}`. A missing file or
one that is none of those four formats exits 2 with `ArgumentError: ...` (with `--json`, the error object of `run`).
The same data is `libazahar.title.title_info(path)` and `Emulator.title`.

From 1.11.0 `run` also takes `--steps TEXT|@FILE` in place of `--frames` and `--inputs` (section 2b), `--fixed-ids`
(section 10a), and `--leave-links-out` with `--save` (section 10, "A big game file outside the states").

From 1.12.0 `python -m libazahar states list|make|path FILE` works with a library of saved states (section 10, "A library of
states").

Local wireless has no command line form yet: use `Wireless` from Python (section 12g).

`python -m libazahar run APP --frames N [--inputs FILE] [--shot F ...] [--state P] [--save P] [--json]` boots `APP`,
runs `N` frames and prints one summary line (`frames= stop= first= last= vblanks= wall=`), the shot paths, and the
working folder. `--inputs` reads the script of section 4a; its records are the whole held state, so each becomes the
button mask, a touch or a lift, the circle pad and (a 9-field record) the C-stick on that frame. `--shot` is a batch frame and may repeat. `--state`
boots from a savestate and `--save` writes one after the run (not after a guest exit). `--frames` and `--shot` must be 1 or
more, and a shot or input frame beyond `--frames` is a bad argument; all of that, and the script, is checked before the
working folder is made or anything boots. `--elf PATH`, `--watch TARGET:WORDS` and `--watch-every N` read guest memory
(our core only; on the stock core the run exits 13 with `NeedsLazpyCore`). `--elf` names the app's ELF, the source of symbol
names (default: `APP` itself when it ends in `.elf`). `--watch` may repeat, at most 32 times: `TARGET` is an address (`0x`
hex or decimal) or `NAME` or `NAME+OFFSET` from the ELF, and `WORDS` is 1 to 256 u32 words; the split is at the last `:`.
`--mic FILE` feeds a WAV as the microphone (section 12c). `--break ADDR|SYM` (repeatable, at most 64), `--watchpoint TARGET[:LEN][:r|w|rw]` (repeatable, at most 16; not `--watch`, which samples memory), `--home` and `--exact-watch` set the debug features of section 12d; a bad spec exits 2 before anything boots. When the batch ends on a debug stop, `--json` gains the keys `stop` (`reason`, `addr`, `value`, `size`, `pc`, `pc_exact`, `tid`) and `regs` (`r`, 16 ints, and `cpsr`), both null otherwise, and the summary prints a `stop ...` line and one `r0=... r15=... cpsr=...` line; `--save` is skipped on a debug stop (a save fails while a stop is unread). `--watch-every N` (1 to 100000, default 1) reads after every N-th frame and after the last; a long run with one row per
frame does not fit the 4 MiB row area, so raise it. The summary then ends with the last row on one line,
`watch frame=F status=S TARGET=<hex bytes> ...`, each TARGET as typed. With `--json` the object gains the key `watch`
(only when `--watch` was given): a list of `{"frame", "status", "data"}` rows, `data` one little-endian hex string per
entry, also after a guest exit (exit 10); on an error it is `null`. A bad entry (no `:`, WORDS outside 1 to 256, an address
past `0xFFFFFFFF`, a name with no ELF, an unknown or ambiguous name, an ELF that cannot be read) prints `UsageError:
--watch 'ENTRY': <reason>` and exits 2 before the folder is made or anything boots. `--workdir DIR`, `--sd-seed DIR` and `--timeout S` set the working folder
(default: a new temporary one, which is kept), the SD seed and the no-progress limit. A default folder holds the shots
and also the instance files (a 4.9 MB `host.map`, the SD and the shader cache), and every run without `--workdir`
boots cold: pass `--workdir` to reuse a warm cache. The replay flags (our core only, from core lazpy.3) are the ones `live recipe` prints (section 10a):
`--exact-inputs` applies each input on its own frame, `--stop-on-fault` ends the batch at the first unmapped CPU access
and exits 11 (the summary gains a line `fault <kind> addr=0x.. pc=0x.. size= frame= count=`, and with `--json` the object
gains a top-level `fault`, the `MemoryFault` as an object or `null`), and `--sd-file SRC=REL` and `--sd-link SRC=REL`
(each may repeat, as in `live start`) build the SD card by the same order as a live session: the `--sd-seed` tree first
(big seed files cloned or hard-linked), then the links, then the files, which replace whatever is at their path. With
either of the last two, `run` builds the SD itself before it boots (after the boot when `--state` is given) and the seed
is not passed to the emulator. On Windows and Linux `--sd-link` links your own file, so an app that writes to it, or to a hard-linked seed file, changes the original;
after a run that ends without an error, `run` says so in one line on stderr (`sd-link: the source of ... changed`),
with no new exit code. The safe way is `--leave-links-out` or `Emulator(sd_links=)` (section 10). A pair with no `=` or a bad `REL` exits 2 before the working folder is made.

Camera and tag flags of `run` (core lazpy.5; an older core exits 13). `--camera [WHICH=]FILE` (repeatable) is the PNG the
guest's cameras show from the start, and `--camera-at FRAME:[WHICH=]FILE|none` (repeatable) changes it before that batch
frame; `WHICH` is `all` (the default), `outer`, `outer_right`, `outer_left` or `inner` (section 12e). `--nfc FILE` puts a
tag file on the reader before frame 1, `--nfc-at FRAME:FILE|none` (repeatable) puts one on or takes it off before that
frame, and `--nfc-out FILE` writes the tag's bytes after the run, with what the guest wrote (section 12f); `--json` then
has the key `nfc_out`. A folder or a read-only file as `--nfc-out` is refused before the boot; when the write fails after the run, the state of `--save` is still saved and the result printed, with the error on stderr (and in `error` of `--json`) and exit code 13. `FRAME` is the digits before the first `:`, so a Windows path works. Frames must rise and lie in 1
to `--frames`; that, every picture and every tag file are checked before anything boots (exit 2). A file named `none` is
given as `./none`.

Controls, film and boot flags of `run` (from 1.8.0). `--set FRAME:KEY=VALUE` (repeatable) changes a
small control so that batch frame FRAME, 1 to `--frames`, is the first to see it; one frame's pairs apply in the order
given. The keys:

| Key | Value |
|---|---|
| `lid` | `open` or `closed` |
| `battery` | 0 to 5 |
| `charging`, `adapter` | `on` or `off` |
| `power` | `press` |
| `slider` | 0 to 1 |
| `steps` | `TOTAL` or `TOTAL/PER_HOUR` |
| `mute` | the whole set of muted voices: `0,3`, or `none` |
| `cheat:NAME` (`cheat:#N` is by index) | `on` or `off` |
| `freeze:TARGET` | `HEX` (1 to 64 bytes in memory order, no `0x`) or `off` |
| `textures` | `on` or `off`: the watch of section 12q; `off` also stops the draw list (section 12v) |
| `calls` | `on`, `off` or `services`: the call log of section 12u (from 1.9.0; core lazpy.7) |
| `draws` | `on` or `off`: the draw list of section 12v (from 1.9.0; core lazpy.7); `on` also switches `textures` on |

The line is cut at its last `=`. Every pair is checked before the first is applied (an unknown key or a bad value, a
cheat that is not loaded, a freeze target that does not resolve, `off` for something not frozen): exit 2, and the
message names the pair. A pair the emulator refuses at its frame, such as `power=press` with the lid closed, ends the
run with its error, and the message lists the pairs already applied. The calls behind the keys are in sections 12i, 12o,
12p and 14a, with their limits. `--record FILE` films the run (`Emulator.record`, section 12j; `.mp4 .mkv .mov .webm`
need ffmpeg, `.png` needs none). `--calls` (from 1.9.0) logs the calls the app makes to the system from the first frame
(`--calls services`: service requests only; section 12u) and writes the newest ones to `calls.txt` in the work folder:
the line `calls: PATH`, or the `--json` key `calls_path`. **The log hides nothing: read it before you share it.**
`--username NAME` (1 to 10 characters; not with `--state` or `--keyboard-text`),
`--birthday MM-DD` (not with `--state`), `--patch FILE` (an IPS or BPS file, applied to a copy; use it on an app you built
or are allowed to change) and `--mods DIR` (a folder of replaced files, booted from a copy) are the `Emulator`
arguments of sections 14a and 12m. On the real core, on a Mac and a
Windows PC, a replay with `--set` gave the same app log and last picture as its session; the other flags ran once each.

`python -m libazahar make-test-tag OUT [--serial N] [--name TEXT] [--character N] [--app-id N]` writes a made-up tag file
for testing your own homebrew and prints its path and size (`make_test_tag`, section 12f).

`--json` prints one object. On success: `ok`, `exit_code`, `workdir`, `result` (every field of `RunResult`, with the
paths of the shots; arrays and bytes are left out), `saved` (or `null`) and `save_dir` (the app's save folder, or `null`
when the core cannot give it; section 12m). After a guest exit: `ok` false, `exit_code`
10, `result` filled (`stopped_by` is `guest_exited`) and `saved` `null`, with no `error`. On an error: `ok` false, `exit_code`, `workdir` (`null` when the error
came before the folder was made) and `error` with `class`, `message`, `workdir` and `log_path` (the last two are `null`
when the error has no instance behind it). The exit codes are those of section 3: 0, 2 (a bad argument or flag), 3 (boot failed), 10 (the guest
exited), 11 (a guest error), 12 (timed out), 13 (the worker or host crashed or could not run, including an
`OSError` such as a folder that cannot be made). `run` exits 1 only for a bug (a Python traceback).

## 2b. Live sessions

A live session keeps one emulator open between calls, so a caller can drive it step by step: press, look at a shot,
decide, press again. `python -m libazahar live VERB NAME ...` (or `from libazahar import live`). Every call opens one
connection to the session's holder, sends one request and closes; any number of processes can talk to one session, and
calls are served one at a time. The output is one JSON object (it always has `ok` and `exit_code`); `--plain` prints
lines instead and refuses `--embed`. A bad flag or argument (and `LAZ_LIVE_MAX` that is not a number) also prints one
JSON object with exit 2, and a bug inside a verb prints one with exit 13: never usage text or a traceback (`--plain`
keeps lines). For replaying a session's recorded inputs see section 10a (`recipe`).

Verbs: `start NAME APP [--sd-seed DIR] [--sd-file SRC=REL]... [--sd-link SRC=REL]... [--link-min MB] [--state P]
[--idle MIN] [--log REL] [--no-exact] [--fault die|off] [--max N] [--slot-wait S] [--boot-timeout S] [--no-wait]
[--elf P] [--watch TARGET:BYTES]... [--motion] [--cheats FILE] [--keyboard-text TEXT] [--stereo] [--mic FILE] [--home] [--exact-watch] [--camera [WHICH=]FILE]... [--username NAME] [--birthday MM-DD] [--patch FILE] [--mods DIR] [--rewind[=EVERY,KEEP,MB]] [--past] [--speedup] [--strict] [--align-stop] [--times NAMES] [--fixed-ids] [--leave-links-out] [--keep] [--installed FILE]...`; `symbols NAME [PATTERN]`; `where NAME`; `poke NAME TARGET HEX|--u32 V`; `var NAME [PATH] [--set VALUE] [--names PATTERN]`; `wait-until NAME FRAMES --var "PATH OP VALUE"|--picture FILE [--screen top|bottom] [--box X,Y,W,H] [--max-delta D] [--max-pixels P] [--every N] [--wait S] [--timeout S]` (both: section 12zb); `inject NAME hang|abort|break|undo [--tid N]`; `reboot NAME [--shot]`; `wait NAME [--timeout S]`; `do NAME STEPS|-|--b64 TEXT [--no-shot] [--audio] [--embed all|last|none] [--wait S]
[--timeout S]`; `shot NAME`; `peek NAME TARGET LEN`; `threads NAME`; `domains NAME`; `search NAME VALUE [--width W] [--domain D]... [--limit N]`
and `search NAME --narrow OP [VALUE]`; `reset NAME [--shot]`; `regs NAME [--tid T]`; `step NAME [N]`; `break NAME add|del|clear|list [ADDR|SYM] [--call WHAT]`; `watch NAME add|del|clear [SYM|ADDR[:LEN][:r|w|rw]]`; `continue NAME [FRAMES]`; `camera NAME FILE|none [--which W]`; `nfc NAME place FILE`, `nfc NAME remove [--out F]`, `nfc NAME read --out F` and `nfc NAME state`; `save-state NAME P [--timeout S]`; `load-state NAME P [--no-show] [--timeout S]`; `set NAME KEY=VALUE...`; `record NAME [FILE] [--stop] [--screens S] [--every N] [--no-audio]`; `smooth NAME --box X,Y,W,H [--small X,Y,W,H] [--max-shift N]` and `smooth NAME stop [--limit L] [--holds N] [--json]` (protocol 18, section 12z); `backtrace NAME [--tid T] [--limit N]`; `back NAME FRAMES`; `past NAME changed ADDR [--length N] [--go]`, `past NAME fault` and `past NAME stop [N]` (protocol 15, section 12x); `textures NAME [FILE]`; `depth NAME [FILE]`; `calls NAME [--last N]`; `draws NAME`; `stems NAME DIR [--frames N]`; `status NAME`; `copy-sd NAME REL DEST`; `last
NAME`; `stop NAME [--keep]`; `list [--all]`; `clean [--all] [--older-than H]`; and `recipe`, which section 10a
describes. `NAME` is 1 to 32 characters of `A-Z a-z 0-9 _ -`.

Steps for `do` (joined by `;` or newlines):

| Step | Frames it costs | What it does |
|---|---|---|
| `press KEYS [N]` | N + 1 (default N 6) | the keys go down on the next frame and come up at frame f + N |
| `hold KEYS N` | N | the keys are down for N frames (they come up at f + N) |
| `down KEYS`, `up KEYS` or `up all` | 0 | change the held keys now, for the steps after it |
| `touch X Y [N]` | N + 1 (default N 4) | the touch is down for N frames and lifts at f + N |
| `drag X1 Y1 X2 Y2 N` | N + 2 | the touch goes down at X1 Y1 on the first frame, moves in a straight line (N + 1 points, the last exactly X2 Y2 on frame f + N) and lifts on f + N + 1 |
| `until FILE TEXT N` | up to N | runs until the SD file FILE (relative, no `..`) holds TEXT (1..255 bytes, spaces allowed; checked every 30 frames), at most N frames. Last step only: a step after it is an error. The reply's `stopped_by` is `sd_text` when it hit, and the automatic last shot is taken where it stopped |
| `circle X Y N` | N | the circle pad is held at X Y for N frames, then returns to centre |
| `cstick X Y N` | N | the C-stick is held at X Y (-32767..32767, up is positive) for N frames, then returns to centre; ZL and ZR are keys (`press ZR 6`, `hold ZL 10`) |
| `path circle X0 Y0 X1 Y1 N`, `path cstick ... N`, both with one N, or `path @FILE` | N, or one a line of FILE | the stick moves, one value a frame, then returns to centre on the frame after. See **The stick path** below |
| `combo [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N` | N | each part given (in any order, each at most once, at least one) goes down on the same frame; after N frames the touch lifts, the sticks centre and the keys go back to the mask held before the step. A part left out is not touched (`down B; combo touch 160 120 30` keeps B held). KEYS join with `+` as in `hold`; HOME is refused (use `home`). Limits as for the separate steps. Needs live protocol 7. Two combos in a row keep the finger down: the lift and the next touch land on one frame and the later one wins; a lift the guest can see needs `wait 1` between them, and the same holds across two `do` calls. A breakpoint or watchpoint stop inside a combo drops the releases (as for `touch` and `cstick`): everything stays held; let go with `up all` for keys and a 1-frame `combo` with the same touch and centred sticks. After a stop in a later frame (not frame 1) that frame's input may already be in the guest while the session does not list it: after `continue`, let go with `down KEYS; wait 1; up all`, and a 1-frame `combo` for touch and sticks |
| `motion AX AY AZ GX GY GZ N` | N | the accelerometer (milli-g, 3DS axes, limit 16000, lying flat is `0 0 -1000`) and gyro (milli-degrees per second, limit 1000000) are held for N frames, then return to neutral. Needs a session started with `--motion` (exit 2 otherwise) and live protocol 4. Accel reaches the guest exactly; the gyro only roughly (section 6b) |
| `home [N]` | N + 1 (default N 6) | HOME is held for N frames like `press`. Needs a session started with `--home` (exit 2, "start the session with --home" otherwise) and live protocol 6 |
| `wait N` | N | run N frames with the input as it is |
| `shot` | 0 | a shot of the frame now |

A release that ends a `do` (the last step is a `hold`, `circle`, `cstick`, `path`, `motion` or `combo`, or a lone `down` or `up`) is applied exactly at the start of the next frame run (exact inputs on), so the guest sees N whole frames; with `--no-exact` it is set at once, as before.

**The stick path.** A thumb does not jump from the middle to full. `path` moves a stick by one value every frame.
It needs live protocol 18 in a session.

```
path circle 0 0 0 32767 120                               a slow push from 0 to full up in 120 frames
path circle 0 0 0 32767 cstick 0 0 20000 0 30             both sticks at once
path @walk.txt                                            your own values
```

- Values are the same as for `circle`: -32767..32767, up is positive. The first of N frames has X0 Y0, the last has
  X1 Y1, a straight line between. With N = 1 the stick has X1 Y1. Two paths in a row show the meeting point for two
  frames. For a curve with no pause, use a file.
- **The file** is UTF-8 text. Each line is one frame: `CX CY`, or `CX CY SX SY` with the C-stick. Spaces or commas
  split the values. `#` starts a comment. All lines have the same number of values. At most 36000 frames.
- **Whose folder.** A relative name counts from the folder of the file that holds the step: the `--steps @FILE` file,
  a steps file of `compare` or `speed`, a state library. In typed steps (`emu.do`, `live do`, `run --steps TEXT`) it
  counts from your current folder. `hunt` and the scene calls do not take `path @`.
- **The name** cannot hold a space, `;` or `#`: the step language cuts there. For such a name use
  `emu.run(frames, inputs=libazahar.stick_path(file))`.
- **Short text.** Replies, recipes and error lines do not show the values. They show
  `path walk.txt (120 frames, 1a2b3c4d)`; the eight characters change when a value changes. The recipe of a session
  holds the plain input records, so a replay does not need the file.
- **Hold a direction for at least two frames** if the app thinks 30 times a second. It can miss a shorter one.
- A breakpoint or watchpoint stop inside a path drops the return to the middle: the stick stays held.
- The C-stick value in the guest is cut off, not rounded, and is not averaged over polls.
- `stick_path(rows_or_file, start=1)` gives the `(frame, Circle)` and `(frame, CStick)` pairs of a path for
  `run(inputs=)`, only where a value changes, and the return to the middle.

**The same steps without a session: `Emulator.do` and `run --steps` (from 1.11.0).** `emu.do(text)` runs the steps of
the table above and returns the `RunResult` of `run`:

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/steps") as emu:
    result = emu.do("wait 90; press A 5; wait 25; touch 202 215; until app/log.txt READY 600; shot")
    print(result.stopped_by, result.shots)
    emu.do("press A 5; wait 25; " * 10)      # there are no loops: repeat the text
```

`path @FILE` is read before anything runs. It takes `audio`, `exact_inputs` and `stop_on_fault`, all off as in `run` (a live session has exact inputs on unless it
was started with `--no-exact`). Only `shot` steps make shots, keyed by the frame within the call; no last shot is added.
A `shot` before the first step that runs frames shows the last frame of an earlier run (`result.shots[0]`). Steps that
run no frame (`down A`) give a result with 0 frames. A `shot` before any frame has ever run, `home` without
`Emulator(home=True)`, `motion` without `motion=True` and a bad step raise `ArgumentError` before anything runs. The
limits of a `do` below (frames, steps, shots) hold here too.

**The release after the last frame.** A `press`, `hold` or `touch` lets go one frame after its own last frame. When it
is the last step, no frame of this call is left for that. With `exact_inputs=False` the release is sent at once, with
`set_input`. With `exact_inputs=True` it is kept and goes in at frame 1 of the next `run` or `do`, where your own input
for that frame wins. The held input is latched when a run starts, before the inputs of its frame 1 are put in, so a
release sent early would be seen before the last frame ends, by an app that reads the buttons late in the frame.
`set_input` (so also `press`, `release`, `set_keys`), a state save or load (file or in memory), `reset`, `back`,
`record`, `voices.stems` and joining a `Wireless` link send a kept release first; `step` does not; `close` forgets it.
`emu.keys` already counts it as let go.

After an early stop (`until` found its text before the last frame, a breakpoint or watchpoint, a fault, a guest exit)
the steps' last release is not applied: the input of the last frame run stays held.

`python -m libazahar run APP --steps TEXT` (or `--steps @FILE`, a UTF-8 file) does the same from the command line. It
replaces `--frames` and `--inputs`, and it does not go with `--shot`, `--watch`, `--camera-at` or `--nfc-at`: shots come
from `shot` steps. `--set`, `--exact-inputs`, `--stop-on-fault` and `--save` work as with `--frames`, and `home` and
`motion` steps need `--home` and `--motion`.

Debugging (live protocol 6, core lazpy.4; the same calls as `Emulator.regs/step/breakpoints/watchpoints`). `break` and
`watch` targets are an address or a symbol of `--elf` (`NAME+OFFSET` allowed); `watch` takes `:LEN` (1..4096, default 4)
and `:r`, `:w` (default) or `:rw`. `--home` lets the `home` step press HOME; `--exact-watch` boots with exact watchpoints
(a stop at the access itself); both are boot-time keys of `session.json`. A `do` or `continue FRAMES` (default 60, at
most 36,000, run with the held input) that hits a breakpoint or watchpoint returns early with `stopped_by`
`breakpoint` / `watchpoint` and a `stop` key (`reason`, `addr`, `value`, `size`, `pc`, `pc_exact`, `tid`); `step N` (1..10000) returns
the stop it ends on. The session is then stopped: `status` shows `stopped` (the stop, else null), `do` is refused with
exit 2 "the session is stopped at <reason> pc=0x...: continue or step first" and runs nothing, `regs` and `break` /
`watch` still work, `continue` and `step` move on (and may stop again), and `load-state` and `reset` clear the stop.
Nothing in the holder polls while stopped, so it costs no CPU.
**Call stops (live protocol 21, core lazpy.16):** `break NAME add --call WHAT` stops before a system call or a service
request, `WHAT` being `0x24` (a system call), `fs:USER` (a port), `fs:USER/0x080201C2` or `/0x080201C2` (a first word);
`del --call` removes one, `clear` all of them together with the breakpoints, `list` shows what is set. `stopped_by` is
then `call` (`continue` goes on, `wait-until` ends there too). `status` and the `break` replies show `call_stops` and,
when there is a bad 64-bit atomic (section 10f), `atomics`. A session older than protocol 21 refuses `--call`, `list`
and `--align-stop`. `regs` prints `pc`, `r`, `cpsr`, `fpscr`, `fpexc`, `vfp`, `tid`. A recipe
replays inputs only, so it does not reproduce a stop. A stop in frame 1 (`frames` 0) counts frame 1's inputs as held; after a stop in a later frame that frame's input may
already be in the guest while the session does not list it: after `continue`, let go with `down KEYS; wait 1; up all`, and a 1-frame `combo` for touch and sticks. A protocol 5 session answers each of these with the restart text.

Limits per `do`: 36,000 frames, 4,096 steps and 64 shots, the automatic one included. A final shot is added unless
`--no-shot`. The reply keys are `ok`, `exit_code`, `frames` (this call), `frame_total` (since start), `stopped_by`,
`wall_s`, `shots` (`frame_total`, `top`, `bottom` as paths, and `top_b64` and `bottom_b64` unless `--embed none`),
`log` (new `host:` and `sd:` lines, 40 each) and `log_more` (how many were left out), `recipe` (`segment` and `frames`),
`fault` when a guest memory fault stopped the call, and `end` when the call ended the session.

`do --audio` also saves the call's audio as `shots/do-NNNN.wav` (16-bit stereo PCM at the core's rate) and adds
`audio` (`path`, `frames`, `rate`) to the reply; `null` when the core gave no samples. `threads NAME` returns
`threads`, one object per guest thread (`tid`, `pid`, `status`, `status_name`, `core`, `priority`, `is_current`, `pc`,
`lr`, `sp`, `cpsr`); it needs our core lazpy.2 or later (exit 13 otherwise).

Live protocol number: `session.json`, `ready.json` and the `status` reply carry `protocol` (18 now; a session of an
older version has none, which counts as 1). `until`, `drag`, `--audio` and `threads` need 2, `domains`, `search` and
`reset` need 3, the `motion` step needs 4, `--stereo` and `--mic` need 5, the `home` step and the debugging calls need 6, the `combo` step needs 7, `--camera`, `camera` and `nfc` need 8, and `set`, `record`, `backtrace`, `back`, `textures`, `depth`, `stems` and the start flags `--username`, `--birthday`, `--patch`, `--mods` and `--rewind` need 9, `calls`, `draws` and the `calls` and `draws` keys of `set` need 10, and the start flags `--fixed-ids` and `--leave-links-out` need 11, and the `path` step needs 18 (`do` and `shot` are checked, and a start flag is checked at `start` against the holder's `ready.json`): on an older session they fail at once with exit 2, "<verb> needs live protocol N: restart the session: it
runs older code" (stop it and start it again). A session keeps the code it started with, so this happens after an
upgrade of a session that was already running.

**`start --motion`, `--cheats FILE`, `--keyboard-text TEXT` (protocol 4).** `--motion` lets the guest read the `motion`
step (the same core option as `run --motion`, section 6b). `--cheats FILE` copies the cheat file in Azahar's Gateway format into the
session folder (`cheats.txt`) before the holder boots and places it as `run --cheats` does (section 14a); a file that
cannot be read is exit 2 and no session. `--keyboard-text TEXT` is the text the app's software keyboard returns: 1 to
10 characters on one line, not with `--state` (exit 2). The recipe header records them (`# motion: on`,
`# cheats: PATH` pointing at the session's copy, `# keyboard-text: TEXT`), so `live recipe` replays with `--motion`,
`--cheats` and `--keyboard-text` (a segment that boots from a state leaves the text out: the state carries the name).
Once a session has held motion, every recipe line is the 15-field record (a short line keeps motion in the Python
script reader but resets it in the C one), and the recipe's caveats say the gyro replays only roughly: compare accel
lines exactly and gyro lines by sign.

**`start --stereo` and `--mic FILE` (protocol 5).** `--stereo` boots with `Emulator(stereo=True)` (section 9): every shot
also saves the right eye as `...-right.png`, and each shot in a `do` or `shot` reply gains the key `right` (a path; the
key is absent without `--stereo`; `--embed` adds `right_b64`). Touch steps use left-eye coordinates under stereo (section 5). `--mic FILE`
copies the WAV into the session folder (`mic.wav`) and boots with `Emulator(mic=)` (section 12c); an unreadable file is
exit 2 and no session. The `status` reply shows `stereo` (true/false) and `mic` (the session's copy, or null). The
recipe header records `# stereo: on` and `# mic: PATH`, so `live recipe` replays with `--stereo` and `--mic`.

**`start --camera`, `camera` and `nfc` (protocol 8, core lazpy.5; sections 12e and 12f).** `start --camera [WHICH=]FILE`
(repeatable) sets the pictures before the boot; `camera NAME FILE|none [--which W]` changes one between two `do` calls;
`nfc NAME place FILE` puts a tag file on the reader, `remove` takes it off and `read` leaves it on (both write its bytes
to `--out F`), and `state` says what the reader is doing (`state`, `tag_on`). The session copies each picture and tag file
into its own folder (`camera/`, `nfc/`), so the originals may change or go. A change is seen from the next frame that
runs; its reply has that frame as `frame`, counted in the recipe's segment. While the session is stopped at a breakpoint
or watchpoint all of them are refused with exit 2 ("continue or step first"); an older core gives exit 13 and the session
lives on. `status` gains `camera` (the names of the lenses that have a picture) and `nfc` (`state` and `tag_on`; null
while stopped and on a core without the calls). The recipe records a picture as `# camera: WHICH=PATH sha256=HEX` (shown
from the segment's start) or `# camera-at: FRAME WHICH PATH sha256=HEX`, and a tag as `# nfc-at: FRAME PATH sha256=HEX`
(`none` for no picture and for a removed tag). `live recipe` turns them into `--camera`, `--camera-at` and `--nfc-at`,
leaves out a change after the last frame that ran, and adds a caveat when a copied file is missing or has changed.

**Controls, film, calls, pictures and sound (protocol 9; from 1.8.0).** Tested on the real core
with the test apps: `set`, `record`, `textures`, `depth`, `back` and `--rewind` on a Mac and a Windows PC; `backtrace`,
`stems` and the other start flags once each, on a Mac and a Windows PC. An older session refuses each of them, and each start flag below, with
exit 2 and the restart text.

- `set NAME KEY=VALUE...` changes small controls from the next frame on, with the keys and values of `run --set` (section
  2a). All pairs are checked before the first is applied; here a freeze's range must also be mapped now (exit 2, nothing
  applied). The reply has `applied` and `frame`, the first frame that sees them. A list or tuple given to
  `LiveSession.set` is joined with commas. Refused while the session is stopped (exit 2).
- `record NAME FILE` starts a film of the screens and sound that goes on over later calls; `record NAME --stop` finishes
  it, and so does the end of the session. The `--stop` reply has `path`, `audio_path` and `frames_recorded`. A second
  start, or a stop with no film, is exit 2; a film that cannot be written is exit 13 and the session lives (section 12j).
  When it fails during a `do`, the film is dropped, the `do` ends there, and the frames that ran are in the recipe.
- `backtrace NAME [--tid T] [--limit N]` (default 64) returns `backtrace`, the rows of `Emulator.backtrace` (section
  12k). It works while the session is stopped.
- `past NAME changed ADDR [--length N] [--go]`, `past NAME fault` and `past NAME stop [N]` ask what already happened
  (section 12x); the session must have been started with `--rewind EVERY,KEEP,MB --past`. They work after a crash. Exit
  2 for a bad argument (also `--past` without `--rewind`), 13 for a `StateError`: no `--past`, not that many stops, or
  a replay that went another way. `stop` and `--go` make the recipe forget what came after, as `back` does.
- `back NAME FRAMES` goes back inside the current recipe segment; the session must have been started with `--rewind`
  (exit 13 otherwise). The recipe forgets the frames after that point, and held input, camera pictures and freezes are
  what they were then; lid, battery, slider, steps, mute and cheats go by `Emulator.back` (section 12n). The reply has
  `frame`, `segment`, `frame_total`, `shots` (empty) and `stale`: run a frame before a `shot`. Stop a film first (exit
  2). A frame older than the oldest point, or a segment with no frame to go back to, is exit 13. A freeze that cannot be
  put back is named in `not_frozen`. A `back` that ends early goes on in a new recipe segment that cannot be replayed,
  and says so. It works while the session is stopped.
- `textures NAME [FILE]` and `depth NAME [FILE]` write the pictures of sections 12q and 12r (without `FILE`, into the
  session's `shots/`). Switch the watch on first and run a frame: `set NAME textures=on` (exit 2 otherwise). An empty
  list or no depth target is exit 13; the session lives. Refused while stopped.
- `stems NAME DIR [--frames N]` writes the sound files of section 12s. Refused while stopped (exit 2) and in a session
  started with `--rewind` (exit 13); the other refusals of 12s are exit 13 or 2 as their error class says, and the
  session lives. Afterwards the screen is stale until a frame runs. A guest error inside a pass ends the session with
  exit 11, after the state was put back. The recipe notes that stems ran, with a caveat that what its passes wrote to
  the SD card stays.
- `status NAME` also gives `lid`, `battery`, `slider`, `steps` (what this session set, such as `"100/7"`, or null: the
  counter cannot be read back), `mute` (the muted voice ids), `cheats` (`name`, `enabled`), `cycles` and `save_dir`; a
  value the emulator cannot give is null.
- `start --username NAME --birthday MM-DD --patch FILE --mods DIR` are the flags of `run` (section 2a); the recipe header
  records them (the patch and the mods with their sha256) and `live recipe` adds a caveat when the copy has changed or
  gone. `start --rewind` keeps rewind points with `Emulator`'s defaults (`Rewind(every=600, keep=20, max_mb=1024)`);
  `--rewind=EVERY,KEEP,MB` sets them. Not with `--mic`.

**The call log and the draw list (protocol 10, core lazpy.7; from 1.9.0).** `set NAME calls=on` (or `calls=services`) starts the
call log and `calls NAME [--last N]` (default 20) returns the newest rows (`calls`), the threads that wait (`waiting`),
`lost`, `skipped`, `threads_over` and the same as lines (`text`; `--plain` prints them). It reads the log's file, so it
also works while the session is stopped. `set NAME draws=on`, a frame, then `draws NAME` returns `draws`, `dropped` and
`text`; it is refused while stopped. Without the switch each is exit 2 and says which `set` to use. Neither is a line of
the recipe. A session that ends deletes its `calls.ring`; a `calls.txt` written for an error stays in the session's
folder and its `_ended/` copy. Sections 12u and 12v say what the rows hold; **the call log hides nothing.**

**`start --fixed-ids` and `--leave-links-out` (protocol 11; from 1.12.0).** Both are chosen at `start` and hold for the
whole session. From Python they are `live.start(..., fixed_ids=True, leave_links_out=True)`. Without them a session starts,
saves and replies as it did in 1.11.0.

```sh
python -m libazahar live start demo build/testapp.3dsx --fixed-ids --sd-link owned/game.bin=app/game.bin --leave-links-out
python -m libazahar live save-state demo runs/demo-live/title      # the reply has "left_out": ["app/game.bin"]
python -m libazahar live stop demo
```

`owned/game.bin` stands for a big file of your own; none comes with this project.

`--fixed-ids` gives the console the same made-up ids in every new session, as `Emulator(fixed_ids=True)` does (section
10a). It does not go with `--state` (exit 2: the state has its own ids). The recipe header gains `# fixed-ids: on`, and
the replay gets `--fixed-ids` in every segment that boots without a state, also after `reset`.

`--leave-links-out` places the `--sd-link` files as `Emulator(sd_links=)` does (section 10, "A big game file outside the
states"), so the guest never gets your own file, and every `save-state` of the session leaves them out. There is no switch
per save.

- It needs `--sd-link`, or a `--state` that left files out. It is refused with exit 2, before anything starts, without
  either, when one SD place is named by both `--sd-file` and `--sd-link` or twice by `--sd-link`, and with `--rewind` on
  Windows.
- On Windows and Linux `--link-min` is then ignored: no seed file is hard-linked. A Mac clones big seed files as before.
- The `save-state` reply gains `left_out`, the list of SD places that were left out. It is `[]` when nothing is linked
  (after a `load-state` of a whole state, for example), and that save is a whole one. `LiveSession.save_state` returns a
  `SaveInfo`, which does not carry the list.
- When the app wrote to a linked file, deleted it, or its source changed, `save-state` fails with the `StateError` of
  section 10 (exit 13), and the state is saved whole.
- The recipe records the linked files as `# sd-file:` lines, so a replay gets copies of them, not your own file. Files a
  `--state` had left out stay `# sd-link:` lines.

A session without the switch saves whole states, also when it was started from a state that left files out.

**Older code.** A session that 1.11.0 started goes on answering its verbs; it has neither option, and its `save-state`
reply has no `left_out`. When the process that holds a new session turns out to run older code, a `start` with either flag
is refused with exit 2, "--fixed-ids needs live protocol 11: restart the session: it runs older code", and the session is
stopped. With `--no-wait` that check does not run, so look at `protocol` in `live status`. The `live recipe` of 1.11.0,
asked about a 1.12.0 session, does not know `# fixed-ids:`, so the replay it prints draws random ids.

On a real core these two have run on a Mac and one Windows PC, and on Linux only in this project's own tests on GitHub's machine (software Vulkan). The replay command with `--fixed-ids` was not run on either,
and `--leave-links-out` with a `--state` that left files out was tested with a stand-in emulator only.

**`start --speedup`, `--strict` and `--times NAMES` (protocol 14; from 1.17.0).** The settings of section 10d, chosen at
`start` and kept for the session; `recipe` writes them into its `run` command. A session started by an older version
is refused with exit 2 and "restart the session: it runs older code".

**Hang, crash and fault verbs (protocol 13).** `symbols NAME [PATTERN]` lists at most 50 symbols of the `--elf` (part of
a name, or a glob). `where NAME` lists every thread, the main one first, with its state, function and backtrace.
`backtrace` without `--tid` takes the main thread, but at a debug stop the stopped thread; the reply names which.
`poke NAME TARGET HEX` (or `--u32 V`) writes once. `inject NAME hang|abort|break` puts a fault at a thread's pc and
`inject NAME undo` takes it out. The patched code may be a shared wrapper, so another thread can hit the fault too;
`undo` sends such threads back. Saving a state is refused until `undo`. Run some frames before the first `inject`: at
frame 0 the program may not be loaded yet. `poke` and `inject` mark the recipe incomplete. `reboot NAME` is a cold start
on the same SD card. `start --keep` keeps the session when the program crashes, faults or exits: `reboot`, `load-state`
and `stop` still work, the other verbs answer exit 13. `start --installed FILE` (needs `--home`) installs another title
for the app to jump to; `installed=` cannot go with a state. `LAZ_LIVE_BRIEF=1` (or `--brief`) drops pictures, the app
log and host lines from replies. A read-only SD card has no live verb: it is `Emulator.sd_read_only` (Python, not on
Windows).

**`domains`, `search` and `reset` (protocol 3; our core only for the first two).** `domains NAME` returns `domains`,
one `{"name", "base", "size"}` per run of mapped guest pages (the same list as `emu.memory.domains()`, section 12a).
`search NAME VALUE` runs `emu.memory.search` (VALUE an integer, `0x` allowed; `--width 1|2|4|8`, default 4; `--domain D`
repeatable, default the image, heap, stack, shared, linear and TLS windows; `--limit N`, default 10000) and keeps the
whole result list in the session until the next search. The reply has `count`, `addresses` and `values` (the first 200),
`more` (how many were left out), `width`, `truncated` and `bytes_scanned`. `search NAME --narrow OP [VALUE]` keeps the
addresses that pass against the last snapshot (`changed`, `unchanged`, `increased`, `decreased`, or `equal` with a
VALUE; the snapshot then becomes the narrowed values) and returns the same reply; before any search it is exit 2 ("no
search results"). Results are plain addresses: they stay across a `reset` and a `load-state`, and an address that went
unmapped drops out at the next narrow. `reset NAME [--shot]` resets the guest as the console's reset does (section 10b):
the SD card is copied to `<session>/reset-N-sd/` first, then a new recipe segment N starts, so `live recipe` writes a
replay of the frames after the reset that boots from that SD copy (`--sd-seed`). The frame counters keep going, the held
keys carry into the new segment, and a `shot` is refused until a frame has run; `--shot` runs one frame and shoots it. The
reply has `segment`, `frame_total` and `sd_snapshot`. A replay of a reset segment is a fresh boot with that SD, so it
matches the live session only when a reset is equivalent to a boot from the same SD (true for the test app; the
recipe's caveat line says so).

`load-state` runs one frame and shoots it unless `--no-show`, so `save-state` followed by `wait 5` gives the same
picture as `load-state` followed by `wait 4`. After `--no-show` a `shot` is
refused (exit 2) until a frame has run.

A state costs the SD's copied bytes on disk: `save-state` copies the SD into `<P>.sd/`, and the reply's `sd_bytes` is
that folder's size and `sd_linked_bytes` the bytes of the SD's files with more than one link (best effort), which are
hard-linked (Windows) or cloned (Mac) instead of copied. A `--sd-link` file therefore costs nothing on NTFS and APFS
(on NTFS it is your own file, so writes reach the original).
The wait for `save-state` and `load-state` is the session's timeout plus 10 s plus the copied one-link bytes at 20 MB/s;
`--timeout S` replaces it. A path that cannot be written is refused before the guest runs (exit 13, `StateError`) and the
session goes on; a write that fails later, such as a full disk, ends it.

The SD card is built in this order: the seed tree, then the `--sd-link` files, then the `--sd-file` copies (they replace
the seed's file of that name). A file of `--link-min` MB or more (default 16) is cloned on macOS (APFS) or hard-linked on
Windows instead of copied; a guard ends the session (reason `sd-link-modified`, exit 13) if a linked file's source changed
while it ran. It looks at the end of the SD build (a start whose source changed fails with exit 13), after every `do`,
`save-state` and `load-state`, and at `stop` (which then exits 13 and keeps the SD card). A symlink loop in a seed folder is
walked once, not followed again. On Windows and Linux `--sd-link` links your own file, so an app that writes to it, or to a hard-linked seed file, changes the original: the guard tells you, it does not undo it. The safe way is
`Emulator(sd_links=)` (section 10). `--log REL` names an
SD file whose new lines each `do` reports. `copy-sd` copies a file out of a running session, or of an ended one; like `last` and `recipe` it takes a plain name or `_ended/<name>-<stamp>`.

**`peek` and `--watch` (guest memory, our core only).** `start --elf P` gives the session the app's symbols. `peek NAME
TARGET LEN` reads LEN bytes (1..4096) of guest memory now and prints `{"ok": true, "exit_code": 0, "op": "peek", "session":
NAME, "target": TARGET, "addr": N, "len": LEN, "hex": "..."}` (`--plain` prints `key=value` lines). TARGET is a `0x`
address, or a symbol `NAME` / `NAME+OFFSET` of the session's `--elf` (a symbol without `--elf` is exit 2). A range with an
unmapped page, a symbol the ELF lacks, or a range past 4 GiB is exit 2 with one error object (`error.class` is
`GuestMemoryError` for the unmapped page; the reply also carries `addr` and `len`) and the session goes on. Reads see the
frame the session is at; the bytes are what the guest wrote, whatever its writes were doing mid-frame (a `do` ends on a
frame boundary, so a block the guest fills each frame reads whole). `start --watch TARGET:BYTES` (repeatable, at most 32; BYTES
1..4096; the same TARGET words as `peek`) is resolved before the emulator boots, so a bad entry is exit 2 with one JSON
object and no session folder; the resolved `[{"target", "addr", "len"}]` is in `session.json`. Every `do` reply (and `last`)
then carries `"watch": [{"target": "...", "addr": N, "len": N, "hex": "..."}]`, read after the batch's last frame, also
when the `do` stopped on a fault (exit 11) because the emulator still answers. A range that cannot be read gives
`{"target", "addr", "len", "error": "..."}` for that row and the `do` still succeeds. When the emulator no longer
answers (the guest exited, or a worker error or timeout ended the session) `watch` is left out: a guest-exit reply says
`"watch_note"` and an error reply (exit 11 by a guest error, 12, 13) carries neither. `--plain` prints one `watch=` line
holding the JSON rows. The reads are the `peek` reads, not `run`'s in-batch `--watch` (which is per frame and counts
4-byte words): `live recipe` replays an entry whose BYTES is a multiple of 4 and at most 1024 as `run --watch TARGET:WORDS`
(with the recipe's `--elf`), and lists any other entry in `caveats` as not replayed.

**`copy-sd` and `stop`.** A plain `stop` removes the session's SD card to free the disk, so `copy-sd` after it exits 2
("the SD card was removed by a plain stop; use stop --keep to keep it"). Copy what you need before stopping, or use
`stop --keep`. An idle, ALONE, fault, guest-exit or crash end keeps the SD card, and the end record says `sd_kept`.

Exit codes of the live verbs (section 3 lists the others): 0 done; 2 a bad argument (a bad name, steps or path, `--max`
over 4, a `shot` before any frame, a bad `peek` or `--watch` target or length, `copy-sd` of a missing file, or of a card a plain stop removed); 3 the app failed to
boot; 10 the guest exited; 11 a guest memory fault or a guest error ended the session (`--fault die`, the default); 12 a timeout (`wait`,
`--timeout`, the boot, or the emulator timing out in the middle of a `do`, which ends the session); 13 the live cap is full (`cap N of N`), the PC is reserved (`PC reserved (ALONE)`), the call
found the session `busy`, or the holder or worker crashed; 14 the session does not exist or is not running (the reply
carries its end record under `end`).

Folder: `<live root>/<NAME>/` holds `session.json`, `ready.json`, `holder.json`, `last.json` (the last reply), `end.json`,
`activity.json` (the holder's own idle clock), `recipe-N.txt`, `host.log`, `holder.log`, the shots and `sys/` (the SD card is `sys/Azahar/sdmc`). A failed write never skips the rest of an end: the reply, the emulator, the slot and the lock still go, and `holder.log` says which step failed (`end step <name> failed`). If `end.json` cannot be written it is tried once more after the emulator closes; if that fails too, `list` shows `dead` and the next call gets 14. A reply too big to build is replaced by a short one (`ok` false, exit 13, `error`, and for an end the reason); when the call itself had succeeded its message says so: the call DID run and must not be sent again (ask `status` or `last`). A reply carries `last_json_failed: true` when `last.json` could not be written (`last` is then refused until a later call writes it; when the session ends first, that reply is lost), and `recipe_failed: true` while the recipe cannot be written (the next successful flush writes everything). If the old recipe could not be written when `load-state` or `reset` began a new segment, its file lacks entries for good: every later reply and the end record carry `recipe_incomplete: [N, ...]` (the segment numbers). The end record says `recipe_failed: true` when the final write failed. The live root is
`LAZ_LIVE_DIR`, else `~/Library/Caches/libazahar-py/live`. `list` shows `alive`, `booting`, `dead` (the holder is gone and
left no end record) or `ended:<reason>`, and each row carries `title`, the app's short title from its SMDH (`session.json`
has the full `title` block: the `Emulator.title` fields; an ELF gives `kind: "unknown"` and an empty title). A new `start` of the name of a dead or ended session moves the old folder to
`_ended/<NAME>-<stamp>` (`list --all` shows it). `clean` removes ended sessions but keeps their `recipe-*.txt` and
`end.json`; `clean --all` removes the whole folder; neither touches a running session. `list`'s `idle_s` is the holder's own
idle clock (any call resets it, `status` and `stop` probes included) and `size_mb` counts a hard-linked file once, not at
the size of its source.

Limits and ends. At most 2 live sessions run at once; `--max N` (1 to 4) or `LAZ_LIVE_MAX` raises or lowers that, and
the third `start` exits 13 without starting anything. The name is checked first: starting a name that is already
running exits 2 even when the cap is full. A session with no call for `--idle` minutes (default 30; 0 turns it
off) ends with reason `idle` and exit code 0; a call that is still running is never cut off. A dead holder shows as
`dead`, and the next call gets exit 14 with the reason `holder-died`. A worker killed in the middle of a `do` ends the
session with reason `crashed` and the call exits 13.

A call that is waiting for its answer also watches the session's process. When that process has died and the
connection does not end by itself, the call ends within a few seconds: exit 13 (`HostError`, "session NAME
crashed"), or 14 (`SessionEnded`) when the session left an end record. This holds with no time limit too. A process
that is alive is waited for as long as it takes. (From 1.7.0; v1.6.0 could wait for ever here.)

A client that connects to the holder and sends nothing is dropped after 5 s (the key challenge and the first request
each get that long), so it cannot hold up the other calls. The holder runs with the allowlisted environment only (`LAZ_*`,
`VK_*`, `MVK_*`, `PROCESSOR_*` and a short list of system names), not the caller's whole environment; the test seams
(`LAZ_LIVE_TESTING` and what it unlocks) pass only when the caller sets `LAZ_LIVE_TESTING=1`. A session that a guest
error or a timeout ended still has its recipe: the `do` that crashed keeps the frames that ran, so `live recipe` replays
up to the crash.

`--fault off` lets guest memory faults pass instead of ending the session. On the probe app with a store to address 4 at
frame 80, a `do "wait 200"` under `--fault off` ran all 200 frames, stopped by `frames`, exited 0, reported no `fault`,
and the session stayed alive. Without the flag the same call exits 11 and the session ends.

Over ssh (or any remote shell): one call per verb, so each is one command and one JSON object. Send the steps as
`--b64` (base64 of UTF-8 text) so no shell quoting touches them, read `exit_code` from the JSON (not only the process
status, which has it too), and decode `top_b64` and `bottom_b64` on your side to get the PNGs. Windows: see section 15a.

## 3. Frames

One `run` frame is one guest VBlank. Frames are 1-based inside a batch (`run(10, inputs=[(1, ...)])` acts on the
first frame). `inputs` and `shots` take batch frames 1..`frames`; anything else raises `ArgumentError` (a `LibAzaharError`
that is also a `ValueError`). Shot names carry absolute frame numbers: `result.shots` is keyed by the batch frame
you asked for (`Shot.frame`); the file name holds the frame since boot, `first_frame + f - 1` (`Shot.frame_total`). `timeout` is a no-progress limit: seconds with no new frame
(default 30), not a bound on the batch, so a long batch needs no big value. Use `wall_limit` for a wall bound. Raise
`timeout` only when one frame can stall long (first shader compiles mid-run). `frame_total` counts every frame since boot. The frame the
guest exits on counts. `RunResult.wall_s` is the batch's wall time; `azhost run` prints one summary per batch,
`frames= wall= fps= shots= stop= first= last= vblanks= wall_ms_mean= batch= msg=` (the mean frame time; there is no
max).

`run` takes the number of frames as its only positional argument; every other option (`inputs`, `shots`, `stop_file`,
`stop_text`, `stop_every`, `stop_new`, `debug_text`, `wall_limit`, `timeout`, `watch`, `watch_every`, `audio`) is keyword-only.
`run_until(file, text, max_frames, ...)` takes the same options under the same names. `frames` and every entry of
`shots`, and `stop_every`, must be whole numbers (a numpy integer is fine; `1.5`, `True` and strings raise
`ArgumentError`). `wall_limit`, `timeout` and `boot_timeout` must be numbers (not a bool or NaN), else `ArgumentError`.
`watch_every` is 1 to 100000. `Shot.top` and `Shot.bottom` are `pathlib.Path` values, and `Shot.frame_total` is always
set. `RunResult` is a frozen dataclass whose `shots` is a dict: two results compare by equality but are not hashable.

The `azhost` exit codes:

| Code | Meaning |
|---|---|
| 0 | Every batch ran. The stop reason is in each summary line (`frames`, `sd_text`, `debug_text`, `guest_break`, `wall_limit`). |
| 2 | Usage: a bad flag or value, a bad profile or input-script line, an unknown option key or value. |
| 3 | The app failed to boot. |
| 4 | The core failed to load or has an unknown version. |
| 5 | Vulkan or MoltenVK failed. |
| 6 | I/O or out of memory: an unreadable profile or input script; a seed copy that fails; an unwritable `--out` or `--sys`; a `--save` file that cannot be written. A missing or refused seed folder is a usage error (2). |
| 7 | The run needs our core, for example `--debug-stop` on the stock core. |
| 8 | Unsupported request, for example `--raw-shot` at a resolution factor other than 1. |
| 9 | A savestate could not be loaded (`--state`), or `--save` could not drain or serialize the state (a write failure is 6). |
| 10 | The guest exited. Our core: the batch's summary line (`stop=guest_exited`) comes first. Stock core: the process exits from inside the run, with no summary for that batch. |
| 11 | A guest error ended the run. Our core: summary first (`stop=guest_error`). Stock core: none. |
| 128+n | Killed by signal n (shown by the shell; azhost never returns it itself). |

Codes 1, 12 and 13 are the verdict codes of scripts built on the package; `azhost` itself does not return them.
The live verbs (section 2b) use 12 and 13 as well, and add 14: 12 a timeout, 13 a full cap, a reserved PC, a busy call or
a crash, and 14 a session that is not running or does not exist (the end record is in the reply). Which verb gives
which code is listed in section 2b.
`examples/verdict.py` exits by this one table: 1 the test failed (the app reported a failure, or never reported a
pass), 12 timed out and the worker was killed (`HostTimeout`), 13 the worker or host crashed (`HostCrashed`), or the
host could not run at all (`HostError`, `StateError`, or no instance slot free), and 2, 3, 10 and 11 as above for a bad
argument, a boot failure, a guest exit and a guest error. An uncaught Python exception in your own script also exits 1,
so a bug in the script reads as a failed test; catch what you can tell apart. Codes 14 to 127 are reserved.

Summary-line keys are frozen: `frames wall fps shots stop first last vblanks wall_ms_mean batch msg`. Units: `wall` is
in seconds, `wall_ms_mean` in milliseconds, `batch` counts from 1. New keys are inserted before `msg`, which is always
last and escapes `\` as `\\`, a newline as `\n` and `"` as `\"`; a `\r` is dropped. The stdout lines `saved k= frame=` and `last N:` are
frozen too. The `Class: text` line on stderr is for people and is outside the promise.

**At the console's speed: `emu.paced()`.** `run()` goes as fast as your machine can. `paced(frames=None)` is a loop that
runs one frame, waits until that frame is due and gives `frame_total`, 59.83 times a second (one frame is 16.714 ms):

```python
import numpy

top = numpy.empty((240, 400, 4), numpy.uint8)
bottom = numpy.empty((240, 320, 4), numpy.uint8)
with Emulator("app.3dsx", "work", log_runs=False) as emu:
    loop = emu.paced()                      # emu.paced(600): 600 frames
    for frame in loop:                      # one frame has run
        emu.screens(out=(top, bottom))
        show(top, bottom)                   # yours
        emu.set_input(buttons_now())        # counts from the next frame
    print(loop.result.stopped_by, loop.waits_missed, loop.lost)
```

- Frame n is due at start + n x one frame, counted from the start (the moment the first frame is asked for). A sleep
  that wakes late is made up by the next one, so there is no drift.
- The scene and your own work together must fit in 16.7 ms. When they do not, the loop does not wait and never leaves a
  frame out: you see every frame, only later, and a short delay is caught up.
- When it is more than 0.1 s behind, the schedule starts again from now and the delay is added to `loop.lost`
  (seconds). A stop in your debugger therefore does not end in a race.
- `loop.waits_missed` counts the frames that were past their due time when they were done. That can be the scene or your
  work, and it can be the system: a sleep that wakes later than a frame's spare time counts too.
- The loop ends after `frames`, at your `break`, or when a frame ends for another reason (a breakpoint, a crash report,
  the program's end). That last frame did run but is not given: look at `loop.result`, the last `RunResult`. Errors are
  raised as `run()` raises them.
- A frame is given as late as your system's sleep wakes. Measured for 1,000 waits of one frame on Windows 11, 99th
  percentile: **Python 3.10 (3.10.11): 15.8 ms late**, almost a whole frame, so frames come unevenly and
  `waits_missed` can rise; Python 3.14 (3.14.10): 1.0 ms. Linux (Python 3.14.4 under WSL): 0.1 ms; macOS on Apple
  silicon (Python 3.14.0): 8.2 ms. Other versions were not measured. The speed over many frames holds either way.
- It only sleeps, it never spins. It plays no sound. It is refused where `run()` is: inside a callback, and in a
  `Wireless` link.

## 4. Inputs

`inputs` is a movie: `(frame, item)` pairs, held across batches. A `Buttons` value (libctru `KEY_*` names, also
`UP/DOWN/LEFT/RIGHT`) replaces the whole held mask; `Touch`, `Circle` and `CStick` change only their part. Several changes in
one frame fold into one. `set_input` and `set_keys(raw=...)` set held state for the next run.

`Buttons.HOME` (`1 << 12`) is the HOME button. It is accepted only on `Emulator(home=True)` (boot option `citra_lazpy_home=on`, core lazpy.4; an older core raises `NeedsLazpyCore`); on any other emulator it is an `ArgumentError` ("HOME needs Emulator(home=True)") before the host is called. The raw-key mask is 0xCFFF without `home=True` and 0xDFFF with it.

Measured offsets (step C, test app on our host): a change made at batch frame f shows in the guest's log line of host
frame f + m, or sometimes f + m + 1. Buttons (A and others): m = 0 (counts 0: 1, 1: 29 over 30 changes; the first
one lands on f, the rest on f + 1); ZL/ZR (irrst path): m = 1 (6 of 6); circle pad: m = 1 (5 of 5); touch: m = 2
(40 of 40). Plan checks with a tolerance of one frame.

Pressing again: a release of one frame between two presses reaches the guest as two presses. Checked with the test app
on Windows, for A, for ZL and ZR (the other service) and for a touch lift and re-tap, with gaps of 1, 2 and 3 frames:
the log shows two presses each time, so one frame is enough. Write the release and the second press as two items, for
example `(f, Buttons.A), (f + 6, Buttons(0)), (f + 7, Buttons.A)`. Two items for one button on the same frame fold into
one, so a press-release-press needs separate frames. Inputs are applied by the host at frame boundaries, so a change lands a frame or two after the frame you name (the
offsets above). A movie that fixes the input at every poll of the guest, from boot, is not available: the
Azahar movie format stores the pad, touch and extra-pad (ZL, ZR, C-stick) records in one stream, and the order of the
extra-pad records depends on when the app starts that service, which a caller cannot know.

Exact inputs (our lazpy.3 core): `run(..., exact_inputs=True)` makes the core write the pad entry for batch frame N just
before the VBlank of frame N, so a change shows on the frame the rule predicts, at any read offset from 0 to 15 ms
after the VBlank, for buttons, ZL/ZR, circle pad, C-stick and touch. The default is `False` (the offsets above). A lazpy.2
core, or the stock core, raises `NeedsLazpyCore`. The flag lasts for that batch only and is refused while a movie plays
or records. `CStick(x, y)` takes -32767..32767, up positive, like `Circle`; `set_input(cstick=...)` sets it now.

What exact mode changes besides the frame (it is not the stock timing):
- Circle pad values differ during a ramp, not only in timing. Stock rounds the value and averages the last 3 polls, so a
  step from old to new passes through (new + 2 old)/3 and (2 new + old)/3; in exact mode the averaging history is
  flushed and the step is immediate. The C-stick is not averaged in either mode.
- Touch loses its one-frame lag.
- The core writes one extra HID ring entry and signals the pad/touch event one extra time per frame, on top of the
  guest's own periodic updates (about 4.9 pad entries per frame instead of about 3.9). A guest that counts ring entries
  or events sees more of them.
- With `exact_inputs=False` the core behaves as lazpy.2 (the run is the same, frame for frame).

## 4a. The input script (`azhost --inputs FILE`)

One record per line: `frame buttons touch_x touch_y touch_down circle_x circle_y`, 7 int32 fields, and for
`python -m libazahar run` optionally `cstick_x cstick_y` after them (9 fields) and then `accel_x accel_y accel_z gyro_x
gyro_y gyro_z` (15 fields; milli-g and milli-degrees per second, section 6b). Any other count is an error. `azhost
--inputs` reads 7, 9 or 15 fields too. In a 9-field record the C-stick is part of the whole held state; a 7-field
record gives none: once a 9 or 15-field record has been read, a later shorter one returns the C-stick to centre, and once a
15-field one has, a later shorter one returns motion to neutral (the same as `azhost --inputs`). A live session's recipe writes 9 fields from the first record whose
C-stick is off centre, and on the record that centres it, and 7 otherwise. Fields are separated by
spaces, tabs or commas. Each field is decimal (with an optional `-`) or `0x` / `0X` hex. A leading `0` does not mean
octal: `010` is 10 and `0x10` is 16; `0x0x10` is an error.

- A `#` anywhere starts a comment that runs to the end of the line. Blank lines are skipped.
- A line is at most 511 bytes (a comment included; one trailing `\r` is dropped first). A longer line, or a line
  holding a NUL byte, is an error that names the line number.
- Each record is the whole held state from its frame on. This differs from the Python `inputs` items, where each item
  changes only its own part (buttons, touch or circle).
- The script applies to the first batch only. A script has at most 1,000,000 records and 4,000,000 lines; data past
  that is an error at line 4000001, never a silent cut.
- A bad line prints `UsageError: <file> line N: ...` and exits 2; an unreadable file exits 6.

## 5. Touch

Pixel coordinates on the bottom screen (320x240). Four rows move by one because HID truncates a float, as in Qt
Azahar: y 63 -> 62, 125 -> 124, 126 -> 125, 127 -> 126. No cursor is drawn.

Touch is accepted under `stereo=True` (core lazpy.4): give the left-eye coordinates (x 0..319, y 0..239), the same as without stereo; with `crop=sbs_full` the guest reads the point you gave (checked on the test app at (200, 100), (250, 60), (0, 0) and (319, 239)).

## 6. Circle pad

`Circle(x, y)` takes -32767..32767; up is positive; 32767 gives 154 in the guest. The guest averages 3 polls, so a
change shows with one in-between frame. With `exact_inputs=True` (our lazpy.3 core) the averaging history is flushed and
the step is immediate (section 4).

## 6a. C-stick

`CStick(x, y)` takes -32767..32767; up is positive, as for the circle pad. It is the New 3DS extra stick. Changes show
on the offsets of the ZL/ZR path (section 4), or on the exact frame with `exact_inputs=True`. It works on both cores
(the host answers the libretro right analog stick). Caveat for the stock core: its default `citra_analog_function`,
`c_stick_and_touchscreen`, also moves its touch pointer with the right stick; our profile sets `c_stick`
(`host/options-default.txt`), so there the stick moves only the C-stick.

## 6b. Motion (accelerometer and gyroscope)

`Motion(accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z)` holds the 3DS motion sensors until changed: accel in
milli-g (1000 = 1 g, limit 16000 per axis; the default is `accel_z=-1000`, the console lying flat), gyro in
milli-degrees per second (limit 1000000 per axis). It reaches the guest only when the instance is made with
`Emulator(..., motion=True)` (CLI: `run --motion`), which sets the core option `citra_enable_motion=enabled`; without
it the core keeps its own emulated motion and the held values are ignored. Pass it as an input item
(`inputs=[(10, Motion(500, 0, -866))]`) or `emu.set_input(motion=Motion(...))`; a script line of 15 fields sets it
(section 4a). The guest's accel is exact: milli-g times 512 / 1000 as a signed 16-bit value. The gyro is scaled by the
core from the host's frame time and is not repeatable: a run that goes faster than 60 frames per second shows a
fraction of the nominal value (0.01 to 0.09 of it unpaced, about 1.0 to 1.5 with about 16 ms per frame), so test gyro
by sign and non-zero, never by value. On core lazpy.4 with `exact_inputs=True` the gyro is repeatable: three runs of 600 frames with a fixed gyro give a byte-identical motion log (checked on the test app, Mac and PC, sha256 0db90183657f94cd).

## 7. Stops

`RunResult.stopped_by` is one of: `frames` (the batch ran out), `sd_text` (the SD text rule matched), `debug_text`
(our core only), `guest_break`, `guest_exited`, `guest_error`, `wall_limit`, `fault` (our lazpy.3 core, with `stop_on_fault=True`), `breakpoint`, `watchpoint` and `thread_switch` (our lazpy.4 core, section 12d; `result.stop` is a `StopInfo`), and `call` (a call stop of `emu.call_stops`, core lazpy.16, section 12d). A guest crash is `guest_error`; a
`svcBreak` or `bkpt` is `guest_break` and the guest runs on after it.

Three more are new in 1.7.0 (section 12h): `callback` (a callback called `stop_run()`), `closed` (a
callback called `close()`) and `interrupt` (a Ctrl-C in GDB, or a lost GDB connection, ended the run; section 12l).

Fault stop: `run(..., stop_on_fault=True)` stops the batch on the first CPU load or store (a data access) of the guest that
touches an unmapped address. `result.fault` is then a `MemoryFault(addr, pc, kind, size, frame, count)`: `kind` is
`"load"` or `"store"` as the host reports it (`"unknown"` for a kind code a later core adds), `count` the faults seen that batch (the first is kept). The `pc` is
approximate: it is the PC of the JIT block that faulted, not of the exact instruction. Without the flag, or when no
fault happens, `result.fault` is `None`. What is counted: the guest's CPU loads and stores, and single-word pointer
accesses that the kernel or an SVC makes for the guest, at an unmapped address. What is not: HLE block copies (the
emulator's `ReadBlock` / `WriteBlock`, for example a service copying a buffer) and code fetches from unmapped pages. A lazpy.2 core raises `NeedsLazpyCore`. The guest is not told of the fault.

SD text rule: every `stop_every` frames (and after the last) the file is read from the SD folder; `stop_new` looks
only at text written after the batch began; matches split across reads are found; a file that shrinks is read again
from its start. Debug text needs our core: on the stock core the core's log runs on its own thread, so a hit could
arrive frames late.

The one guest-error rule: `GuestError` is raised when `stopped_by == "guest_error"` on either core (the Emulator stays
open; `error.result` holds the RunResult), and also when the host exits with code 11 (the Emulator is closed). A
guest exit with no error is a normal `guest_exited` result, and after it the Emulator is closed, on both cores (on
our core the worker is shut down cleanly once the result is built).

`azh_result.message` is the stopping kind's message cut to 255 bytes. The map's message (1023 bytes, with `msg_seq`)
and `host.log` hold more. Messages that arrive while the host drains for a savestate are not reported as stops;
each is in `host.log` as a `core message:` line.

Every successful batch writes one timing line (`batch frames=...`) to `host.log`, so a script that calls `run(1)` once
per frame grows `host.log` by about a line per frame. `Emulator(log_runs=False)` stops that: a batch that ran all its
frames gets no line, and `close()` writes one line for all of them, `runs not logged: n=... frames=... wall_ms=...`. A batch
that ended for another reason still gets its line. Scripts that read `batch frames=` lines (`tools/speed_table.py`) then
find only those.

## 8. Errors and timeouts

`LibAzaharError` is the base. `BootError`: core, Vulkan or the app failed to start. `GuestError`: section 7.
`HostTimeout`: the heartbeat stopped for `timeout` seconds (Emulator-wide default 30, or per call); the worker is
killed and reaped. `SlotTimeout` is a `HostTimeout` (`.op == "slot"`, `.seconds`) raised when no machine-wide slot
frees up (section 13). `HostCrashed`: the worker died (a signal gives a negative code). Every error class survives
pickling, so errors cross a process pool. On the Old 3DS model a `HostCrashed` says one sentence more (section 10d).
`StateError`: section 10.
`NeedsLazpyCore`: the call needs our patched core.
With the call log on (section 12u), a `GuestError`, `HostTimeout` or `HostCrashed` also has `calls_path`: the newest calls
and the waiting threads, in `<workdir>/calls.txt`. The error text names that file and never quotes it. `HostError`: wrong call order, I/O, memory, ABI mismatch, missing
host, an unsupported call, a guest exit outside `run`. `ArgumentError` (also a `ValueError`) for every bad argument. The crash tests leave a macOS
crash report each run. On the stock core a guest-exit result has `wall_s` 0.0 and no `shots`. `boot_timeout`
(default 300 s) covers boot and the first frames' shader compiles. A long batch is not a hang while the heartbeat moves.

| Call | Raises |
|---|---|
| `Emulator(...)` | `ArgumentError`, `BootError`, `HostError`, `SlotTimeout`, `HostTimeout`, `HostCrashed` |
| `run`, `run_until`, `run_frame` | `ArgumentError`, `GuestError`, `NeedsLazpyCore`, `HostTimeout`, `HostCrashed`, `HostError` |
| `save_state`, `load_state` | `StateError`, or `HostError` for an I/O failure |
| `memory` calls | `GuestMemoryError`, `NeedsLazpyCore`, `ArgumentError`, or `TypeError` for data that is not bytes |
| any call after `close()` | `HostError` |

**Evidence.** Every error raised once the worker has started (`BootError`, `GuestError`, `HostTimeout`, `HostCrashed`,
`StateError`, `HostError`, `GuestMemoryError`) has `.workdir` and `.log_path` (the folder and its `host.log`), and its
text ends with a line naming `host.log` and the newest shot under `shots/` (both PNGs of the pair, so it does not
matter which one the file system stamps later), or saying no shot was taken. The shot folder is read when the text is first asked for. That shot is
the newest one taken, not the frame at the failure. The two fields survive pickling. Other errors have both as `None`. So do errors raised before the worker exists: `SlotTimeout`, a missing host library, a
working folder that cannot be made, an unreadable option profile, and a missing core. The core error cannot name a
`host.log` that was never written.

**When the caller dies.** On Windows, macOS and Linux (live checks run on all three) a worker ends when its caller
dies, however the caller dies, and its slot is free again. On Windows each worker is put in one Job object with kill-on-close (made at the first spawn), so even a worker inside a
long batch ends with its caller; if the job cannot be made, one `RuntimeWarning` says so and the worker then ends only
when the caller dies between batches. On macOS the worker watches its caller's process through `kqueue` and exits at
once, mid-batch too. On Linux it does the same through a pidfd, or looks every half second where Python has no
`os.pidfd_open`. The macOS path is covered by unit tests with a stand-in
`kqueue`, and its live check passed in the macOS CI emulator suite (`macos-live.yml` run 44741224096).

A missing `sd_seed` folder is an `ArgumentError`; a `workdir` that cannot be made is a `HostError` naming the path; an
unreadable option profile is a `HostError`; a profile line that
breaks the format (section 14) is an `ArgumentError` naming the file and the line. `SlotTimeout` and `LoadWarning`
are defined in `libazahar.errors`. The promise is `libazahar.__all__`; `libazahar.errors` stays importable.

## 9. Screens

`screens()` returns numpy views if numpy is installed (`pip install '.[numpy]'`), else `bytes`: top 400x240, bottom
320x240, read-only, and they change at the next raw shot; `.copy()` (numpy) to keep one. `shots=[frames]` saves PNGs and returns them in `result.shots`.

**Into your own buffers.** `screens(out=(top, bottom))` copies the two pictures (RGBA) into buffers you own and returns
the same two objects. `top` takes exactly 384,000 bytes and `bottom` 307,200; both must be writable and in one piece
(C-contiguous): numpy arrays such as `(240, 400, 4)` and `(240, 320, 4)` of `uint8`, `bytearray`, `memoryview`. numpy is
not needed. They do not change by themselves, only when you pass them again. Under `stereo=True` the top is the left eye.
A wrong pair (read-only, another size, gaps, not two) is an `ArgumentError` raised before any shot is taken.

`shot(prefix)` returns the two PNG paths as a tuple of `pathlib.Path`, and `result.shots[f].top` / `.bottom` are
`Path` values too. Code that needs a string calls `str(path)`.

**The right eye (`stereo=True`, ABI 9).** `Emulator(app, workdir, stereo=True)` (CLI: `run --stereo`) sets the core
options `citra_render_3d=side-by-side-full` and `citra_resolution_factor=2`; passing either key in `options=` as well is
an `ArgumentError`. Then `top` is the left eye and:
- `shot(prefix)` returns three paths: `<prefix>_top.png`, `<prefix>_bottom.png`, `<prefix>_right.png` (two paths
  without `stereo`);
- every batch shot has `Shot.right`, the right eye's PNG (None without `stereo`); `run --stereo` prints it as a third
  path on each `shot F:` line;
- `right_eye()` returns the right eye as a `(240, 400, 4)` uint8 array, a copy; an earlier `screens()` array then shows the
  right eye (the arrays are views of one shared slot), so `.copy()` it first; without `stereo=True` it is an `ArgumentError`. `screens()` still returns only the left eye and the bottom;
- touch is accepted, in left-eye coordinates (section 5); the refusal of earlier versions (a stale touch position for
  x >= 140 under stereo) is gone with core lazpy.4.

Stereo shots equal the factor-1 shots of a 2D app except the right eye's colours (host rules and measured rectangles:
`docs/HOST-API.md` "ABI 9: the right eye"). GPU content is decimated at factor 2 (91 of 96000 top pixels differed from
factor 1 on the test app's 3D scene). Cost, measured on the test app's 3D scene at a loaded Mac: about 12% more frame
time at factor 2 stereo; no RSS premium could be told from the run-to-run swing.

**New pictures (`count_pictures`).** `emu.count_pictures()` starts a count of how often each screen shows something new:
every finished frame is looked at beside the one before it, inside the emulator, without a copy into Python.

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/count") as emu:
    emu.run(120)
    with emu.count_pictures() as count:
        emu.run(600)
        print(count.frames, count.top, count.bottom)     # comparisons, new top pictures, new bottom pictures
        print(count.longest_top, count.longest_bottom)   # (frames one picture stayed, its first frame), both 0 for none
```

`frames` is the number of comparisons: the first frame looked at is only what the next one is held against. `cuts` counts
the loads, resets and rewinds that broke the sequence: no comparison is made across one, and frames that `back()` runs
again count again. The numbers stay after `stop()`; one count at a time. It needs resolution factor 1 and a single copy,
not a `Wireless` one. Without a count nothing is looked at.

From the shell, `run --count-pictures` adds a line `pictures: new in N (top) and M (bottom) of K comparisons, longest
still X (top) and Y (bottom) frames` (with `--json`, a key `pictures`).

What the numbers do not say:
- A still menu reads 0 and is no fault.
- A blinking dot or a fade counts as new, so a frozen game with a blinking dot is not found.
- Only the top screen's left eye and the bottom screen are looked at; the right eye is not counted.
- A picture that is new here may come later on a console: this counts the emulator's frames, not speed on a 3DS.
- Frames run with `step()` and frames run while saving a state are not counted.

Cost, measured with the test app on a loaded Mac: 0.049 ms a frame more (4.5 %).

## 10. Savestates

`save_state(path)` writes three files: the state, its meta and an SD snapshot (`<path>.sd`); it makes the parent
folder. A big game file can stay outside them ("A big game file outside the states", below), and from 1.12.0 a list of states can be kept and made again
from one file ("A library of states", below). `SaveInfo.k >= 0`: a state taken at frame N is at N + k. `Emulator(app, workdir, state=path)` boots the app,
checks its sha256 against the meta (the core's own program-id check does nothing for a `.3dsx`; set
`LAZ_STATE_ANY_APP=1` after a deliberate rebuild), restores the SD snapshot (then the seed on top) and the state. States
may not survive a core change, and a state of the other console (Old or New 3DS) is refused (section 10d). NAND files are not snapshotted (they reopen from the new instance's NAND) and the
app's RomFS reopens from the new app path (from the copy that boots, with `patch=`, `mods=` or a `.cia`:
section 12m). `load_state` replaces the SD folder: read logs before it. Restore steps
are timed in `host.log` (`state load ...`). Reusing an instance's `sys/` folder (without `Azahar/sdmc/`) keeps the
shader cache. Gate on the test app (Guy's ruling): a state boot takes under 2.5 s (1.6 s
measured); on a GitHub-hosted CI runner (`RUNNER_ENVIRONMENT=github-hosted`) our test records the time and does not fail on it;
a real game's state is larger, so time your own. A `load_state` that fails after the SD folder was replaced
leaves the instance unusable (later calls raise HostError); close it and boot again. The meta's `app=` is the absolute
app path, so a shared state carries it. An I/O failure while saving is a HostError, not a StateError.

A file save copies the SD folder. Put the working folder on an SSD: a file save of a large app took 4.8 s on a USB
disk and 0.6 s on an SSD.

`SaveInfo.path` is a `pathlib.Path` (resolved, absolute).

`save_state(path, thumbnail=True)` also writes both screens, as they are just before the save, to `<path>.png`
(400x480, the bottom screen centred), and `SaveInfo.thumbnail` is that path (else `None`). If the picture cannot be
made, nothing is saved. A save without `thumbnail` leaves an older `<path>.png` alone. It takes a new raw picture, so
arrays you still hold from `screens()` change. `run --save` has no switch for it. (New in 1.7.0.)

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/thumb") as emu:
    emu.run(120)
    info = emu.save_state("states/menu", thumbnail=True)
    print(info.thumbnail)          # .../states/menu.png
```

Restoring a state in a different workdir: with cores up to lazpy.4, restore in the same workdir path, or new files go to the folder the state was made in. From lazpy.5 a state follows the new workdir. Tested with states of lazpy.5 and .4; states of lazpy.3 load, but the workdir change was not tested with them.
The new workdir has its own NAND. What the app wrote to NAND before the save is not there after a restore in another workdir.
Mods (`load/mods`) are still read from the folder the state was made in.
A state file holds the full path of the workdir it was made in. Keep that in mind before you share one.
A state made with a core before lazpy.14 can also hold stray bytes of the process that made it (parts those cores never set), so look at who gets it.

Debug lists (section 12d) are never saved in a state. Python keeps its own copy of `emu.breakpoints` and `emu.watchpoints` and re-applies them after `load_state`, `load_raw_state` and `reset` (a watch range that no longer maps is dropped with a `LoadWarning`). A save fails with a `StateError` ("continue it first with run() or step()") while a debug stop is pending, and after a `step()` until the next `run()`, load or reset; the host holds the stop until then, even after the call that returned it. One residue: a state saved after any watchpoint was ever added (even one added and removed) differs from the same state with none ever set in exactly one byte of the decompressed core stream (offset 14822554 in the zstd stream after the 360-byte headers; docs/reviews/p13-c2b-report.md); it loads on a session with no lists and the guest RAM after load equals. Breakpoints alone leave no residue.

Camera pictures and tags (sections 12e and 12f):

| Event | Camera picture | Tag on the reader |
|---|---|---|
| `load_state`, `load_raw_state` | unchanged: the one your script set last | the state's tag, or none; the one that was on the reader is gone |
| `Emulator(state=S, camera=P)` | `P` | the state's tag |
| `Emulator(state=S, nfc=T)` | none unless `camera=` is given | `T`; refused when `S` already holds a tag |
| `reset()` | unchanged | none (a tag given with `nfc=` at boot is not put back) |
| a state from core lazpy.4 or older | works, as above | none |

States are not integrity-checked. The state body is Azahar's own archive with no checksum, and our meta file does not
hold one either. A state file with changed bytes may load and run wrongly instead of being refused (a few changed
bytes in tests loaded and ran; a change in a field the loader validates is refused with a `StateError`). Keep your
states as you saved them and copy them with a checksum. A later minor version may add a checksum to the meta (with a
meta version bump) and will still read states saved without one.

### A big game file outside the states

A homebrew app that reads a large data file from the SD card puts that file into every state. From 1.11.0 the file can
stay where you keep it. You supply the file; none comes with this project:

```python
from libazahar import Emulator

links = [("owned/game.bin", "app/game.bin")]         # (your file, its place on the SD card)
with Emulator("app.3dsx", "runs/game", sd_links=links) as emu:
    emu.do("wait 300")
    emu.save_state("states/title", leave_links_out=True)
    emu.load_state("states/title")
```

**Placing.** `sd_links=` is a list of `(source file, SD place)` pairs. The guest never gets your file itself. The links
land after `sd_seed` and `state=`, so they replace a seed file at the same place.

| System | What the guest gets | Cost |
|---|---|---|
| Mac | an APFS clone, which parts from your file at the first write; a copy when cloning fails | a clone takes no extra disk |
| Windows | a hard link to a private copy in `<workdir>/libazahar-links/`, made for each emulator and removed by `close()` (the file on the SD card stays, so the disk space does too). The host then links it instead of copying it at each save and load | one copy of the file on disk for each running emulator, and the time to copy it at each boot and each load of a state that left it out |
| Linux | a copy | a copy of the file for each emulator |

**Saving.** `save_state(path, leave_links_out=True)`, or `run --save P --leave-links-out`, writes `<path>.links` in
place of `<path>.meta` and takes the linked files out of `<path>.sd`. First each linked file in the state is compared
with its source by sha256. A plain save keeps the files in the state; on Windows it then gives the state its own copy of
each, so the running guest cannot change a saved state. Every save removes an older `<path>.links`.

**Loading.** `load_state`, `Emulator(state=...)`, `run --state` and a live session check each source (it is there, with
the same size and sha256), build a private copy of the state in `<workdir>/libazahar-links/`, put the files in and load that. The
saved state is never written, so two emulators can load it at once. After a load the emulator's linked files are the
state's. After a plain state there are none, and `leave_links_out=True` then raises `ArgumentError`.

**What is refused.**

| When | Error |
|---|---|
| `leave_links_out=True` with no linked file | `ArgumentError`, nothing is saved |
| the app wrote to a linked file or deleted it, or its source changed, at a save with the option | `StateError` with the file's name. The state is saved whole and can be loaded |
| at a load, a source is missing, has another size or holds other bytes | `StateError` with the file's name, before the state is loaded |
| the state file is not the size `<path>.links` was written for, or `.links` is damaged | `StateError` |
| `sd_links=` with a source that is not a file, a bad SD place, a folder at that place, or one place given twice | `ArgumentError` |
| `rewind=` with linked files, on Windows | `ArgumentError`: every rewind point would hold a full copy of them. On Linux it is allowed, but a disk without reflinks (ext4) has the same cost |
| a source on the emulator's own SD card | `ArgumentError`, or `StateError` when a state names it: a boot or a load would remove it |
| `leave_links_out=True` over a state whose `.sd` folder holds the source | `ArgumentError`, nothing is saved: the save would delete the source. A plain save there is not refused: it replaces the whole `.sd` folder, as always |

**Another machine.** `<path>.links` holds the full path of each source. Where the file is somewhere else, name it with
`Emulator(..., state=P, sd_links=[(new_source, "app/game.bin")])`, with the same SD place. It must have the same sha256.
(A state still loads only on the system that made it, section 15a.)

**Before you copy or share such a state.**

- It has `<path>.links` where a whole state has `<path>.meta`. A tool of yours that copies states by file name must copy
  `.links` too.
- Versions before 1.11.0 refuse it as "not a complete state".
- `.links` holds the full path of your source file, so do not publish it.

**Command line.** `run --leave-links-out` needs `--save`, and `--sd-link` or `--state`. With it, `--sd-link` files are
placed as `sd_links=` places them, and one SD place must not be named by both `--sd-file` and `--sd-link`. A live session
loads a state with files left out. It saves one only when it was started with `--leave-links-out` (section 2b; from
1.12.0); any other session saves whole states.

These calls and the command-line flags have run on a real core on a Mac and on one Windows PC, and on Linux only in this project's own tests on GitHub's machine (software Vulkan).

### A library of states (from 1.12.0)

A test that needs a menu or a map should load a saved state, not walk there, and when the app is rebuilt its states are
old. A state library is one INI file that says what each state shows and how it is made; one command makes again only the
states that are old.

**The example, `examples/states.ini`,** is a pattern to copy. The app, the seed and the game file it names are not in this
repository, so `states list examples/states.ini` shows both states as old and says the app is not there.

| Line | What it says |
|---|---|
| `# A library of saved states. ...` and `#   python -m libazahar states make ...` | comments. A comment has a line of its own: there are none behind a value, because `;` parts the steps |
| `[library]` | the settings of the whole file |
| `app = ../build/app.3dsx` | the app. Every path counts from the INI file's folder; `/` works on Windows too |
| `folder = states` | where the states are kept (here `examples/states/`). Without it: the INI file's name without its ending, beside it |
| `seed = seeds/plain` | the SD folder a state without a parent starts with. Without it: an empty card |
| `links =` and `owned/game.bin=app/game.bin` | one `SOURCE=SD/PLACE` per indented line: a big file of your own, placed as `sd_links=` places it and left out of every state |
| no `model` line | the console is a New 3DS; `model = old` makes the states for an Old one (section 10d) |
| no `speedup` line | `speedup = yes` makes the states with the New 3DS's fast mode (section 10d) |
| no `strict` and `times` lines | `strict = yes` and `times = sd,draw` make the states with a console's limits and times (section 10d) |
| `fixed_ids = yes` | `Emulator(fixed_ids=)` for states without a parent (a child has its parent's ids). `yes` is the default |
| `[title]` | one state; the section's name is the state's name |
| `shows = title screen, no menu` | one line for people: what the state shows. Changing it does not make the state old |
| `steps =` and the two indented lines | how to get there, in the steps of `emu.do` (section 2b). Each line is one `do`, so each line may end in one `until` |
| `wait 300; until app/log.txt READY 1800` | run 300 frames, then up to 1800 more until the SD file `app/log.txt` holds `READY` |
| `press START 10; wait 120` | START for 10 frames, then 120 frames more |
| `[menu]` | a second state |
| `parent = title` | it starts from the state `title`, not from a boot |
| `shows = main menu, first line chosen` | what it shows |
| `steps = press START 10; wait 150` | one line of steps |

Two more keys exist. `stop_on_fault = no` in `[library]` lets a bad memory access of the app pass (the default, `yes`,
fails the state). `seed = DIR` in a state's own section gives a state without a parent another card; it does not go with
`parent`. A name is 1 to 40 of `A-Z a-z 0-9 _ -`, not a name Windows keeps for itself (`con`, `nul` and the like), and
no two names may differ only in upper and lower case.

**The file is refused** before any emulator starts, with `ArgumentError` (exit 2) naming the file and, where it can, the
section: an unknown key; a section or key twice; a bad name; an unknown parent or parents in a circle; `seed` with
`parent`; no `shows` or no `steps`; a bad step; a `home`, `motion` or `shot` step (a library has none); no app; a
`fixed_ids` or `stop_on_fault` that is not `yes` or `no`; a bad `links` line; a library folder that is a file, is or lies
in a seed, or holds the app, a seed or a linked source.

**Try it with the test app.** Save this as `runs/demo.ini` in the repository folder (`runs/` is ignored by git), with
`build/testapp.3dsx` there:

```ini
[library]
app = ../build/testapp.3dsx
folder = demo-states

[title]
shows = the test app, running
steps = wait 30; until testapp/log.txt f=60 600

[menu]
parent = title
shows = one button later
steps = press A 10; wait 30
```

```sh
python -m libazahar states list runs/demo.ini                # both are old: missing
python -m libazahar states make runs/demo.ini                # makes title, then menu
python -m libazahar states path runs/demo.ini menu           # prints the path of menu's state file
python -m libazahar live start demo build/testapp.3dsx --state "$(python -m libazahar states path runs/demo.ini menu)"
python -m libazahar live stop demo
```

**The commands.** All three take `--app APP` and `--folder DIR`, which win over the file's keys; a relative path there
counts from the folder you are in.

| Command | What it does | Exit codes |
|---|---|---|
| `states list FILE [--json]` | one line per state: `fresh`, or `old` and why, then what it shows. A kept state whose section is gone is listed as `not in the file`. No emulator, nothing is written | 0, whatever it finds; 2 a bad file |
| `states make FILE [NAME ...] [--force] [--json]` | makes the states that are not fresh, parents first, one emulator at a time. With names: those and the parents they need. `--force` makes the named states (all, without names) although they are fresh | 0 every state asked for is fresh; 1 one failed or was skipped; 2 a bad file or name, or a missing app, seed or source; 13 no room, or the wait for a slot or another maker ran out |
| `states path FILE NAME` | prints the state file of NAME | 0; 1 the state is old (the reason is on stderr); 2 a bad file or name |

**In a test,** one line gives the state, made first when it is old:

```python
from libazahar import Emulator, StateLibrary

lib = StateLibrary("runs/demo.ini")
with Emulator(lib.app, "runs/demo-test", state=lib.path("menu", make=True)) as emu:
    emu.run(60)
```

`lib.app` is the app the states were made with. `lib.path(name)` without `make=True` raises `StateError` when the state is
old, and its text says why and gives the command that makes it. With `make=True`, a making that fails raises `StateError`
with the reason. Call `path(..., make=True)` **before** you open emulators of your own: the maker needs a slot of the cap,
and a test that holds the last slot while it waits for the maker stops both until the time runs out.
`lib.status()` and `lib.make()` are what `list` and `make` print (section 20).

**When a state is old.** The first reason that applies is shown.

| Reason shown | What happened |
|---|---|
| `the app is not there: ...`, `the seed is not there: ...`, `PLACE: its source ... is not there` | something a making needs is gone |
| `missing` | the state was never made |
| `damaged: ...` | a part of the state folder, such as `record.json` or `state.sd`, is gone or unreadable, or `state` has another size. The bytes of a state are not checked |
| `made on macos` (or `windows`, `linux`) | made on another system; states do not cross (section 15a) |
| `the app was rebuilt` | the app file's sha256 changed |
| `the core is not there: ...`, `the core changed (it was ...)` | the core file's sha256 changed |
| `steps line N: cannot read the path file ...` | a `path @` file of this state is missing or has a bad line; only the states that use it are old, and they cannot be made |
| `the recipe changed` | `steps` (also how they are split into lines, and the values of a `path @` file), `parent`, `fixed_ids` or `stop_on_fault` changed |
| `the seed changed` | a file or folder in the seed changed, hidden files and what symlinks lead to included (the system's own files, such as `.DS_Store`, do not count) |
| `the linked files changed`, `PLACE changed` | a linked file was added or removed in the INI, or a source holds other bytes |
| `PLACE moved` | the state names its source by full path, and that file is no longer there as it was. Making the state again writes the new path |
| `its parent NAME is old`, `its parent NAME was made again` | the state comes from an earlier parent |
| `cannot be read: ...` | a file could not be read |

The option profile, the `LAZ_*` variables (a `LAZ_CORE` that names another core file does count) and the libazahar
version are not compared. So after `make --force title`, `menu` is old until the next `make`. A build that puts the time
or a path into the app makes every state old at each build: correct, but slow.

**When a making fails,** the old state stays, still marked old, and nothing replaces it. A new state is made beside the
old one, loaded and run for 60 frames, and only then takes its place. The reason is printed, for example `steps line 1:
READY did not come in app/log.txt`, `steps line 2: the app stopped (guest_error)`, or `steps line 1: READY is already in
app/log.txt: name a word that comes later` (a child's card starts with its parent's log, so its `until` needs a later
word). The children of a failed state are `skipped`; other states go on. A core file that is not there also fails the
state (`the core is not there: ...`, exit 1), unlike a missing app, seed or source (exit 2). `<folder>/.work/<name>/` keeps `host.log` and the
last picture. A folder `<folder>/<name>` that holds files other than a state's is never replaced.

A rebuilt app can lead the same steps to another screen. An `until` line catches that; otherwise `make` only compares the
pictures and prints `(picture changed: look at .../state.png)`, so look.

**Two tests asking at once.** One maker works in a folder at a time. The second waits, then looks again what is old and
makes only that, so it usually finds the state fresh. It waits as long as `LAZ_SLOT_TIMEOUT` says (3600 s), then fails
with `HostError`. There is no lock for readers: do not `--force` or rebuild while other tests load the states.

**On disk** there is one copy of each state, `<folder>/<name>/` with `state`, `state.sd/`, `state.meta` or `state.links`,
`state.png` and `record.json`. Nothing deletes a state whose section you removed. On Windows each boot first makes the
memory check of `live start`, and a folder with an open file in it cannot be replaced (`... is in use`).

If a swap of an old and a new state was cut off, the next `make` finishes or undoes it first. While it cannot (a program
still holds a file open), every `make` in that folder ends with `cannot repair the library folder ...` (exit 13), for
the other states too. Nothing is lost: close what holds the folder and run `make` again.

**Never do this.**

- Do not keep the states folder in git: add it to `.gitignore`. States are large, work only on the system that made
  them, and hold full paths of your machine (`.links` those of your source files).
- Do not put a big game file in the seed: every state then holds a whole copy. Link it with `links`. The exception is a
  file the app writes to, which cannot be left out (the reason says `keep what the app writes in another file`); keeping
  it in the seed works, at that cost.

The library has run with a real core on a Mac and one Windows PC, and on Linux only in this project's own tests on GitHub's machine (software Vulkan).

## 10b. Reset and in-memory states

### Reset

`emu.reset()` resets the guest as the console's reset does: the core shuts the app down, loads it again and makes a new
renderer. The SD card is left as it is (make a new `Emulator` for a clean SD), and the frame counters keep going. The
frames after a reset log the same lines as a fresh boot of the same app. A `shot()` right after `reset()` raises
`HostError` (nothing has been drawn yet); run one frame and it works. So does a `shot()`, `screens()` or `thumbnail=True`
right after `load_state` or `load_raw_state` (up to 1.12.0 such a shot could crash the worker). `reset()` waits `boot_timeout` (default 300 s),
not `timeout`, because it is a boot. The camera pictures stay and the reader is empty afterwards (the table in section 10). If the reload fails it raises `BootError`, and the emulator is dead: only
`close()` works. Python methods that are not yet exported by `libazahar/__init__.py` are reached through
`libazahar.emulator.Emulator`.

### In-memory states

`emu.save_raw_state()` returns the state as `bytes`; `emu.load_raw_state(data)` restores it. There is no SD folder and
no file: the SD card is left as it is (a file the guest wrote after the save stays), so use `save_state` when the SD
must go back too. A tag on the reader is part of the state; a camera picture is not (the table in section 10). The save drains the guest as `save_state` does (`k` frames run, and the frame counters move on by
`k`); the load puts the frame counters back to the saved ones, so 60 frames after a raw load give the same PNG hashes,
log lines and `frames_run` as 60 frames after a `load_state` of a file saved at the same frame. The bytes are the
core's whole state, compressed by the core: 3.9 and 12.6 MB in the two real 3D scenes we measured. Saving and loading
take time (0.3 to 7 s on record). A buffer made by another app (its sha256 is in
the header; `LAZ_STATE_ANY_APP=1` overrides), cut, or damaged raises `StateError` and the guest keeps running as it was.
The `bytes` are not checksummed beyond the header's length check, the same as file states. Like the other new methods,
these are reached through `libazahar.emulator.Emulator` until `__init__.py` exports them.

## 10a. What repeats

A run is repeatable when every input in this table is fixed. Same app, same options, same inputs and a fresh working
folder give the same screens and the same guest-visible state, measured on the test app at frames 300 and 600 with
`libazahar.images.digest` and the app's log (`tests/python/test_determinism.py`). Two inputs are not fixed, and each is
named here so a test does not lean on it. The last column of the table says, for each row, whether the test measures it
(measured) or the row is read from the option profile and the code (from the code).

| Input | Fixed? | What reaches it | Basis |
|---|---|---|---|
| Tick seed and clock base (`core/options-lazpy.txt`: fixed ticks, fixed start time) | Fixed on our core. `citra_init_ticks_override` picks the seed (section 14); two seeds give a different tick count, and the guest's clock reading shifts with it (a seed of 1000000 ticks moves `osGetTime` by about 3 to 4 ms). The host's time zone does not reach the guest: see below the table | `svcGetSystemTick`, `osGetTime`, `time()` | measured (tick count, `osGetTime` reading, three host time zones; `time()` from the code) |
| Asynchronous file and service timing (deterministic async operations, async file system off) | Fixed on our core. From core lazpy.11 the wait of a file read no longer holds any of the host's own time (before, two reads of a RomFS over 8 KB moved the guest clock differently). The stock core ignores some of these options, so the profile in force is itself an input: compare runs only under one core and one profile | any call that waits on the file system or a service | from the code |
| Random bytes from the process and SSL services | Not fixed. They come from the host's own randomness; fixing them needs a core change | `PS_GenerateRandomBytes`, `SSLC_GenerateRandomData` | from the code |
| Console ID and Wi-Fi MAC | A fresh working folder draws them at random, so they are not fixed there, unless `fixed_ids=True` (below). A reused folder keeps the ones it has | the services that return the console's unique ID and MAC | from the code |
| Working folder reuse (SD, NAND, config, shader cache) | Fixed only if the folder is the same. Use a new folder for each run you want to repeat (`fresh_sd=True` clears just the SD) | every file the app reads or writes | measured (fresh folders repeat); the rest from the code |
| Exact inputs and fault stop | Per batch: both flags are off at the start of each batch and are not kept in a savestate. After `load_state` pass them again | `run` | measured (`test_exact_inputs_live.py`, `test_fault_live.py`) |
| A tag's dates and bytes after the guest wrote to it | Fixed on one machine: equal runs give equal bytes, and the dates come from the guest's fixed clock. Never compare them between two machines: the core works the dates out through the machine's local time | `nfc_read`, `nfc_remove`, `--nfc-out` | measured on one Mac (`test_p16_nfc_live.py`); two machines never compared |
| Held input across `load_state` | Kept: `load_state` does not change the held buttons, touch or circle pad, and does not restore the ones in the state. A new `Emulator(state=...)` starts with nothing held | `run` inputs, `set_input` | measured |

The host's time zone: the core counts the guest clock from its fixed start time minus 2000-01-01 00:00 in the
host's local time, so without a pin, machines in different zones would see different clocks (and on a machine at UTC
or west of it, a start time before that midnight reads as 0, so the tick seed would not move the clock at all).
`Emulator` therefore starts its worker with `TZ=UTC0` whatever the caller's zone, and the profile's start time
(946688477) is one hour and a little after 2000-01-01 UTC. If you run the `azhost` command line yourself, set
`TZ=UTC0` in its environment to get the same clock. The pin also applies when the clock is not fixed (the stock core,
or our core without its profile): the guest then shows the host's wall-clock time in UTC, not in your local zone, and
there is no way to turn the pin off.

For an app that reads the console ID or MAC: a fresh folder gives a different ID each run, so keep one folder and reset
only the SD. Run the first time in that folder to draw the ID, then boot each repeat in the same folder with
`fresh_sd=True` (it clears the SD and keeps the config, so the ID stays). Do not use a new folder per run for such an app,
unless you fix the IDs:

**The same start in a fresh folder: `Emulator(fixed_ids=True)` and `run --fixed-ids` (from 1.11.0).** The console ID and
Wi-Fi MAC are then the same in every working folder. They are made-up values, not those of a real console.
What we saw: in one app, on one Mac, the same console ID and MAC made the same steps give the same random result in two
fresh folders, where random ids gave two. It does not fix random bytes the app asks for, nor another machine's timing. The first boot in a fresh folder takes two starts (an SD
card that was empty is emptied again between them). The IDs stay in the folder, also for later boots without the
option. A folder that already has IDs gets the fixed ones. It is refused with `state=` (the state carries its own IDs),
and it cannot be given to `Wireless.open` (each copy of a link already has fixed IDs of its own). `Wireless(...)`
refuses two such emulators as well: they have the same MAC. It does not notice two folders that got the fixed IDs in
an earlier boot and are opened without the option now. From 1.12.0 `live start --fixed-ids` does the same for a live
session (section 2b), and a state library has `fixed_ids` on by default (section 10).

**Fixed waits and the app's file work on Windows.** There the app's calls that open or write files take real time, and the emulator
runs on meanwhile: in our test app one press that writes files took 30 to 100 frames, on a Mac none. A button pressed
in that stretch can be missed. Wait for something the app shows or stores (`until`, section 2b) or leave a wide wait.

Rewind (section 12n) repeats a stretch from a saved point; the rows above that are not fixed are not fixed there either.

**Start-up arguments: `Emulator(args=)` (from 1.12.0).** A test can tell the app what to do at start, as a command line
would: `args` is a list of strings that a libctru `.3dsx` app gets as `argv` in `main`. It needs no change to the app.

```python
from libazahar import Emulator

with Emulator("build/testapp.3dsx", "runs/args", args=["--level", "3"]) as emu:
    emu.run(60)
```

The app sees `argc` 3: `argv[0]` is `sdmc:/testapp.3dsx` (`sdmc:/` and the app's file name, which the emulator adds),
then `--level` and `3`. The list is written into guest memory at the boot, before the first frame, and again after
`reset()`. With `args=None`, the default, nothing is written and the app has no arguments; `args=[]` gives `argc` 1,
the name alone. `Wireless.open` and `Pool` pass `args` on to each `Emulator`; `run`, `live` and the state library have no
flag or key for it.

Refused with `ArgumentError` before the first frame: `state=` (the app has started already); a single string instead of
a list; an item that is not a `str`, holds a zero byte or is not valid Unicode; a file that does not begin with `3DSX`
(so also `.cia` and `.elf`); an app without libctru's `_prm` mark; and a list that does not fit in the free end of the
app's read-only segment ("args need N bytes, the app has room for M"). It needs our core. libctru itself drops a last
argument of exactly 17 characters that ends in `_3DSLINK_`: it takes it for its network loader's.

It has run with a real core on a Mac and one Windows PC, and on Linux only in this project's own tests on GitHub's machine (software Vulkan).

Held input in practice: input is held "across batches" (section 4). Holding A, saving, loading the state and running
on leaves A down; booting a second instance from that state leaves A up. Release everything with `set_input` before a
reset so the next run starts clean.

Replaying a live session: `python -m libazahar live recipe NAME [--segment N] [--out FILE]` (NAME may be a plain session
or `_ended/<name>-<stamp>`, and works while the session lives, after `stop` and after `live clean`) reads the session's
recipe file, writes `recipe-<segment>-T<T>.txt` beside it (T is the last frame the segment ran) holding only the records of
frames 1..T, so the trailing release never puts a record past `--frames`, and prints the `run` command that replays it
(`command` as a list, `command_text` as one line, `caveats`): `run APP --frames T --inputs FILE --exact-inputs
--stop-on-fault --shot T`, plus on segment 1 the `--sd-seed`, `--sd-link`, `--sd-file` and `--state` the session started
with (and `--elf` when the session had one), and on a later segment `--state P` only. The recipe header holds the app's sha256: when the app file differs now (or cannot be read) the reply's `caveats` say so, and the replay runs that other build. Measured on the real core with the test app (`test_live_recipe_live.py`):
one segment with no save-state (`wait 30; press A 6; hold UP 10; touch; circle; down B; ...; hold R 12`, T = 82)
replays exit 0 with every field of every frame equal for frames 1..81 (the live log copy lacks its last line, so frame 82
is compared by shot: both screens equal, max delta 0). A save-state in the middle (T = 72; this app's drain was 0 frames)
replayed equal before and after it. Segment 2 after a `load-state` (T = 16) replayed equal on every frame and its last shot.
A three-`do` session (a held button and a `down B` crossing a `do` boundary, zero-frame `down X` / `up X`, a save-state, a load-state, then `down A; hold R 4` and `up A; press B 3; wait 4`) replays equal on segment 1 up to the drain and on every segment-2 frame and both final shots (`test_live_recipe_live.py`, `-k m2`). Two records on one frame across a `do` boundary are written once (the later state wins). Do not read those as promises. A save-state with a non-zero drain runs frames the recipe does not hold, so the replay can
differ from the drain on (the recipe says `not exact`), and segment 2 is reported, not promised. The fixed-input caveat
stays: a replay in a fresh folder gets a new console ID, MAC and random bytes, so an app that reads them can differ.

Controls in a recipe (from 1.8.0; run on a real core, on a Mac and a Windows PC, with battery, slider and the lid). `set` writes one `set-at: FRAME KEY=VALUE` line per pair,
`textures` excepted (the viewers change nothing the app sees), and `live recipe` turns each into `--set FRAME:KEY=VALUE`,
leaving out changes after the last frame that ran. A freeze is recorded by its address, a cheat by its name. `load-state`
and `reset` begin a new segment, and its first frame gets the values this session had set, the last one per key; a POWER
press, a `freeze:...=off` and the lid are not carried: after `load-state` the lid is the state's, after `reset` it is open
(section 12o). A freeze carried this way is a caveat of the recipe: its address must be mapped at frame 1 of the replay,
else the replay stops with an error. Lines that say `drain frames A..B not exact` mark frames a state save ran that the recipe does not hold: after
`save-state`, after `stems`, and at a rewind point (`# rewind point drain ...`); the records after it move with them.

## 10c. The crash hunter (from 1.13.0)

`hunt` plays your app at random from the states of a library (above) and reports what broke. It presses buttons, holds
two together, taps one button several times, pushes the circle pad, taps and drags the bottom screen, and waits in
between. HOME and POWER are never used.

```
python -m libazahar hunt LIB.ini [STATE ...] [--sessions 24] [--frames 3600] [--seed 1] [--copies 2]
                         [--keys A,B,...] [--no-touch] [--elf FILE] [--out DIR] [--map]
python -m libazahar hunt LIB.ini --replay FOLDER
```

The start places are the library's states (all of them, or those you name); an old one is made again first. Session
`i` takes state `i` modulo their number and seed `S + i`, so the same command plays the same sessions. `--keys` limits
the buttons and `--no-touch` leaves the screen alone. `--elf` names the symbols; without it the `.elf` beside the app is
used when there is one, and places are addresses when there is none. It prints one line per session and writes
`report.md` and one folder per finding into `--out` (default `LIB-hunt` beside the INI file, then `-2`, `-3`; a folder
that already holds a report or a finding is refused). It removes only the folders it made itself in this run. `--copies` emulators run at once, within the machine's slots (section 13).

Exit code 0: nothing found. 1: findings. Anything else is the CLI's code for the error (section 3). A state that cannot
be made ends the command before it plays. An emulator that cannot be opened, or no free slot, ends it early: the report
is still written, says `Ended early`, and holds the finished sessions, their findings uncut and marked `unconfirmed`.
Ctrl-C does the same (exit 130).

The library's `stop_on_fault = no` is not used here: a session ends at the first bad memory access, so nothing behind a
known harmless one is tested.

| A session ends with | It means |
|---|---|
| `fault` | the app read or wrote memory that is not mapped |
| `guest_error`, `guest_break` | the app reported a fatal error, or stopped on `svcBreak` |
| `HostTimeout`, `HostCrashed` | the emulator itself stopped answering, or died |
| `stuck` | the report says "looks stuck": four pictures, 300 frames apart, were equal although input was sent, and stayed so after B, A, START, each direction and a tap (only those you allow) |
| `guest_exited` | the app closed itself: listed, not a finding. If START does that, run again with `--keys` without START |
| `ok` | the session ran to its end |

`stuck` needs four equal pictures, so it is never reported with `--frames` under 1200, and a hang in about the last 900
frames of a session is listed as `ok`.

Findings with the same key are one finding: the failing function for a fault; the function of the crash report's PC (its
caller when that is an `svc` wrapper) for an error or break; the start state and the picture for `stuck`. So two bugs
that both die inside one helper (`memcpy`, `strlen`) are one finding.

**A finding's folder** holds `steps.txt` (the start state, the key and the steps, one move per line), `place.txt` (what
happened, the failing function and the app's threads), `host.log` and both screens before and at the failure. After
`HostTimeout` or `HostCrashed` there are the steps, the log and the last pictures only. `host.log` holds paths of your
machine: look at it before you share a folder. For `fault`, `guest_error` and
`guest_break` the steps are shortened first (60 runs at most): no input at all, nothing after the failure, fewer moves,
fewer waits. The short list is then run once in a new emulator; when it does not fail there, the whole session is kept
and marked `unconfirmed`. `stuck` is only cut after the first equal picture.

The extra presses on a still picture are not among the steps. `steps.txt` and `place.txt` list those that were made
(`extra presses at frame 1200: B, A, START`): make them yourself when you follow the steps by hand. `--replay` makes
them again.

`--replay FOLDER` plays a finding's steps once. It exits 1 while something still fails, also when the key is another one
(it says so), and when the app closes itself before the failure is reached; 0 only when all the steps ran with no
failure. Run it after your fix. One clean run is a good sign, not a proof: a rebuilt app gets a new start state and other
timing.

**A map of the screens met: `--map`.** The sessions also look at the screens, at the start and after every 300 frames of
moves, and `--out` gets three more files. It is a map of what random play met, not of the whole app, and about half of
its pictures can be the same room from another spot.

| File | Holds |
|---|---|
| `map.png` | one picture of each screen met, both screens of the console, after the start states |
| `map.md` | each screen's name, from which start state and in which session it was met first, and its number of steps |
| `map.ini` | a library of states: your start states as they are, and one entry `screen1`, `screen2`, ... per screen with the steps that lead there |

No state is saved during the hunt. Make the one you want, and use it as any other state of a library:

```
python -m libazahar states make LIB-hunt/map.ini screen3
python -m libazahar run APP --state LIB-hunt/map/screen3/state --frames 60
```

- A screen is new when more than 10 % of its picture differs from every screen already listed. Parts that move by
  themselves do not count, a picture that moves almost everywhere is never listed, and it must still look so a second
  later. Only the left eye and the colours are looked at.
- A look adds 120 frames of no input to the session. So a hunt with `--map` plays the same moves at other times than one
  without it, and its findings can differ. Its findings' `steps.txt` hold those waits. `--copies` never changes the map.
- A screen met after the extra presses on a still picture is not listed: those presses are not among the steps.
- A screen's entry has `exact_inputs = yes`: every read of the buttons by the app is from whole frames, as the hunt
  played it. It is a key of one state, `yes` or `no` (the default); keep it when you copy the entry.
- When one of your states is already called `screen` and a number, the new names are `x-screen1` and so on.
- `map.ini` names the app, the seed folders and the linked files relative to itself; the command says so when it could
  not (another drive on Windows). Share only `map.png`, `map.md` and `map.ini`: a state made from the map holds full
  paths of your machine. The pictures of an app belong to its author.
- A folder that already holds a map is refused.

**On the Old 3DS**, or on both consoles in one command: `--model old|new|both` (section 10d). Each console gets its own map
in its own folder.

**What it cannot tell you.**

- Random play can show that a fault is there, never that there is none.
- "Looks stuck" can be a screen that is meant to be still and ignores those buttons, such as an app that draws nothing.
  Look at the pictures.
- A fault that needs a long exact path is better reached with a state of the library placed close to it.
- It has run on a Mac, with this project's own test apps and two larger apps, and on Windows only in this project's own tests; on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS.

## 10d. Old 3DS or New 3DS (from 1.14.0)

The Old 3DS has half the cores and can give an app less memory, so an app tested only as New can fail there. One word
chooses the console: `"old"` or `"new"`. Without it you get a New 3DS, as before.

**The switch.** `Emulator(model=None)`, `"old"` or `"new"`; `emu.model` says which console runs; `libazahar.MODELS` is
`("old", "new")`. It sets the core option `citra_is_new_3ds`, so `model=` together with that key in `options=` is an
`ArgumentError`. Without `model=` the console is the one in `options=`, else the one that made the state of `state=`,
else the profile's (New). `run` and `live start` take `--model old|new`; `live status` has `model`. `Pool` and
`Wireless.open` pass `model=` on to each emulator.

**A test on both.**

```python
import pytest
import libazahar

@pytest.mark.parametrize("model", libazahar.MODELS)
def test_it_boots(tmp_path, model):
    with libazahar.Emulator("build/testapp.3dsx", tmp_path, model=model) as emu:
        emu.run(300)
```

**A library of states for the Old 3DS.** `model = old` in `[library]`, `StateLibrary(file, model="old")` or
`states list|make|path FILE --model old`. The argument wins over the key. Old states lie in `<folder>/old.model/`, so both
sets stay side by side and your New states stay fresh.

**A hunt on both.** `hunt LIB --model both` plays the same moves on a New 3DS and then on an Old one, and writes two
reports: `LIB-hunt` and `LIB-hunt-old` (with `--out DIR`: `DIR` and `DIR-old`). It exits 1 when either found something, or
when the Old states cannot be made. `--model old` hunts on the Old 3DS alone, into the `-old` folder. On the Old 3DS, and
with `both`, ZL and ZR are left out unless `--keys` names them. `--replay` takes the console from the finding.

**States and the refusal.** A state belongs to the console that made it. `state_model(path)` says which: `"old"`, `"new"`
or None when the file does not say. Loading the other console's state raises `StateError` before the core sees it, in the
constructor, `load_state` and `load_raw_state`, and the guest runs on. So open an Old state in a new
`Emulator(state=...)`, without `model=`.

**What the model changes.**

| Changes in the emulator | Old | New |
|---|---|---|
| Processor cores | 2 | 4 |
| Memory, an app with a New memory mode in its header | 64 MB, or what the header asks for Old: 32, 72, 80, 96 | 124 or 178 MB |
| Memory, an ordinary app without that mode | the same | the same size and limit as on Old |
| Memory, a `.3dsx` | told 96 MB | told 96 MB too, but may use 124 |
| "Is this a New 3DS?", the system model answer, which system applets are used | Old | New |
| An installed title or cartridge marked New-only (never a `.3dsx`) | refused | runs |

Limits for an app's threads, events and locks are the same on both.

**What it cannot show.**

1. Speed: both run at 268 MHz. A New 3DS app that asks for 804 MHz gets it only with `speedup` (below).
2. The second-level cache and slow memory: every instruction has a fixed cost.
3. Core 1: the app's time limit there is modelled in part (the "Single" mode is not), the system's own work on it is not.
4. Without `times`, drawing takes almost no time here (about 0.08 ms per command on a New 3DS, whatever is drawn; a
   console needs 0.5 to 9.9 ms for a frame), and SD writes and closes take none. With the words of "a console's times"
   below, "fast enough here" still proves nothing about your program on a console.
5. Before core lazpy.10 the C-stick, ZL and ZR answer on the Old model; a real one has none without the extra pad.
   From lazpy.10 they read as not pressed, except through `ir:user` (the Circle Pad Pro).
6. Without `strict`: limits of threads, events, mutexes, semaphores and timers are only logged, a thread on core 1
   starts without `APT_SetAppCpuTimeLimit`, and QTM answers on the Old model. All of these can work here and fail on a
   console. See `strict` below.
7. Not refused even with `strict`: the limits of memory, shared memory and address arbiters (no console has confirmed
   them), and `nfc:u`, which answers on both models although neither test console had it registered. Times of single
   instructions, system calls, thread switches and memory reads are not a console's; `times` (below) brings a few of
   them closer.
8. A `.3dsx` is given the 96 MB memory mode, so running out of memory on an Old 3DS can stay hidden. To test a program
   that ships as `.cia` for the Old 3DS, run its `.cxi`, which keeps the memory mode of its header.
9. With a core before lazpy.9, an app that starts a thread on core 2 or 3 without asking for the console first may end
   the emulator (HostCrashed) on the Old model. From lazpy.9 the thread is refused with an error, as on the console
   (`0xD8E007FD`), and a title whose header names such a core is not loaded.

A pass on the Old model is no proof of real Old 3DS speed.

**Try it with less processor.** Azahar can make the emulated processor slower at boot, to see what your program does
when it has less of it:

```python
with Emulator("app.3dsx", "runs/slow", model="old", options={"citra_cpu_clock_percentage": "50"}) as emu:
    emu.run(600)
```

The value goes in steps of 25 (100 is normal). Measured with our test app on the Old model, each run twice with equal
results:

- **Your program's own instructions get dearer.** Plain arithmetic took 1.33 times the busy ticks at 75, 2.0 times at 50
  and 4.0 times at 25. A program that waits for the screen looks the same until its work no longer fits a frame: with a
  heavy load, 25 took two frames of the emulator for each frame of the app.
- **The waits for the card and the drawing times do not shrink or grow.** With `times="sd"`, card jobs at 50 took under
  0.2 % longer than at 100. With `times="draw"`, drawing jobs took 0.3 to 7 % longer: that is the part your program's own
  instructions take. Without `times` drawing takes almost no time at any value.

**No value is an Old 3DS.** Arithmetic is about right at 100 and becomes too slow below it, while memory outside the
cache stays too fast. Use it to find what breaks when there is less processor, not to measure speed.

**The fast mode of a New 3DS.** Off by default. `Emulator(speedup=True)`, `run --speedup`, `speedup = yes` in the
`[library]` of a state library, or `states --speedup` and `speed --speedup`. Then an app that turns the 804 MHz mode on,
with `osSetSpeedupEnable` or in its header, gets three times the instructions per frame; an app that does not is not
changed. It needs core lazpy.9 (older: `NeedsLazpyCore`), and it does not go with the Old model. With the test app doing
plain arithmetic, the busy ticks (section 22) are a third of those without it, also after a state load. Only the
processor's clock changes: the second-level cache is not modelled. A state made without it does not know that the app had
asked through the call, so make such states again; a library's states count as old when the key changes. `live start`
takes `--speedup` from 1.17.0.

**Refuse what a console refuses (`strict`, from core lazpy.11).** Off by default. `Emulator(strict=True)`,
`run --strict`, `live start --strict`, `strict = yes` in the `[library]` of a state library, or `--strict` of `states`
and `speed`. An older core raises `NeedsLazpyCore` ("needs core lazpy.11 or later"). Both models:

| With `strict` | What the program gets | Without it |
|---|---|---|
| More than 32 threads, 32 events, 32 mutexes, 8 semaphores or 8 timers at once, the ones it already holds included | the next is refused: `0xC860180C` thread, `0xC860180F` event, `0xC860180D` mutex, `0xC860180E` semaphore, `0xC8601810` timer | created, a line in the log |
| The processor limit for core 1 at the start | 0 | 25 |
| A thread on core 1 while the limit is 0 | `0xE0A01839` | it runs |
| Limit 0 set after another value | `0xE0E01BF4` | accepted |
| Old only: a service whose name starts with `qtm:` | not registered; asking without waiting gives `0xD0406401`, else the thread waits for ever | it answers |
| `srv:IsServiceRegistered` | the true answer | every name longer than four letters reads as registered |
| `svcGetSystemInfo(0x10001)`, Old | `0xF8C007F4` | `0xD8E007ED` |
| `svcGetSystemInfo(0x10001)`, New | the clock that really runs here: 804 only with `speedup` after the program asked, else 268; L2 cache 1 with 804, else 0 | 0 and 0 |

**Timed waits, with `strict` or `times="draw"`.** An address arbiter wait with a timeout (libctru's
`LightEvent_WaitTimeout`) that another thread ends answers success, as on a console. Without either setting it answers
"timed out" whatever happened, as Azahar does. A wait that really runs out, or does not sleep, answers "timed out" in
both.

The numbers are from one New and one Old 3DS. Inferred, not measured: `qtm:` names other than `qtm:u` are hidden on
Old; a hidden name gets `0xD0406401`; the core 1 rules hold for a `.3dsx` too, and 0 is refused only after another
value. So `strict` may change in a later 1.x when a console has answered. A limit value over the maximum is still
accepted.

One difference stays: the test app held 5 threads on a console and could add 27; here it holds 3 and can add 29. Keep
a few threads to spare.

Before a release of a New 3DS program, run it once with `strict=True, speedup=True`.

**A console's times (`times`).** Off by default, and separate from `strict`. `times="sd"` (command line `--times sd`,
library key `times = sd`) makes some work take about as long as on a console. Four words, joined by commas in any
order, as in `"sd,draw,calls,cpu"`:

| Word | What gets a console's time | Needs core |
|---|---|---|
| `sd` | work on the SD card | lazpy.11 |
| `draw` | drawing: fills, copies, command lists and the pixels the triangles cover | lazpy.14 |
| `calls` | four system calls | lazpy.12 |
| `cpu` | the processor's waits for a result, and the memory barrier | lazpy.12 |

An older core raises `NeedsLazpyCore`.

**`sd`.** It covers the
program's own SD card (`sdmc:`), not the files of installed titles, save data or cards; making, renaming, deleting and
listing files stay as they are. The cost: 50 ms to open for reading or to `stat`; 95 ms to open for writing (making the
file, the first write and closing are inside it); 100 ns per byte read; 160 ns per byte written. Only the calling thread
waits. A read costs the bytes it got, not the bytes it asked for: one at the end of a file gets none and has no card
time.

| Whole job | model, ms | New 268 | error | New 804 | error | Old | error |
|---|---|---|---|---|---|---|---|
| write 4 KB | 96 | 118 | -19 % | 91 | +5 % | 75 | +27 % |
| write 64 KB | 105 | 126 | -16 % | 111 | -5 % | 500 | **-79 %** |
| write 1 MB | 263 | 276 | -5 % | 252 | +4 % | 924 | **-72 %** |
| read 4 KB | 50 | 74 | -32 % | 40 | +26 % | 51 | -1 % |
| read 64 KB | 57 | 76 | -25 % | 46 | +24 % | 75 | -25 % |
| read 1 MB | 155 | 149 | +4 % | 130 | +19 % | 126 | +23 % |
| 5 KB open, write, close / `stat` | 96 / 50 | 100 / 57 | -4 / -12 % | 67 / 46 | +43 / +8 % | 75 / 50 | +28 / 0 % |

This is the order of size, on two cards, not the numbers of your card. A 1 MB read is faster with the setting than
without it. Changing four bytes of an existing file also costs 95 ms; that case was not measured.

**Many small reads: `sd` hides the fault.** By our table a read costs 100 ns a byte and nothing for being a read, so one
of 2 KB costs little more than the call. Measured in the emulator with the test app, 1,000 reads of 2 KB from one open
file took 227 ms with `sd` and 922 ms without it, on both models. A program that reads in many small pieces therefore looks better
with the setting on. A 3DS port reported, from one console of each kind, about 29 ms a small read on an Old 3DS and 8 ms
on a New one; the same Old console also read 2 MB from 160 scattered places in 0.78 s. These differ a lot, so measure
your own reads on your console.

**`calls`.** `svcSleepThread`, `svcSignalEvent`, `svcWaitSynchronization` (one object) and `svcGetSystemTick` take the
ticks of a value between the two consoles, which differ by 13 %. No other call changes. Ticks here against the console:

| Measured | New at 268 MHz | New at 804 MHz | Old |
|---|---|---|---|
| two tick reads | -1 % | +1 % | +1 % |
| a sleep of 0 | -2 % | -2 % | +2 % |
| signal and wait on one core | -7 % | -4 % | +4 % |
| one tick read | -18 % | -16 % | -28 % |

- One tick read is now shorter than a console's (without `calls` it is too long by 26 to 46 %): one read and a pair of reads
  do not fit one number. How signal and wait share their sum was not measured.
- **A hand-over to a thread on another core is still not a console's.** With core 1 at limit 30, a round trip from core 0
  and back takes this many times as long here as on a console. Two busy cores see each other only once per slice of the
  emulator.

  | Words in `times` | New at 268 MHz | New at 804 MHz | Old |
  |---|---|---|---|
  | none | 2.4 | 5.3 | 4.5 |
  | `calls` | 1.9 | 3.5 | 3.0 |
  | `cpu` | 4.2 | 3.1 | 4.4 |
  | `sd,calls,cpu` | 2.8 | 3.3 | 3.0 |

  `cpu` makes this case worse on a New 3DS at 268 MHz: with all the words it is further from the console there than with
  no word at all. If your program hands work between cores there, measure with `calls` alone.

**`cpu`.** Without it, a chain of multiplies or of loads through a pointer runs as fast as the same instructions apart.
With it, an instruction whose input is not ready yet is charged the missing cycles: after multiplies, loads of one
register, float operations, float loads and moves, with the numbers of ARM's manuals. Flags and everything else wait
nothing. The data memory barrier takes 30 cycles more, which makes a free `LightLock` right (+0.5 %).

| Measured, cycles here against the console | New | Old |
|---|---|---|
| chained integer multiply | -3 % | -2 % |
| chained float multiply-add | -8 % | -8 % |
| load through a pointer, per load, 4 KB / 16 KB | -6 % / -11 % | -4 % / -9 % |

- The wait is worked out from the code alone, the instruction and up to 8 in front of it, so a run, single steps and a
  run after a state load agree. One exception: a program, a cheat or a module load that rewrites the instruction just in
  front of code that has run already leaves that code its old wait until a state load.
- It has **two errors at a loop or any other branch target**, at most one instruction's wait a time it is reached: a
  wait from a loop's last line to its first is not seen (too short), and the target line is charged the wait of the line
  in front of it, also when that line was jumped over (too long). A wait across the edge of a 4 KB page is not seen.
- Under the interpreter (core option `citra_use_cpu_jit=disabled`) `cpu` does nothing, and nothing says so.
- Not in it: reads that miss the cache (a pointer chase over 128 KB is still about 16 times too fast on a New 3DS at
  268 MHz, 15 on an Old one, 7 at 804 MHz), a loop of plain memory reads (2.4 times too fast at 4 KB), and integer
  arithmetic without a wait, which was 11 % slow before and still is.

One New and one Old 3DS gave the numbers. They are not a promise about your program's speed.

`calls`, `cpu` and both together cost no host time that we could measure: on our test app (it draws and keeps the
processor busy, and makes few system calls) the fastest and the 10th percentile of a frame were within 1 % of no word.

**`draw`.** The picture is made at once, as before; the "finished" signal of each command comes later. Commands sent
while another runs are done one after another, as a console did with a clear, a draw and a copy. The costs:

- a memory fill per byte (of two buffers in one command the larger counts), a copy to the screen or into tiled form per
  pixel, and a fixed part;
- a command list per triangle and per draw call, where a triangle costs the larger of 39.3 ticks and 1.580 ticks times
  the pixels it covers (so one full screen of 240 x 400 is about 151,680 ticks);
- a cache clean of a whole block of linear memory of 1 MiB or more: 16,000 ticks more for the caller.

An Old 3DS uses the 268 MHz numbers (and 8,000 ticks less for the fixed part of a copy to the screen), `speedup` the
804 MHz ones where the two differ; the pixel cost is the same at both.

**How the pixels are counted.** The vertex shader of the draw runs a second time (the picture is not touched), and each
triangle is cut at the near plane, the viewport, the scissor box and the render target. There is no depth test: a
pixel that the depth test would reject counts as filled, and so does one that blending or an alpha test discards. The
count costs your computer time, so it has a limit for each command list, counted in shader steps (a vertex: the steps of
its shader and 10, up to 25,000 a list):

- a draw of many triangles runs only every k-th one, which stands for k; no draw has more than 171 triangles run;
- **a heavy scene can come out too short once the limit is used**: each later draw costs 39.3 ticks a triangle, whatever
  it covers;
- **a thinned draw with a few triangles over 1,000 pixels comes out too short, in our sums by 20 to 75 %.** Such a
  triangle, with fewer than 4 like it among the run ones, counts once, so that a sky never counts k times. A ground or a
  room with a few near triangles is such a draw;
- **a large, uneven draw is sampled.** On a test mesh of 9,600 triangles of very different sizes, none of them far over
  1,000 pixels, with a short shader (3 steps: 169 triangles run), one standard deviation of the result was 8 % and about
  1 order of the triangles in 14 gave an answer more than 15 % off. A longer shader leaves fewer to run: with a shader of
  100 instructions about 38 run, and one standard deviation is 17 %. A mesh whose sizes repeat with exactly the period
  of k can be many times off.

Not counted: vertices sent one by one, the triangles of a geometry shader, a draw with a scissor box that excludes or with
the extra cut plane, and a shader that runs more than 10,000 steps for one vertex (these cost 39.3 ticks a triangle or
nothing, as before). A DMA copy and a texture copy cost nothing and keep their place in line. Texture size, the number of
textures and the pixel pipeline are not in the cost: it was measured on one plain textured layer, so **a full-screen pass
without a texture may be much too slow here**, and many textures may be too fast.

Every count is the same on every computer. A state load changes none of a command list that raises its "finished"
interrupt (libctru's lists do); after one that raises none, a load can change what the next list counts. Against
a console: in 84 rows measured on real consoles, the measurements the costs were taken from, no row was more than
15 % off (from -11.6 % to +13.3 %). That was a Mac core built shortly before the released lazpy.14; no other scene was
compared with a console. A few percent between two builds prove nothing. A program that hangs or races
only with `draw` may do the same on a console; try it without `draw` to tell. `draw` also slows the run on your
computer: on an Apple-silicon Mac, a frame of our heavy test scenes (one draw of 20,000 triangles, or 100 draws of
1,000 with a shader of 8 or 100 instructions) took 1.14 to 1.19 times as long with `draw` as without.

With `strict` and `times`, as with `speedup`: they are fixed at boot, two runs with the same settings are equal to the
tick, and a state does not record them. A state loads under any setting, and a wait that was running when it was saved
ends when it was due. **Make a state again with the settings of its test.** A state made by a core before lazpy.11 may
also count threads or semaphores that were closed long ago: with `strict` every new one is then refused.

## 10e. What the program does: ends, crashes, HOME, network (core lazpy.10)

An older core refuses all of this with `NeedsLazpyCore` ("needs core lazpy.10 or newer"; a `run` flag exits 2, a live
verb 13).

| Python | Command line and live | What it does |
|---|---|---|
| `after_end="stay"` | `--stay` | the program ends or crashes: the run returns there with `stopped_by` `app_ended` (exit 10) or `app_crashed` (exit 11) instead of closing or raising `GuestError`; memory, threads and registers stay readable; then `reboot()` or `load_state()` |
| `RunResult.crash` | `crash` in the reply | the crash of an `app_crashed` run: `exception`, `pc`, `lr`, `thread`, `where` |
| `RunResult.events` | `events` in the reply, `live events NAME` | app events: `start`, `end`, `jump`, `suspend`, `resume`, `crash`, each with `frame`, `title_id`, `name`, `detail` |
| `home="hold"` | `--home hold` | HOME suspends the program and it stays suspended; its other threads go on unless it stops them |
| `suspended` | `status`: `suspended` | True while HOME holds the program |
| `running` | `status`: `running` | what runs now: `title_id`, `name`, `state` (`running`, `suspended`, `ended`, `crashed`; after a state load a crashed program reads `ended`) |
| `resume_app()` | `live resume NAME` | the held program goes on; nothing held: `StateError` ("press HOME first"); refused while a HOME Menu runs, in a Wireless link and inside a callback |
| `close_app(frames=600)` | `live close-app NAME` | asks the held program to end and runs until it has; `StateError` when it has not within that many frames. Without `after_end="stay"` that end closes the emulator |
| `net="off"`, `set_net(mode)` | `--net off`, `live net NAME off` | `on` (default), `off` (no connection, every lookup and connection fails) or `loopback` (only this machine); `reboot()` starts with `net=` again |
| `app_memory=64` | `--app-memory 64` | the memory a `.3dsx` gets, in MB: 32, 64, 72, 80 or 96 |

```python
with Emulator("build/app.3dsx", "work", home="hold", after_end="stay") as emu:
    emu.run(30)
    r = emu.do("home; wait 30")
    print([e.kind for e in r.events], emu.suspended, emu.running.state)   # ['suspend'] True suspended
    emu.resume_app()
```
`Rewind(debug=True)` (section 12x) sets `after_end="stay"` itself.


## 10f. A 64-bit atomic at a bad address (core lazpy.16)

A 64-bit atomic (`__atomic_load_n` of a `uint64_t` and its relatives: the instructions `ldrexd` and `strexd`) wants an
address that divides by 8. One Old 3DS was reported to stop on one that does not; **we have not measured it
ourselves.** The emulator runs it without complaint, so it can be counted, or made to stop the app.

- `emu.atomics()` returns `BadAtomics(loads, stores, addr, kind, tid)`: how many `ldrexd` and how many `strexd` with a
  reservation were at a bad address since the boot, and of the first one the address, `kind` (`"load"` or `"store"`)
  and the thread. Frames that going back (12n, 12x) runs again are counted again. `addr`, `kind` and `tid` are `None` when both counts are 0. It is always counted; there is nothing to switch
  on. The 4- and 2-byte forms are not checked, and the count does not say where in the code it happened.
- `Emulator(..., align_stop=True)` (`run --align-stop`, `live start --align-stop`, live protocol 21) ends the app with a
  data abort at the instruction, so the crash names the place: with `after_end="stay"` the run stops with `stopped_by`
  `app_crashed` and `result.crash.exception` is `data abort: 64-bit load at 0x...: alignment fault (FSR 1)`; else a
  `GuestError` says `Data Abort` and the pc, without the word alignment. It is a boot option: off by default, **not
  part of `strict`**, and a state does not record it. The app's own exception handler is not called. The interpreter
  refuses it, and a core older than lazpy.16 raises `NeedsLazpyCore` before a frame runs. With the switch on, a
  `strexd` without a reservation is stopped too, although the count alone would pass it over.
- `run` prints one line when the count is not zero (`--json`: a key `atomics`), and a live session's `status` and
  `break` replies have the same line under `atomics`.
- `hunt`, the state library, `speed` and the pytest part do not get the switch.

## 11. Stock core and our core

Stock: SD text stops, guest errors, savestates (the same log fields after a state restore, gated on the test app).
Repeats are exact only on our core, where the repeat gates run (PLAN 2.4); on the stock core they record the
difference only. Our patched core adds debug text, memory reads and the watch list (section 12a). It also exports a
movie call; neither the host nor Python uses it (section 4). Calls that need our core raise `NeedsLazpyCore`. The table of
both cores is in section 16. From lazpy.6 our core also tells the app about the lid, the battery, POWER, the 3D slider
and steps (section 12o), mutes voices, lists textures and reads physical memory (section 12p) and switches cheats on and
off (section 14a).
On the stock core the guest clock is the host's wall clock, read in UTC (section 10a).

## 12a. Guest memory (our core only)

`emu.memory.read(addr, n)` returns `n` bytes at a guest virtual address of the running app's process;
`write(addr, data)` stores bytes. Widths `u8 u16 u32 u64 s8 s16 s32 s64` are callable (`emu.memory.u32(addr)`) and have
`raw_read(addr)` and `raw_write(addr, value)` (libmgba-py's names); `write_u8 .. write_u64` are range-checked,
little-endian. Calls happen between batches. The guest may be part-way into a frame, so a record of several fields can
be torn (some fields from the frame before); the watch list has the same property. A range with an unmapped page
(address 0 included) raises `GuestMemoryError` (`.addr`, `.length`); a failed write changes nothing. A bad range
(negative, past 4 GiB, length 0 or over 64 MiB) is an `ArgumentError`. On the stock core every memory call and every
`watch=` raises `NeedsLazpyCore`.

**Writes to code** (from 1.8.0; core lazpy.4 and later). A write into the app's own code takes effect at
once: the host drops the translated code of all cores, and breakpoints stay. It knows where the code is from the header
of a `.3dsx`, `.cxi` or `.elf`; for other files, a `.cia` too, it takes all of 0x00100000 to 0x04000000. Only code that the app
loads or makes itself, outside that range, still needs a push: `emu.breakpoints.add(addr)` and then
`emu.breakpoints.remove(addr)` at an address with no breakpoint of your own.
Tested on the real core (lazpy.6, on a Mac and a Windows PC, with the test app): a write into a `.3dsx` app's code took effect. Not
tested there: the other file kinds, the whole-range rule, that breakpoints stay, and older cores.

**Watch list.** `run(frames, watch=[(addr, words), ...], watch_every=1)`: at most 32 entries of 1..256 u32 words. After
every `watch_every`-th batch frame, and after the last frame run, the host reads each entry; `result.watch` is a tuple
of `WatchRow(frame, status, data)` (`frame` absolute, `data` one `bytes` per entry, `row.u32(entry, word)`). An
unmapped entry reads as zeros and sets the row status (`AZH_E_UNMAPPED`), the batch goes on. Rows live in a 4 MiB area
of `host.map`; a batch that needs more rows is refused with an `ArgumentError` naming the largest frame count that fits at
that `watch_every`. States saved under ABI 2 still load.

**Names from the ELF.** With `Emulator(app, workdir, elf="app.elf")` (or an `.elf` app, which is its own ELF), a `watch`
entry's address and every `memory` address may be a symbol name: `("counter", 4)`, `"counter+0x10"`, `emu.memory.u32("counter")`.
Names resolve in the parent. A string that reads as a number (`"0x1F000000"`) is an address. A name with no ELF, an unknown
name or a name defined twice at different addresses is an `ArgumentError`; `emu.symbols` is the read-only name table. A
`Symbol` has `name`, `addr` (bit 0 cleared for a Thumb function), `size`, `kind` and `thumb`.

**Domains.** `emu.memory.domains()` returns the mapped guest memory as `Domain(name, base, size)` runs, by address;
`emu.memory.domain("heap")` returns one. A window with several runs gets `heap`, `heap.2`, ...; the main thread's stack is
`stack`. The names are `image`, `heap`, `stack`, `shared`, `linear`, `extra`, `vram`, `dsp`, `config`, `sharedpage`, `tls`.
`linear` is the linear heap, at 0x30000000 for every `.3dsx` and at 0x14000000 for apps built for system versions before
8.0.0; v1.6.0 and earlier list and search only the second place. The list comes from a quiet page probe (no host.log lines). It is
cached and dropped on `run`, `load_state`, `load_raw_state` and `reset`. The stock core raises `NeedsLazpyCore`. `run --domains` prints
`domain NAME base=0x... size=0x...` after the run (and `"domains"` in `--json`; absent after a guest exit).

**Search.** `emu.memory.search(value, width=4, domain=None, limit=10000, align=None)` finds an int (1, 2, 4 or 8 bytes,
little-endian) or a bytes pattern and returns `SearchResults`: iterate it for addresses, `.values`, `.truncated` (more than
`limit` matches), `.bytes_scanned`. The default covers `image`, `heap`, `stack`, `shared`, `linear` and `tls`; `vram`, `dsp`,
`config` and `sharedpage` only when named in `domain=` (a name, a `Domain` or a list; a window name covers its runs).
`align` defaults to the width for an int and 1 for bytes. Reads are chunked with overlap, so a value across a chunk edge is
found once. `results.narrow("changed" | "unchanged" | "increased" | "decreased")` or `narrow("equal", value)` re-reads only
the result addresses, compares with the last snapshot (unsigned), keeps those that pass and returns the same object.
Plain Python (numpy is used when installed); judge the cost by `bytes_scanned`.

**Exit watch.** A watch list on our core is read once more on the frame the guest exits, so a final row written just
before `exit` reads back: `result.watch[-1]` with `stopped_by == "guest_exited"`.

**Threads (core lazpy.2).** `emu.threads()` returns a tuple of `ThreadInfo(tid, pid, status, status_name, core,
priority, is_current, pc, lr, sp, cpsr)` for every guest thread on every core, read between batches. A core's current
thread (`is_current`) is read from the live CPU, every other thread from its saved registers. System-module threads may
be listed too, so filter by `pid`; `pid` is `0xFFFFFFFF` for a thread with no owner process. Bit 5 of `cpsr` is the
Thumb bit. On the stock core and on a lazpy.1 core it raises `NeedsLazpyCore`.

## 12b. Audio

`run(frames, audio=True)` keeps the audio the app made during that batch: `result.audio` is int16 stereo (a numpy array of
shape `(n, 2)` when numpy is installed, else an `array.array('h')` of interleaved left, right values) and
`result.audio_rate` is the core's sample rate in Hz. Without `audio=True` nothing is captured, `result.audio` is `None`
and `audio_rate` is 0. `run_until` takes the same argument. After a guest exit the audio may be empty with `audio_rate`
0 (always on the stock core). The audio is not part of
`RunResult` equality and is left out of its `repr`.

What to expect: the batch holds whatever the guest's sound library produced while those frames ran, about the rate times
the batch's time in seconds. The core emits no samples until the app's sound starts, so a first batch that ends before
then holds nothing (`len(result.audio) == 0`). On the tone test app the sound starts about 1.6 guest frames after the app
asks for it, so the count of a long batch is up to 3 guest frames short of `frames` times the rate over 59.83, and at
most 1 frame long; that measured window is what `test_audio_live.py` checks. The samples are interleaved left, right.
The capture goes through a file in the instance folder (`audio.raw`), which is removed when the batch returns or fails;
a 10 minute batch is about 80 MB on disk while it runs, and the same again in memory (with numpy the file is read
straight into the array, so no second copy is made).

The app's audio library looks for a component file on the SD card; the tests seed a made-up one
(`tests/python/dsp_component.py`), which Azahar's high-level DSP ignores apart from logging its hash.
`test_no_component_file_gives_silence` shows what happens without it. The tone test app is `testapp-tone/`
(`make testapp-tone`); it plays 440 Hz on the left and 660 Hz at half the level on the right, and
`tests/python/test_audio_live.py` runs it. No release ships the tone app, so in a clone without devkitARM those
tests skip. The same tests pass on macOS (arm64, our core lazpy.4; the macOS CI job does not run them, for the same reason).

## 12c. Microphone

`Emulator(app, workdir, mic="voice.wav")` (CLI: `run APP --frames N --mic voice.wav`) lets the guest record from a file.
The file is a WAV of integer PCM, 8-bit (unsigned) or 16-bit, mono or stereo (the two channels are averaged), at 8000 to
192000 Hz; `WAVE_FORMAT_EXTENSIBLE` with the PCM subformat is accepted. 24-bit, 32-bit, float and compressed files are
refused with an `ArgumentError`, as is a file with no samples. Python converts it with the standard library only (linear
resampling in integer arithmetic, so the bytes are the same on every machine and every Python from 3.10) to
`<workdir>/mic.raw`, 48000 Hz mono signed 16-bit, and the last sample of the file stays the last sample of the feed. The
converted feed may be at most 8 MiB, 87 seconds; a longer file is an `ArgumentError`, before anything boots. `mic=`
also sets the core option `citra_input_type=frontend` (the profile has `none`, and the core then never asks for a
microphone); without `mic=` nothing changes and the guest sees no microphone.

- `emu.set_mic(wav)` swaps the feed and restarts it at sample 0; `emu.set_mic(None)` gives silence and frees the feed.
  On an `Emulator` booted without `mic=` it raises `ArgumentError` ("boot with mic= to swap feeds"): the core was refused
  the microphone at boot and cannot be given it later. A file that cannot be read leaves the old feed in place.
- `emu.mic_info()` returns `MicInfo(delivered, due, state, bytes)`: samples handed to the core since the feed last
  restarted, samples due by frame count, 1 while the guest is sampling, and the live feed size in bytes (0 with no feed).
- The feed restarts at sample 0 at boot (with or without a state), `reset()`, `load_state`, `load_raw_state` and whenever
  the guest restarts its sampling (a rate change included).
- On core lazpy.4 the guest gets 546.25 samples per frame (checked at frames 60 to 170, Mac and PC: the accepted range is 542 to 548), about real time at the guest's 32.7 kHz; on lazpy.3 and older it got about 87 (the core read 128 samples per frame, so the file played about 6.3 times too slowly). The samples arrive in order and are the same on every run. Pacing is by frame
  count, never by the clock.
- Live sessions take `--mic FILE` too (section 2b).

## 12d. Registers, step, breakpoints and watchpoints (our lazpy.4 core)

All of this needs core lazpy.4 (the stock core and older cores raise `NeedsLazpyCore`). To change code, just write it
(section 12a, "Writes to code"). Adding and removing a breakpoint is needed only for code that the app loads itself.

- `emu.regs(tid=None)` returns `Registers(r, cpsr, fpscr, fpexc, vfp, tid)`: `r` is r0-r15 (16 ints; `r[15]` and `.pc` are the pc), `vfp` 64 words. `tid=None` is the stopped thread after a stop, else core 0's current thread. `Registers.tid` is the tid the core says it read (word 83 of `azh_regs`, 84 words in all), so it cannot disagree with the registers; on an older core that does not say, Python labels it from the last stop or core 0's current thread (None if there is none). A `run()` that stops nothing makes the core forget the last stop's thread. `emu.set_reg(index, value, tid=None)` writes one word; the index is the core's order: 0-15 r0-r15, 16 cpsr, 17-80 the 64 VFP words, 81 fpscr, 82 fpexc. Writing the pc moves the thread.
- `emu.step(n=1)` runs `n` guest instructions (1..10000, else `ArgumentError`) of the stopped thread (or core 0's current one) and returns a `StopInfo`; `reason` is `"thread_switch"` when the thread blocked first, else `"frames"` (all `n` ran).
- `emu.breakpoints`: `add(target)`, `remove(target)`, `clear()`, `len()`, iteration (sorted addresses). `target` is an int or an ELF symbol (`NAME` or `NAME+OFFSET`, from `elf=` or the app). At most 64. They need the JIT: under the interpreter (`citra_use_cpu_jit=disabled`) `add` raises `ArgumentError` naming it, while `step` and `regs` still work.
- `emu.watchpoints`: `add(target, length=4, kind="w")` (`kind` `"r"`, `"w"` or `"rw"`; `length` 1..4096), `remove(target)`, `clear()`, iteration of `(addr, length, kind)`. At most 16, one per start address. Not `run(watch=...)`: that is the older memory sampling and keeps its name. A guest remap of a watched range drops the watch.
- A hit ends `run()` or `step()`: `result.stopped_by` is `"breakpoint"`, `"watchpoint"` or `"thread_switch"` and `result.stop` is `StopInfo(reason, addr, value, size, pc, pc_exact, tid)`. There is no read/write field: the core does not export one. On a watch stop `value` is not reliable (the default route returns 0 on the test app). `pc` is the stopped thread's pc: the instruction after the access by default; with `Emulator(exact_watch=True)` (boot option `citra_lazpy_exact_watch=on`) `pc_exact` is True and `pc` is the accessing instruction. The exact route re-runs nothing: a load, store, push, pop or LDM/STM stops once, at the instruction, with the registers as they were before it (the core restores them), and `run()` carries on past it. Atomic accesses (LDREX, STREX, SWP) take the default route even with `exact_watch=True`: the stop is after the access and `pc_exact` is False. Measured on the Mac (arm64 core, the test app, load about 11, 3 runs of 600 frames each): with `exact_watch=True` and watches set, a run took 1.08x (four hot words) to 1.38x (a wider set) the time of the same run with none set. On the PC (x64 core, load 0, 3 runs of 600 frames each) the same runs took 1.82x (four hot words) and 2.10x (a wider set) with `exact_watch=True`, and 1.01x and 1.35x on the default route; a program that hammers its watched pages can pay much more, so measure your own. With a watch set the exact route pays a host call per memory instruction anywhere in guest code; with none set it is unchanged.
- `emu.call_stops` (core lazpy.16) stops **before** a system call or a service request that you name:
  `add(0x24)` (a system call number, 0..255), `add("fs:USER")` (a port name: every request to it),
  `add("fs:USER", 0x080201C2)` (a port and the request's first word) or `add(word=0x080201C2)` (the word alone; use
  this for an open file, whose session has no port name). Also `remove`, `clear`, `len` and iteration; at most 8. A
  stop ends the run with `stopped_by` `"call"`; `stop.addr` is the system call number and `stop.value` the request's
  first word. It matches every process and thread. The guest clock may move by a tick. With `Rewind(debug=True)` the
  recorded history ends at a call stop: `back` still reaches the frames before the stop, but the frames between a stop
  and the next kept point are refused ("a call stop"), and `past` does not look across a stop. In GDB it is a plain trap. The
  list is put back after a state load, a reset or going back.
- Continue is the next `run()` or `step()`: the core steps the stopped thread once past the breakpoint itself. A run that hit a breakpoint is repeatable, but never equal to the same run with no breakpoint.
- Cost: a watch costs time in proportion to the guest's accesses to the watched pages; breakpoints that are not reached cost nothing you can measure (PC, lazpy.4 against lazpy.3 with none set: 1.007 times the median frame time; 16 listed breakpoints against none: 1.008 times; limits 1.02 and 1.05). Watches, re-measured by lane E on the test app (Mac, load 67 to 90, 3 interleaved runs of 600 frames per setting, ratios to no watches with the same `exact_watch` setting): 4 watches on the page the app writes every frame 1.05 (exact) and 1.33 (default); 4 watches on the app's stack page and two data pages 1.01 and 1.24; the runs swing by more than that between repeats (0.62 to 1.94 s for the same job), so read these as "not measurable" on this app. The worst case is a program that hammers a watched page: lane S2's spike app, 34.65 million accesses per 1000 frames to 4 watched pages, ran about 11 times slower (docs/reviews/p13-s2-report.md). Watches on cold pages cost nothing.
- CLI: `run --break`, `--watchpoint`, `--home`, `--exact-watch` (section 2a). The live verbs are in section 2b.
- Example: `examples/debug_break.py` (a breakpoint, `regs`, `step`, then a write watch on the test app).
- An emulator run is not a hardware pass.
- With `Rewind(debug=True)` (section 12x) your stops, steps and register writes are part of a history that can be replayed:
  `emu.past.stop()` goes back to an earlier one, `emu.past.last()`, `cont()` and `step()` run backwards to a
  breakpoint, a watchpoint, an access or an instruction.

## 12e. Camera

The guest's cameras show PNG files or arrays that your script gives them (core lazpy.5; an older core raises
`NeedsLazpyCore`). The computer's own camera is never opened.

```python
emu = Emulator(app, workdir, camera="room.png")                                  # all three cameras
emu = Emulator(app, workdir, camera={"outer": "room.png", "inner": "face.png"})
emu.set_camera("other.png", which="outer")                                       # from now on; None is black
emu.run(600, camera=[(120, "b.png"), (300, None, "inner")])                      # before frames 120 and 300 of this batch
```

- `which` is `"all"` (the default), `"outer"` (both outer lenses), `"outer_right"`, `"outer_left"` or `"inner"`. An app that
  uses both outer lenses at once is untested.
- A picture is a PNG path, a numpy `(height, width, 3 or 4)` uint8 array, or `(width, height, rgb_bytes)`. A PNG must be
  8-bit (grey, grey with alpha, RGB, RGBA or palette) and not interlaced; alpha is ignored. Sizes go from 1x1 to
  2048x2048. A 2048x2048 photo takes up to about 15 seconds on our Mac to read, so resize big photos first.
- The picture is fitted to the size the guest asked for: it fills the frame, keeps its shape, and the overhang is cut
  equally on both sides. A picture of exactly that size arrives with its pixels untouched, then in the guest's own format
  (RGB565 or YUV422).
- The guest gets the picture that is set when its capture completes, also when you set it in the middle of that capture.
- The inner camera is mirrored by default, as the camera service itself sets it up; an app can turn that off.
- Lens effects (sepia and so on), exposure and noise filters do nothing.
- When a run stops early, the changes planned for later frames are not made, so give them again with new frame numbers.
- When a change is refused at frame N, the frames before it have run and the earlier changes stay (exit code 13, or 2 for
  a bad argument).
- `RunResult.frame_open` is 1 when a debug stop ended the batch inside a frame; `set_camera` and the tag calls then raise
  `StateError` until the next `run`.
- Command line: `run --camera` and `--camera-at` (section 2a), `live start --camera` and `live camera` (section 2b). What a
  savestate and a reset do to the pictures: the table in section 10.

## 12f. NFC tags

`nfc_place(path)` puts a tag file on the emulated NFC reader; `nfc_remove()` takes it off. The file must be in the
plain (unencrypted) layout; anything else is refused. This project has no keys and cannot decrypt or sign a tag.
`make_test_tag()` makes a synthetic tag for testing your own homebrew. It is not a copy of any product, and it is not
signed, so it is not meant for a real console. No tag files are included, and we do not help obtain them.

The layout is that of an amiibo tag, 540 bytes. All of this needs core lazpy.5 (an older core raises `NeedsLazpyCore`).

```python
from libazahar import Emulator, make_test_tag
tag = make_test_tag(serial=1, name="lazpy")          # bytes; path="tag.bin" also writes the file
emu = Emulator(app, workdir, nfc=tag)                # on the reader before the first frame
emu = Emulator(app, workdir)
emu.nfc_wait_searching(max_frames=600)               # runs until the guest searches; returns the frames it ran
emu.nfc_place(tag)                                   # bytes or a path
emu.nfc_state()                                      # NfcState(state="found", tag_on=True)
data = emu.nfc_remove()                              # takes it off and returns its bytes; nfc_read() leaves it on
emu.run(600, nfc=[(200, tag), (400, None)])          # on before frame 200, off before frame 400
```

- A tag may be placed at any time, also before the guest searches: the guest's next search finds it.
- The tag stays on the reader until `nfc_remove()`. Nothing takes it off after a while, so take it off yourself to test
  what your app does when a tag leaves, at any frame you like.
- The tag's bytes, not its file, are on the reader and in a savestate. A state names neither the tag file nor its folder,
  and your file is never written: to keep what the guest wrote, save the bytes of `nfc_read()` or `nfc_remove()`.
- Where stock Azahar writes random filler bytes into a tag, our core writes zeros; no run has tried that, or a guest that
  deletes or formats a tag.
- The state is `off` (the guest has not started the reader), `ready`, `searching`, `found`, `removed`, `mounted` or
  `partly_mounted`.
- When a run stops early, the changes planned for later frames are not made, so give them again with new frame numbers.
- When a change is refused at frame N, the frames before it have run and the earlier changes stay (exit code 13, or 2 for
  a bad argument).
- Command line: `run --nfc`, `--nfc-at` and `--nfc-out`, and `make-test-tag` (section 2a); `live nfc` (section 2b). What a
  savestate and a reset do to the tag: the table in section 10.
- An emulator run is not a hardware pass.

## 12g. Local wireless

Use it to test your app's multiplayer with two or more copies of the emulator on one computer. It is the emulated local
wireless (UDS): the copies see each other, and nothing else does. It needs core lazpy.5 (an older core raises
`NeedsLazpyCore`, "local wireless needs core lazpy.5"). The first release with that core is 1.6.0 (section 17).

**Example 1: boot two copies and link them.** It uses our test app (`make testapp-uds`), which reads its role, host or
join, from a file on its SD card, and opens local wireless when you press A. Run it from the repo root.

```python
import shutil
import sys
from pathlib import Path

from libazahar import Buttons, Emulator, Wireless

app, elf = "build/testapp-uds.3dsx", "build/testapp-uds.elf"
root = Path("runs/wireless")
shutil.rmtree(root, ignore_errors=True)
for role in ("host", "join"):
    (root / f"seed-{role}" / "uds").mkdir(parents=True)
    (root / f"seed-{role}" / "uds" / "role.txt").write_text(role)

press_a = [(60, Buttons.A), (65, 0)]
each = [{"sd_seed": root / "seed-host"}, {"sd_seed": root / "seed-join"}]
with Wireless.open(app, [root / "a", root / "b"], each=each, elf=elf) as link:
    a, b = link.copies
    r = link.run(600, inputs={a: press_a, b: press_a}, shots={a: [600], b: [600]})
    print(r.frames, r.stopped_by, r.stopped, len(r.packets), r.shots[a][600].top)
    nodes = [emu.memory.u32("g_uds+36") for emu in (a, b)]       # the app's own count of linked copies
    print("linked copies, as each one sees it:", nodes)
if nodes != [2, 2]:
    sys.exit("the two copies are not linked")
```

**Example 2: link two copies that are already open, from a saved state.** Put these lines below example 1. The state is
saved before the app opens wireless, so both copies can start from it, each with its own role file.

```python
lobby = root / "lobby.state"
with Emulator(app, root / "lobby", elf=elf) as emu:
    emu.run(55)
    emu.save_state(lobby)

with Emulator(app, root / "c", state=lobby, sd_seed=root / "seed-host", elf=elf) as a, \
        Emulator(app, root / "d", state=lobby, sd_seed=root / "seed-join", elf=elf) as b:
    b.run(40)                                   # before the join, each copy can still run alone
    with Wireless([a, b], step=1) as link:      # from here on, only link.run moves them
        press_a = [(5, Buttons.A), (10, 0)]
        link.run(600, inputs={a: press_a, b: press_a})
        nodes = [emu.memory.u32("g_uds+36") for emu in (a, b)]
        print("linked copies, as each one sees it:", nodes)
if nodes != [2, 2]:
    sys.exit("the two copies are not linked")
```

`Wireless.open` boots one copy per folder, joins them, and closes them at the end. `each` is one dict of `Emulator`
arguments per folder. `Wireless([a, b])` joins copies that you opened, and its `close()` leaves them open. Join before
the apps open local wireless: otherwise you get `StateError`, "copy 1 already has local wireless open: join before the
app opens it". A copy stopped inside a frame gives "copy 1: a frame is open: run on first". `link.run` returns a
`WirelessResult` (section 20). Between two calls you can read memory and screens of each copy.

**Numbers to know.**

- A link has 2 to 8 copies. Each takes one slot of the cap (section 13), which is 4 by default.
- `Wireless.open` can wait until `LAZ_SLOT_TIMEOUT` while single scripts keep taking the slots that get free.
- Frames count from 1 in each `link.run` call, in `inputs`, `shots` and the result.
- `step` is how many frames every copy runs before packets are handed over: 1 to 30, default 1. A packet arrives at the
  end of the step in which it was sent.
- A bigger step is faster, and slower to answer: our test app's joiner was linked at frame 97, 106 and 118 with step 1,
  4 and 10.
- A run ends with a shorter step when `frames` is not a multiple of `step`. So with `step=4`, for example, `run(10)` twice is
  not the same as `run(20)`. Equal runs need equal calls.
- A copy in a pair runs slower than one copy alone: each step waits for the slower copy. We have no measured figure.

**What repeats.**

| How the copies start | Two equal runs give equal packets |
|---|---|
| `Wireless.open` on fresh folders | yes |
| the same folders again with `fresh_sd=True`, or the same state | yes |
| copies opened by hand on fresh folders, then `Wireless([a, b])` | no |
| an app that asks the system for random bytes | not promised |

The reason: the host's beacon holds its console id, and each new folder draws one at random unless `Wireless.open` sets a
fixed made-up one. Copies started from one state share that state's console id. Each copy gets a wireless address made
up by us.

**States.** A copy in a link cannot be saved, loaded into or reset. A load or a reset would switch its wireless off.

- Load, reset and its own `run` raise `StateError`: "this copy is in a Wireless group: use link.run, or link.close()
  first".
- Save raises `StateError`: "this copy is in a Wireless group and a state cannot hold the link: link.close() first".

`link.close()` is always allowed, also while the apps have wireless open. Packets still waiting are dropped. A copy that
goes on alone can join again only after its app has closed wireless. You can save a copy that is in no link while its app
has wireless open, but the state does not hold the wireless session: after a load the app believes it is open and the
service is closed.

**Stops and ends.** `stopped_by` says why a run ended, `stopped` is the index of the copy that stopped it (the lowest
when two did, `None` when all frames ran), and `frames` counts whole steps only.

- A breakpoint or a watchpoint keeps the link. The other copies finish the step, and you can read and `step` the stopped
  one. The next `run` first finishes the cut step: ask for at least that many frames, and give no new inputs or shots
  for them.
- Ctrl-C in `link.run` loses the packet list of that call for you; the link itself loses no packet.
- A guest that exits ends the link: `stopped_by` is `"guest_exited"`. Packets of that last step are in `packets` with a
  frame above `frames`.
- A copy that crashes, hangs or fails ends the link too. You get the usual error, and its text starts with "copy 1
  (folder), step from frame 121: ". The other copies stay open.
- A closed copy also ends the link. A later `run` raises `StateError`, "the link has ended (...): close it; a new one
  needs apps with wireless closed", or "copy 1 (folder) is closed: the link has ended".
- A copy may send 512 packets or 1 MiB in one frame, and 8 MiB in one step. Over that, you get `HostError`, for example
  "wireless: copy 0 sent more than 512 packets or 1 MiB in frame 7", and the link ends. Packets are never dropped
  silently.

**What a pass proves.** It proves your app's logic. It says nothing about radio, range or timing on a console: an
emulator run is not a hardware pass. Also know this:

- Pull packets until the queue is empty. One signal can stand for several packets.
- The network password is not checked.
- Joining a full network ends only in a time limit.
- Spectators cannot be thrown out, and the call that changes a network's attributes does nothing.
- You cannot scan while connected.
- A broadcast send always reports success, and success never means "arrived".
- A send to a node that left fails with `C90113FA`. In the short gap before the host has seen the leave, it still returns
  0 and the packet goes nowhere. What a console returns here is unknown.
- The receive queue has no limit.
- A host that only closes the service, without destroying its network, tells nobody.
- How a client learns that the host left follows libctru's documentation. It is not checked on a console.
- All of this was tried with one app, our test app.

No internet socket is opened for it: packets move between the copies through your Python process. An app that uses
internet sockets itself still opens real ones.

There is no command line, live session or `Pool` form yet. If two scripts open their copies one by one, both can end up
waiting for a slot. `Wireless.open` cannot: it takes all its slots at once, or none.

## 12h. Callbacks

New in 1.7.0. A callback is your function, called while `run` or `run_until` goes on. It runs in your thread,
between two frames, never inside one. Each call below returns a `Hook`: `remove()` takes it away, and it is a context
manager.

| Call | Your function gets | When it is looked at |
|---|---|---|
| `emu.on_frame(fn, *, every=1)` | the frame count since boot | at every `every`th frame (counted from boot) |
| `emu.on_stop(fn)` | the `RunResult` | after a run that did not end on its frame count (also before a `GuestError`) |
| `emu.on_log(fn, *, every=30)` | one line of `host.log` (`str`) | every `every` frames and when the run ends |
| `emu.on_save_written(fn, *, every=30)` | an SD file's name, relative, with `/` | every `every` frames and when the run ends |

`every` is 1 to 100000. A function that calls `emu.stop_run()` ends the run at that point, with
`stopped_by == "callback"`. If the run ended for another reason at the same frame (a guest exit, say), that reason
stands. `stop_run()` outside a callback, or in `on_stop`, is a `StateError`.

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/hooks") as emu:
    saved = []

    def check_log(line):
        if line.startswith("[error]"):
            emu.stop_run()

    def tap_a(frame):
        if frame % 120 == 0:
            emu.press("A")
        else:
            emu.release("A")

    emu.on_log(check_log)
    emu.on_save_written(saved.append)
    emu.on_stop(lambda result: print("stopped:", result.stopped_by))
    with emu.on_frame(tap_a, every=60):
        result = emu.run(600)
    print(result.stopped_by, result.frames, saved)
```

- `on_log` gives whole lines added since you registered it, without the host's own `batch frames=` and
  `audio capture to` and `state save` lines, and without the lines a load writes (`load_state`, `load_raw_state`,
  `back()` and its replay), your own loads and saves included. The app's own debug prints appear only with `LAZ_LOG_LEVEL=debug`, set before the
  boot.
- `on_save_written` reports a file that is new or has another size or time. What your script writes between runs is not
  reported, deleted files are not reported, and links are not followed. A file the app is still writing may be
  reported more than once.
- A callback may read and write memory, press keys, take shots and save a state. New keys count from the next frame,
  and a later `inputs=` item of the run still wins. A save that runs extra frames (`SaveInfo.k`) shifts the frame
  numbers of the rest of the run.
- A callback may not call `run`, `run_until`, `run_frame`, `step`, `load_state`, `load_raw_state`, `reset`,
  `nfc_wait_searching`, `record` or `Recording.stop`: each is a `StateError`. `close()` is allowed: the run ends with
  `stopped_by == "closed"`, you get its result, and then the emulator closes.
- If a callback raises, the exception leaves `run()`. The frames stay run, and that run's `RunResult` is lost.
  Ctrl-C leaves `run()` the same way; only `close()` is useful after it.
- `step()` calls no callbacks. `on_frame` is not called for a frame a debug stop left open, or for the frame of a
  guest exit.
- While a hook, freeze or recording is there, `run` is sent to the emulator in parts, and `host.log` gets one
  `batch frames=` line for each part. A watch list too big for one run may be accepted when the run is in parts. Such a
  copy cannot join a `Wireless` link, and a copy in a link cannot take one.

## 12i. Freeze and keys

New in 1.7.0. `press` and `release` change the held buttons one at a time:

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/keys", elf="app.elf") as emu:
    emu.press("A+B")               # held together with what was held
    emu.run(10)
    emu.release("A")               # B is still held
    print(emu.keys)                # the Buttons held now
    emu.release()                  # all buttons; touch, pads and motion stay

    with emu.freeze("g_lives", 3, size=4):
        emu.run(300)               # g_lives is 3 at the start of every frame
    emu.freeze("g_timer", b"\x10\x00")
    emu.run(60)
    emu.unfreeze("g_timer")        # or emu.unfreeze() for everything
```

Key names, in any case: `A B X Y L R ZL ZR START SELECT UP DOWN LEFT RIGHT`, and `HOME` with `home=True`. `press` and
`release` also take `Buttons` values. They act from the next frame, like `set_input`. Spaces around `+` are fine
(`"A + B"`).

`freeze(target, value, *, size=4)` keeps a value in guest memory (our core only, as `memory`). `target` is an address
or a symbol name, as for `memory`. `value` is an `int` of `size` bytes (1, 2, 4 or 8; signed or unsigned) or `bytes`,
written as they are. It returns a `Hook`; `unfreeze(target)` or `unfreeze()` also ends it. A second freeze of the same
address replaces the first.

- Freeze works **per frame**, not per instruction. The value is written when you call it and before every frame. Within
  a frame the app can change it and read its own change; after a run, memory shows what the app wrote last.
- On code, a freeze takes effect at once with core lazpy.4 and later (section 12a; from 1.8.0). The host
  drops the translated code at every write, so such a run is slower. With an older core it may do nothing.
- A freeze writes as `memory.write` does. A freeze on code is not tested on the real core.
- An unmapped address raises `GuestMemoryError` at the call. If it is unmapped later (after a `reset`), the write
  waits until it is mapped again. Freezes stay through `load_state` and `reset`.
- While a debug stop has a frame open, nothing is written. Our write does not trip a watchpoint.
- A run with a freeze is sent one frame at a time, so it is slower and `host.log` gets a line per frame.

## 12j. Recording

New in 1.7.0. `record` writes a film of the screens, with sound, from the call until `stop()` or the end of the
`with` block. Only frames that `run` and `run_until` run are filmed.

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/film") as emu:
    with emu.record("clip.png") as recording:        # an animated PNG and clip.wav
        emu.run(120)
    print(recording.path, recording.audio_path, recording.frames)

    film = emu.record("clip.mp4", screens="top", every=2)   # needs your ffmpeg
    emu.run(120)
    film.stop()
```

`record(path, *, screens="both", every=1, audio=True, ffmpeg=None, timeout=30.0)`:

- `path` ends in `.mp4`, `.mkv`, `.mov` or `.webm`, which need **your own ffmpeg** (none is shipped), or in `.png`,
  which needs nothing. ffmpeg is taken from `ffmpeg=`, else `LAZ_FFMPEG`, else `PATH`; a name without a folder
  (`ffmpeg="ffmpeg"`) is looked up on `PATH`. With none, `HostError`.
- A `.png` is an animated PNG, with the sound in `<name>.wav` beside it (`Recording.audio_path`). An older file of that
  name is replaced. A long animated PNG is big.
- `screens`: `"both"` (400x480, the bottom screen centred), `"top"` (400x240) or `"bottom"` (320x240). Left eye only.
- `every=N` keeps one picture for every N frames; the film still plays at the console's speed.
- Sound stays in step with the picture. With `every` above 1 a short silence may be placed up to `every` frames early or
  late; the length stays right. The sound of one `run` is held in memory until it ends (about 470 MB for an hour of
  guest time), so film long scenes in several runs. Where the app's sound is off, and for frames that ran outside `run` (`step()`,
  a save's extra frames), the recording has silence.
- No picture is dropped. A slow encoder makes the run wait; `.webm` is slow.
- `recording.frames` counts the pictures added. In a `.png`, equal pictures in a row are stored once and shown longer.
- An ffmpeg that dies, takes no picture for `timeout` seconds, or stops writing while it finishes raises `HostError`,
  and so does a full disk; `stop()` then says it once more. The unfinished files are removed, and an older file of that
  name stays.
- If only the last rename fails (the old film is open in a player), the finished film is kept as `<name>.lazpy-*` and
  the error names it. The `.wav` takes its name before the `.png`.
- A `citra_resolution_factor` other than 1 without `stereo=True` is refused (`ArgumentError`).
- `close()`, a guest exit or a crash of the emulator finishes the file with the frames so far; if that fails, you get a
  `RuntimeWarning`, and `stop()` raises. With no frame recorded, no file is written.
- A killed script can leave temporary files (`<name>.lazpy-*`) beside the target.
- One recording at a time. It takes new raw pictures, so arrays you still hold from `screens()` change.
- To see whether the motion in a film is even, use `smooth` (section 12z).

## 12k. Disassembly and the call stack

New in 1.7.0.

```python
with Emulator("app.3dsx", "runs/stack", elf="app.elf") as emu:
    emu.breakpoints.add("draw_menu")
    emu.run(600)                             # stops when draw_menu is called
    for ins in emu.disasm(count=4):          # from the pc of the stopped thread
        print(hex(ins.addr), ins.text)       # 0x101a58 bl 0x11121c <svcSleepThread>
    for frame in emu.backtrace():            # innermost first
        print(frame.function, frame.file, frame.line, frame.how, frame.guessed)
```

`disasm(target=None, count=10, *, thumb=None)` reads the guest's memory, so patched code shows as patched. It needs
`pip install libazahar-py[disasm]` (capstone). With an ELF, ARM, Thumb and literal data are told apart by the ELF's marks,
and branch and literal targets are named. The list is shorter than `count` where mapped memory ends.

`backtrace(tid=None, *, limit=64)` works at any time for a named thread; `tid=None` means the thread `regs()` reads. After
a run that ended on its frame count there may be no current thread: then give a tid from `emu.threads()` (`disasm()`
without a target then needs an address). Where there is one, it can be a library's thread instead of the app's main
one, so give the tid when you want a certain thread. `how` says how each frame was found: `"pc"`, `"cfi"` (the ELF's unwind rules),
`"prologue"` (the function's own code, for functions without rules), `"lr"`, `"scan"` (no ELF).
- `guessed=True`: the reader is not sure of that frame, and every frame after it is guessed too. The list ends early
  instead of showing a frame the reader cannot support.
- Without an ELF every frame after the first is guessed, has no name, and may be an old return address left on the stack.
  A caller that is still only in lr is not found.
- `file` is the path the compiler wrote into the ELF: it can hold a folder name of the machine that built the app.
- The ELF must be the one of this build: where the code at any frame differs from it, every frame is marked guessed.
- Unwind rules of CIE versions 3 and 4 (clang, Rust) are not read; the function's first instructions are used instead.
- A function that ended by jumping to another one (a tail call) is not on the stack: its caller is shown instead.

## 12l. GDB

New in 1.7.0.

```python
with Emulator("app.3dsx", "runs/gdb", elf="app.elf", exact_watch=True) as emu, emu.gdb_server() as server:
    print("target remote 127.0.0.1:%d" % server.port)      # type this in arm-none-eabi-gdb app.elf
    why = server.serve(wait=120)                            # blocks here until the GDB session is over
```

- It listens on 127.0.0.1 only and has no password: while it is open, any program on this computer can connect, read and
  change the guest.
- One GDB at a time; a second one is told that the server is busy. `serve(wait=seconds)` returns `"no_client"` if nobody
  came, else `"detached"`, `"killed"`, `"vanished"`, `"exited"` or `"crashed"`. It can be called again; between calls
  nobody answers.
- `on_frame` and the other callbacks run while the guest runs, so a script can press buttons while GDB is connected.
- `watch` stops at the exact instruction only with `Emulator(exact_watch=True)`; without it the stop comes a few
  instructions late.
- Ctrl-C in GDB is usually seen within about 0.3 s; the first look after a scene gets slower can take a few seconds.
  `kill` ends the session, not the emulator.
- A detach removes GDB's breakpoints and watchpoints; yours stay, and stop the guest with a plain stop. A breakpoint your
  script adds at an address GDB already holds is removed with GDB's.
- `gdb_server` goes with `rewind=Rewind(debug=True)` (section 12x) and with no other `rewind=`: a plain one is refused.
- After a Ctrl-C in your script while the guest runs, only `close()` is useful. `emu.close()` leaves the port open until
  `server.close()` (the `with` above does both).
- At most 64 breakpoints and 16 watchpoints, yours and GDB's together. With the interpreter instead of the JIT,
  breakpoints are refused.

### Going backwards in GDB

```python
with Emulator("app.3dsx", "runs/gdb", elf="app.elf", rewind=Rewind(every=120, debug=True)) as emu:
    emu.run(600)
    with emu.gdb_server() as server:
        print("target remote 127.0.0.1:%d" % server.port)
        server.serve(wait=120)
```

With `Rewind(debug=True)` the server offers `reverse-continue` (`rc`), `reverse-step` (`rs`, `reverse-stepi`,
`reverse-next`) and `reverse-finish`; on any other emulator GDB says "Target remote does not support this command."
Tested with `arm-none-eabi-gdb` and the test app. LLDB sends the same two packets and has `process continue --reverse`:
**not tested**, and no reverse step was found for it.

- `reverse-continue` goes back to the last hit of GDB's breakpoints and watchpoints and of your script's. With none, or
  none hit, GDB prints "No more reverse-execution history." and stands at the oldest kept point.
- **After a crash** `continue` stops with `SIGSEGV`, and `reverse-continue` and `reverse-step` work from there: set a
  watch on the bad pointer and `reverse-continue` to the line that wrote it. `continue` crashes again.
- Only the thread the guest stopped in can step backwards; for another one GDB shows "backwards: only thread N ...".
- A question that cannot be answered (the replay went another way, no kept history) is shown as a line that starts with
  "backwards:", and the session goes on.
  A refused `reverse-step` that did not move the guest ends like the start of the log, so GDB stops asking. Ctrl-C
  during a backwards command ends it with `SIGINT`.
- A function the compiler inlined has no frame of its own: `reverse-next` may stop inside its caller, before the call.
- **`reverse-step` is slow.** GDB asks for one instruction at a time, and one source line is many: on the large scene of
  section 12x the first takes about 3 s and each next one about 0.5 s, so 30 take 17 to 18 s. Use `reverse-continue` to a
  breakpoint or watch to go far.

## 12m. Patches, replaced files, `.cia` and save data

New in 1.7.0.

```python
from libazahar import Emulator

with Emulator("app.cxi", "runs/patched", patch="fix.bps", mods="overrides") as emu:
    emu.run(60)
    print(emu.save_dir)            # where the app's save data lies
```

**`patch=`** applies the patch to a copy. Use it on an app you built or are allowed to change. It is one IPS or BPS file,
known by its first bytes, for an app file of any kind. A BPS file knows which file it was made for, and another one is
refused. An IPS file does not: it is applied to whatever you name, so prefer BPS.

**`mods=`** is a folder of replaced files, for an app you built or may change; `.cxi` or `.cia` only:

| Name in the folder | Effect |
|---|---|
| `romfs/<path>` | replaces or adds that file of the app's RomFS; an app without a RomFS gets one |
| `code.bin` | replaces the program code (uncompressed, exactly as long as the app's own) |
| `code.ips`, `code.bps` | patches the uncompressed code (offset = address minus 0x100000); the length must stay |

At most one of the three code names; each may also lie under `exefs/`. Hidden files are skipped, and so are `Thumbs.db`
and `desktop.ini`. Any other name, a link, a folder without any file and a `romfs/` name that differs from the app's only
in upper and lower case are an `ArgumentError`. With both arguments the patch goes first.

**`.cia`**: an unencrypted homebrew `.cia` boots from its first program; the others are not read. Nothing is put on the
emulated console. The program is the same as in the `.cxi` it was packed from, so both share saved states.

- **Your file is only read.** What boots is `<workdir>/libazahar-boot/<name>`, made only for a `.cia`, `patch=` or
  `mods=`, and made again at each boot. `emu.app` and `emu.title` stay those of the file you named. Such a copy is for this
  tool only: its checksums are not renewed, and a console would not take it.
- **The boot folder.** Use one open emulator per workdir when a copy boots: a second start replaces the file the first one
  resets from. The copy stays after `close()`, also when the next boot needs none. No input (app, patch, replaced file) may
  lie in `libazahar-boot/`. The files beside your app (`app.cxi.romfs` and so on) are not used once a copy boots, and the
  same names beside the copy are refused. While a copy is made, `<workdir>/libazahar-romfs/` is this tool's own: it is
  removed before and after, also the one a killed start left.
- **Encrypted files** are refused with `BootError`: "`<file>` is encrypted. libazahar runs unencrypted homebrew only."
  The `info` command is the exception: for an encrypted `.cia` it prints the ids and no names.
- **Saved states** belong to the bytes that booted: a state made with a patch or replaced files loads only with the same
  ones (section 10); with other ones the error says "state is for another app" and names the copy in `libazahar-boot/`, so
  give the same `patch=` and `mods=`. Files the core itself adds are not seen by that check: `sys/Azahar/load/mods/<ID>/` in the workdir and
  `luma/titles/<ID>/` on the SD card are refused together with `patch=` or `mods=`, but without them they work as before,
  and so do `app.cxi.romfs`, `app.cxi.exefs`, `app.cxi.exheader` and `app.cxi.exefsdir/` beside your app.
- **`save_dir`** is where your app's save data lies on the emulated SD card. It may not exist before the app makes its
  save. It is None for a `.3dsx` or `.elf`, which have no title id: their files are on `emu.sd`.
- **With an `.elf`**, `patch=` and no `elf=`, the symbols are those of the patched copy.
- An app file or a patch over 1 GiB is refused when a patch has to be applied. Patching happens in memory and takes about
  2.5 times the size of the result: some 2.5 GiB at the limit.
- The command line and live sessions take a `.cia` too, but have no flags for `patch=` and `mods=` yet. The C program
  `azhost run` takes no `.cia`.

## 12n. Rewind

New in 1.7.0. `Emulator(rewind=Rewind())` lets a script go back to an earlier frame. While it runs, a file state
with the SD folder (a "point") is saved every so many frames and every input and poke is noted; `back(n)` loads the
newest point before the wanted frame and repeats what was noted. On the real core, on a Mac and on a Windows PC, with
our test apps: going back and running again gave the same pictures, app log and memory, camera pictures and an NFC tag
were repeated, and sound and picture stayed in step while points were saved.

```python
from libazahar import Emulator, Rewind

with Emulator("app.3dsx", "runs/back", rewind=Rewind(every=120)) as emu:
    emu.run(600)
    print(emu.rewind_range)        # (oldest frame back() reaches, 600)
    emu.back(60)                   # returns 540: frame 540 has just ended
```

| Call | What it does |
|---|---|
| `Rewind(every=600, keep=20, max_mb=1024)` | a point every `every` frames (10 to 100000), at most `keep` points (1 to 1000) and `max_mb` MiB (1 to 1000000) |
| `emu.back(n)` | goes back `n` frames and returns the frame it is on now; pokes made after it are undone, and the inputs held there are held. What came after is forgotten: there is no way forward |
| `emu.rewind_range` | `(oldest frame back() reaches, frame_total)`; both are `frame_total` when there is nothing to go back to |
| `emu.recorded_inputs()` | the inputs after the oldest reachable frame of the newest unbroken stretch, for `run(inputs=...)` |
| `emu.recorded_from` | the frame the list's first entry belongs to (None when the list is empty): go back to the frame before it, then run the list. After a break it is not `rewind_range[0] + 1` |

- **What is repeated** at its frame: buttons, touch, pads, accelerometer, `exact_inputs=`, memory writes (also a freeze's),
  `set_camera`, `nfc_place`, `nfc_remove` and a run's `camera=` and `nfc=`. `recorded_inputs()` holds only buttons,
  touch, pads and motion: not pokes, pictures or tags, and for exact gyro pass `exact_inputs=` again.
- **System controls** (sections 12o, 12p, 14a) are repeated at their frames too: the lid, the battery, POWER, the slider,
  steps, the voice mask, `gpu.watch()` and cheat switches. Changes made after the frame you go back to are undone, and
  `emu.slider` and `emu.voices.muted` follow. Once `back()` has gone back past your first `set_battery`, the three
  battery fields count as set by you: a later load keeps them and does not take the state's.
  Tested on the real core (on a Mac and a Windows PC, with the test app): `back()` undoes a `set_battery`, `set_slider` and `set_steps`
  made after the frame. Not tested there: controls repeated forward, the lid, POWER, the voice mask, `gpu.watch()`, cheat
  switches, `emu.slider` and `voices.muted` following, the battery fields staying yours.
- **Breaks.** After `set_reg`, `step`, `reset`, a change while a frame is open, an exception in a run, a
  guest crash, a save that ran extra frames, or SD files you changed between runs, the frames between the change and
  the next point cannot be reached; older points stay. SD files changed inside a callback are not noticed.
  `load_state` and `load_raw_state` of your own delete every point (a refused load deletes nothing). An empty folder or a
  link that you add to or remove from the SD card between runs is no break, and a replay runs without the change.
- **Refused:** `mic=` with `rewind=` (a replay would hear other sound); `back()` in a callback; `Wireless.open` with
  `rewind=`, and joining a link; `gdb_server` on an emulator with a `rewind=` without `debug=True` (section 12l).
- With `keep=1` nothing can be reached right after a point is saved. A freeze made after the frame you go back to goes
  on after `back()`; only its earlier writes are undone.
- **What may differ.** The gyroscope without `exact_inputs=True` is scaled by the host's frame time (section 6b), so a
  replay gives the guest other values. Random bytes from the process and SSL services are not fixed (section 10a).
  Cheats may act some frames earlier or later after a load. To check a replay yourself, note
  `screens()` (copy the arrays) and a memory read, call `back`, run the same frames and compare.
- **What is not taken back.** NAND files (system saves, shared data) are in no state and keep their later content. On
  Windows an SD file with more than one hard link is copied as a link, so a later write changes the point too.
  With `sd_links=` files, `rewind=` is refused on Windows (section 10).
  `back()` removes SD files your script put there since the point. The replay is not filmed and calls no callbacks; a
  recording goes on and shows the jump.
- **Cost** with the small test app and `every=600`, on a Mac with some other load: 0.4 to 0.5 s and 0.25 to 0.37 MB a point, about 700
  frames a second instead of 2700, and 1.2 s to go back 300 frames. Loaded PC and a large app: `docs/research/phase-19-measurements.md`.
  The defaults `every=600, keep=20` are a first choice.
- **Lighter points (core lazpy.8).** A state is written into one buffer that starts at about the size of the last one
  and is packed in one piece, with two copies less than before. There is nothing to switch on, and the file format is
  Azahar's own. Saving a state is faster. On one quiet Windows PC, with development builds of the core, saving a state
  to a file took 0.32 s instead of 0.65 s in a large 3D scene, and 0.21 s instead of 0.47 s in this project's 3D test
  app. The state files were 9 % and 7 % larger. Loading changed little: 0.73 s instead of 0.81 s in the large scene,
  no clear difference in the test app. Copying the SD folder, which is part of every rewind point, is unchanged. Not
  measured on a Mac or with the released files.
- **Disk.** Points are in `<workdir>/rewind`, each with a copy of the SD folder. While one is saved the disk holds one
  more than the limits say, and the newest point stays even when it is larger than `max_mb` alone. `close()` deletes
  them; a killed script leaves them, and the next emulator with `rewind=` in that workdir deletes them.
- **A point that cannot be saved** (a full disk, say) gives a `RuntimeWarning` and the run goes on; the next try is
  `every // 10` frames later. A save that takes over 2 s warns once: put the workdir on an SSD, or raise `every`.
- **Errors of `back()`** are `StateError`s: the frame cannot be reached (the text names the reachable ones); there is
  not enough free space for the point's SD folder (nothing changed); the point is refused (it was not loaded); the
  replay ended early (the text names the frame the guest is on now). After any error of `back()`, look at `closed` and
  `frame_total`: when the frame count moved, that is where you are. `HostTimeout` and `HostCrashed` come as in any call.
  If a load fails after the SD folder was emptied, the emulator is closed and the SD folder is incomplete: the point
  files are **kept** in `<workdir>/rewind`. Copy the named point (with its `.sd` and `.meta`) out before the next boot
  with `rewind=` in that workdir; `Emulator(state=...)` can boot it.
- **`Rewind(debug=True)`** (section 12x) keeps the whole history and checks every replay. A plain `Rewind()` checks
  nothing: with `times=cpu` a replay there may differ by cycles.

## 12o. System controls

New in 1.8.0. These calls need core lazpy.6; an older core raises `NeedsLazpyCore`
("`azh_<call> needs core lazpy.6`"). They change what the app is told. Only a real console proves what a closed lid or
POWER does.

Tested on a Mac and one Windows PC with this project's own test apps; on Linux only in this project's own tests on GitHub's machine (software Vulkan); no real 3DS.

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/sys") as emu:
    emu.run(120)
    emu.set_battery(2, charging=False, adapter=False)
    emu.set_slider(0.5)
    emu.set_steps(1200, per_hour=300)
    emu.close_lid()
    emu.run(60)                    # frames go on while the app sleeps
    emu.open_lid()
    emu.run(60)
    print(emu.lid, emu.battery, emu.slider, emu.cycles)
```

| Call | What it does |
|---|---|
| `emu.close_lid()`, `emu.open_lid()`, `emu.lid` | close or open the lid; a second close or open does nothing. `lid` is `"open"` or `"closed"` |
| `emu.set_battery(level=None, *, charging=None, adapter=None)`, `emu.battery` | `level` 0 to 5, the other two True or False; None leaves that one. `battery` is a `Battery(level, charging, adapter)`. At the start: 5, charging, adapter in |
| `emu.press_power()` | one press of POWER |
| `emu.set_slider(value)`, `emu.slider` | the 3D slider, 0.0 to 1.0, kept in whole percents; None goes back to the core option's value. `slider` is what you set here, None when not set; it is not read from the core |
| `emu.set_steps(total, *, per_hour=0)` | the step counter: `total` 0 to 2147483647, `per_hour` (the steps of each past hour) 0 to 65535; None or -1 leaves that one to the core |
| `emu.cycles` | the guest's CPU cycles so far; 268,111,856 are one second |
| `emu.busy` | four counts, one per CPU core: the ticks in which that core ran code and did not wait (268,111,856 are one second). A load starts them again, so take differences after it. Needs core lazpy.9 (section 22) |

A value outside its range is an `ArgumentError`. The changes (`close_lid` to `set_steps`) raise `StateError` in a
Wireless link and inside a callback. All of them raise `HostError` after `close()`.

While a debug stop has a frame open (`RunResult.frame_open`), these changes, the voice mask and `gpu.watch()`
(section 12p) and the cheat switches (section 14a) raise `StateError` ("`a frame is open: run on first`") and change
nothing: call `run` once, then change it. Reading a value works. Tested on a stand-in core only.

Not tested on the real core, of the table above: a second close or open, None leaving a value, the slider's None and
rounding, `per_hour`, `emu.battery` and `emu.slider` read back, and the errors.

**Sleep.**

- A closed lid asks the app to sleep; a libctru app gets `APTHOOK_ONSLEEP`, and `APTHOOK_ONWAKEUP`
  when the lid opens. An app that does not use libctru was not tried.
- **Frames go on while the app sleeps**, because only the app waits. What a console does then was not compared.
- An app that refuses sleep (`aptSetSleepAllowed(false)`) stays awake. When it allows sleep again with the lid still
  closed, it is asked again.
- A HOME press waits while the lid is closed, or while a wake-up or POWER message is unread. It waits only while the
  button is still held: released before then, it is lost. Not tested on the real core.
- The lid and a waiting message are in save states. After `reset()` the lid is open and nothing waits. Tested on the real
  core: the closed lid in a state and the open lid after `reset()`, not the waiting message.
- A state saved after the lid opens and before the app reads the wake-up loses a POWER press that was still waiting. Not
  tested on the real core.
- A state saved while the app sleeps and loaded on lazpy.5 cannot be woken (lazpy.5 has no lid call). Not tested.

**POWER.** `press_power()` raises `StateError` when the lid is closed ("`the lid is closed`"), when a message to the app
is still unread, or before the app has started its applet service (`aptInit`). Without `home=True` the app is ordered to
close. With `home=True` it first gets the POWER button notice and, once it has read it and no real HOME Menu is there,
the order to close. `aptMainLoop()` then returns false; when the app ends, the run stops with `guest_exited` and the
emulator is closed (section 7).

Tested on the real core (both ways of `home`, with a libctru test app): the app ends and the run stops with
`guest_exited`. Not tested there: the three `StateError`s, the notice coming before the order, and that the emulator is
closed afterwards.

**After a load or a reset.**

| What | After `load_state`, `load_raw_state` or `reset()` |
|---|---|
| lid, a waiting message | the state's; after `reset()` open, with none |
| battery fields, slider, steps, voice mask, cheat switches, `gpu.watch()` | what you set, sent again; what you never set is left to the state or the core |
| a POWER press | not sent again |

Tested on the real core: battery, slider and steps sent again after `load_raw_state` and `reset()`, the lid open after
`reset()`, and, when the battery was never set, the state's battery and closed lid at a boot from a state. Not tested
there: `load_state`, the voice mask, cheat switches and `gpu.watch()` sent again, a POWER press, a waiting message.

## 12p. Voices, textures, GPU memory

New in 1.8.0, core lazpy.6. `emu.voices` and `emu.gpu` raise `StateError` in a Wireless link; they may be
used inside a callback. `voices`, `gpu` and `cheats` objects kept from before a Wireless link refuse inside the link too
(`StateError`, "`this copy is in a Wireless group: use link.run, or link.close() first`"; not tested on the real core).

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/look") as emu:
    emu.gpu.watch()                          # before the frames you want listed
    emu.run(120)
    emu.voices.solo(0)                       # every voice but 0 is muted
    emu.run(30)
    for number, voice in enumerate(emu.voices.table()):
        if voice.enabled:
            print(number, voice.format, voice.rate, hex(voice.buffer_address))
    for tex in emu.gpu.textures():
        print(tex.format, tex.width, tex.height, hex(tex.address))
    first = emu.gpu.read(0x18000000, 64)     # the first 64 bytes of VRAM, as they are now
    emu.voices.unmute()
```

**Voices**, ids 0 to 23.

Tested on the real core (on a Mac and a Windows PC, a test app with two voices): a muted voice leaves the mix and the other stays; after
`unmute` the samples are those of a run never muted; `table()` shows two enabled voices. Not tested there: `solo`,
`muted`, the effect sends, the other `Voice` fields, very short sounds, the zeros after a load, and the error without the
high-level engine.

- `mute(*ids)` and `unmute(*ids)` (none named: all), `solo(voice)`, `muted` (a mask, bit n is voice n: what this object
  last set). A muted voice stays out of the mix and of the effect sends, so what an app reads back from those changes
  too. Its position and volume ramp run on as if it were heard.
- `table()` returns 24 `Voice`s in id order, as they were at the end of the last audio frame: `enabled`, `sync_count`,
  `format` (0 PCM8, 1 PCM16, 2 ADPCM), `mono_or_stereo`, `looping`, `gains` (3 mixes of 4), `rate`, `interpolation`,
  `sample_number`, `buffer_address` (physical), `buffer_length`, `buffer_id`, `queue_length`, `adpcm_coeffs`,
  `adpcm_yn1`, `adpcm_yn2`, `last_buffer_id`.
- A sound that starts and ends inside one audio frame shows as off; only `last_buffer_id` tells.
- `adpcm_yn1`, `adpcm_yn2` and `last_buffer_id` read 0 after a load until the voice decodes again. The ADPCM start values
  of a buffer are not kept: a reader of your own starts from 0 and takes the scale from the data's first byte.
- Voices need the high-level sound engine; without it the calls raise `StateError`.

**Textures and targets.**

Tested on the real core (on a Mac and a Windows PC, with the test app): the same list in two frames of one scene, the six faces of a
cube (8x8 `RGBA8`), depth targets (`D16`) and the top screen's viewport. The test reads the list that `textures()` and
`targets()` are cut from, not those two calls. Not tested there: `watch(False)`, a frame that drew nothing, the empty
list after a load or reset, and the `StateError`s.

- `gpu.watch()` must be switched on; `watch(False)` stops it. `textures()` and `targets()` give what the draws of the
  frame just run used, in the order of first use. A frame that drew nothing leaves the list of the frame before it.
- After a load or a reset the list is empty until a frame runs. At most 1024 entries are kept for a frame; the rest are
  not listed.
- Without `watch()` both raise `StateError` ("`textures are not watched`"); with the software renderer `watch()` raises
  `StateError`.
- A `Texture` has `kind` (0 2D, 1 cube face, 2 shadow), `face` (1 to 6 for +X -X +Y -Y +Z -Z, else 0), `address`
  (physical), `width`, `height`, `format` (a name such as `"RGBA8"` or `"ETC1"`, or `"0x.."`), `levels`, `stride`
  (pixels), `uses`, `flipped` and `viewport`. A `Target` has the same fields (`kind` 3 colour, 4 depth; depth formats
  `"D16"`, `"D24"`, `"D24S8"`); its `viewport` `(left, bottom, width, height)` is the last draw's.
- Shadow textures and a list past 1024 entries were not tried.

**Physical memory.** `gpu.read(address, size)` returns `size` bytes (1 to 256 MiB) at a physical address, as memory is
**now**, not as it was at a draw; the GPU's copy is written back first. It needs no `watch()`. A range that is not inside
one memory region is an `ArgumentError`. It works only between frames: while a debug stop has a frame open it raises
`StateError` ("`a frame is open: run on first`"). Texel layouts: `docs/research/option-and-texture-facts.md`.

Pictures of the lists and sound per voice are in sections 12q to 12t.

Of physical memory, tested on the real core: the texels of those faces, the last byte of VRAM, and `ArgumentError` for a
range past it. Not tested there: long reads, the GPU's copy being written back, a read without `watch()`, a frame open.

## 12q. Texture viewer

New in 1.8.0, core lazpy.6. Writes one PNG with the textures your app's last frame used, so you can see
what reached the GPU. **The pictures belong to the app's author. Save them from your own app.** Tested on the
real core (on a Mac and a Windows PC, with the test app): 14 formats equal Azahar's own dump. Cube and shadow textures: made-up data only.

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/look") as emu:
    emu.gpu.watch()                              # before the frames you want listed
    emu.run(60)
    sheet = emu.gpu.save_textures("textures.png")
    for number, row, box in sheet.drawn:
        print(number, row.format, row.width, row.height, box)
    for row, reason in sheet.skipped:
        print(hex(row.address), reason)
    emu.gpu.picture(emu.gpu.targets()[0]).save("target.png")      # one texture or target on its own
```

In a live session: `python -m libazahar live set NAME textures=on`, then `do NAME "wait 1"`, then
`live textures NAME [FILE]` (section 2b).

- `save_textures(path, *, limit=256, alpha=False)` draws the textures of the list of section 12p; targets are left out.
  It returns a `Sheet`: `path`, `drawn` (`(number, row, (x, y, width, height))`), `skipped` (`(row, reason)`) and
  `dropped` (uses the list had no room for). `alpha=True` keeps the transparency, else every texture is drawn opaque.
- A label reads `#N WxH FORMAT ADDRESS xUSES`: N counts the textures of the list from 0, ADDRESS is physical and USES is
  how many draws used it. A cube face adds its face (`+X` to `-Z`); a picture shrunk to fit adds `1/2`, `1/4` or `1/8`
  (a side over 512 pixels is shrunk).
- `picture(row)` returns a `Picture` (`width`, `height`, `rgba`, `save(path)`) and keeps the alpha. A target 240 wide is
  turned upright. Shadow textures and depth targets are shown grey.
- A `skipped` reason is `over the limit` (`limit` textures are drawn), `over the texel budget` (4,194,304 texels per
  sheet, not settable; smaller textures after it are still tried) or the error's own text: an unknown format, or memory
  that is not inside one region.
- Refused: without `watch()` `StateError` ("`textures are not watched`"); an empty list `StateError` ("`no texture was
  used yet: run a frame first`"); inside a frame a debug stop holds open `StateError` ("`a frame is open: run on
  first`"); a path that cannot be written `ArgumentError`; the software renderer cannot watch (`StateError`).
- The pictures show memory as it is now, not as it was at the draw, and only the first level of a mipmap.

## 12r. Depth image

New in 1.8.0, core lazpy.6. A grey picture of the depth values the last frame left, to see what is in
front of what. Tested on the real core (on a Mac and a Windows PC, with the test app); a target with 24 bits of depth
against made-up data only.

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/look") as emu:
    emu.gpu.watch()
    emu.run(60)
    depth = emu.gpu.depth_image()                # the depth target most draws used
    depth.save("depth.png")
    print(depth.width, depth.height, depth.bits, min(depth.values), max(depth.values))
```

In a live session: `python -m libazahar live depth NAME [FILE]`, after `set NAME textures=on` and a frame (section 2b).

- `depth_image(target=None, *, turn=None)` returns a `DepthImage`: `width`, `height`, `bits` (16 or 24), `values` (an
  `array('I')` of raw values, row by row, without the stencil byte) and `save(path)`. Without `target` it takes the depth
  target with the most uses, the first when equal; pass one of `gpu.targets()` to pick the other screen's. `turn=None`
  turns a target 240 wide upright.
- In the saved PNG 0 is black, and the smallest to the largest of the other values run from dark grey (64) to white:
  larger is brighter. The greys are stretched per picture, so compare `values`, not pixels, across pictures.
- Refused: no depth target in the list `StateError` ("`no depth target was used in the last frame that drew`"); a
  `target` that is not a depth target `ArgumentError`; and the refusals of section 12q for the watch and an open frame.

## 12s. Voices and stems

New in 1.8.0, core lazpy.6. Writes the next stretch of sound as `mix.wav` and one WAV per voice heard,
so you can tell which voice makes what. Tested on the real core (on a Mac and a Windows PC, a test app with two voices).

```python
from libazahar import Buttons, Emulator

with Emulator("app.3dsx", "runs/sound") as emu:
    emu.run(120)
    made = emu.voices.stems("stems", 300, inputs=[(30, Buttons.A)])
    print(made.mix, made.rate, made.frames, made.rest, made.clipped)
    for voice, path in made.files.items():
        print(voice, path)
```

In a live session: `python -m libazahar live stems NAME DIR [--frames N]` (section 2b).

- `stems(folder, frames=600, *, inputs=(), voices=None)` saves a state, then plays the same `frames` (1 to 36000) once
  with every voice and once per voice with the others muted, loading the state and giving the same `inputs` (as `run`
  takes them) each time. A voice gets a file when it was on at a frame's end or played a buffer during the mix;
  a voice that is only set up, as all are when an app switches its sound on, gets none.
  `voices=(0, 3)` limits the voice files, not the mix.
- It returns `Stems`: `folder`, `rate`, `frames`, `mix`, `files` (voice id to path), `rest` and `clipped`. `rest` is the
  largest difference between the mix and the sum of the voice files, in 16-bit sample units, over the samples where
  nothing is at the 16-bit limit; with `voices=` it includes the voices left out. `clipped` counts the samples left out.
- Afterwards, also after an error, your muted voices, the held input and the state are put back. The emulator is then
  at the start frame plus the frames the state save drains (section 10). Files the app writes on the SD stay.
- A state holds no voice filter, interpolation history or ADPCM decoder, so a file can begin with a click, and the mix can
  differ from a recording of the same stretch.
- Refused with `StateError`: inside a frame a debug stop holds open; inside a callback; in a Wireless link; with `mic=`;
  while a recording, rewind, hook (`on_frame` and the like) or GDB server is attached (a freeze may stay); while
  breakpoints or watchpoints are set; without the high-level sound engine. `ArgumentError`: `frames` or a voice id out of
  range, or a `folder` that already holds a `mix.wav`. A core without voices raises `NeedsLazpyCore`, and a closed
  emulator `HostError`.
- `HostError` when a file cannot be written and `GuestError` when the app fails or exits in a pass; the files already
  finished stay (a WAV or PNG is written whole or not at all; a symlink of that name is replaced, not followed), and after an exit the emulator is closed.

## 12t. Azahar's texture dump and custom textures

Azahar itself can save each texture it decodes as a PNG and draw your own PNG in its place; both are core options, off
by default. Tested on the real core (on a Mac and a Windows PC, with the test app): the dump of 14 textures, and one of
them replaced. The rest of this section is read from Azahar's code. The pictures belong to the app's author: save them
from your own app.

```python
from libazahar import Emulator

# dump: PNG files appear under runs/dump/sys/Azahar/dump/textures/<title id>/
with Emulator("app.3dsx", "runs/dump", options={"citra_dump_textures": "enabled"}) as emu:
    emu.run(120)

# custom: put pack.json and your PNG files in runs/own/sys/Azahar/load/textures/<title id>/ before this boot
with Emulator("app.3dsx", "runs/own", options={"citra_custom_textures": "enabled"}) as emu:
    emu.run(120)
    emu.shot("own")
```

There is no live command and no `run` flag for these options; they are `options=` at boot.

- `<title id>` is the folder Azahar names for the app; look in the dump folder for it.
- A dumped file is named `tex1_{W}x{H}_{hash}_{format id}_mip{level}.png`, with the first row of memory on top. There is
  one file per content, so two textures with the same bytes give one. Only sizes that are powers of two are dumped. A
  second thread writes the files, so one may appear a moment late.
- A custom texture is a PNG in the load folder under the name the dump gave. You write `pack.json` there yourself, with
  all three keys: `{"options": {"skip_mipmap": true, "flip_png_files": true, "use_new_hash": true}}`. Without it Azahar
  uses its old hash and the dumped names do not match.
- `options=` raises `ArgumentError` for a pair that is not one `key=value` line (section 14). Nothing else is checked by
  this package: a file Azahar does not match or cannot read leaves the app's own texture.

## 12u. The call log

New in 1.9.0, core lazpy.7. What did the app ask the system for, what did it get back, and what is it still waiting for?

**The log hides nothing, and there is no option to hide anything.** It shows what the app and the system exchange: the
profile's user name and friend key, the console's number, content seeds, step counts, title numbers and file paths. They
are real only if your emulator holds real console data. The contents of buffers, such as file contents and text typed on
the keyboard, are not copied: a row has the first 8 words of the request and of the answer. The log is in `calls.ring`
and `calls.txt` in the work folder (one pair per job folder of a pool), in a live session's folder and its `_ended/`
copy, and in what `live calls` prints. **A log you share can hold a name or a friend code.** Read it before you post it,
and keep the work folder out of git.

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/calls", calls=True) as emu:   # or emu.calls.watch() later
    emu.run(600)
    for call in emu.calls.last(20):
        print(call)
    print(emu.calls.waiting())
```

```
frame 598  thread 12  fs:USER    OpenFile             -> 0xC8804478  (not found)
frame 598  thread 12  svc 0x24   WaitSynchronization1 waiting, 2 frames
```

- `calls=True` logs service requests and system calls; `calls="services"` the service requests only (and refused ones).
  `emu.calls.watch(False)` stops it; switching it on again in the same work folder keeps the rows. Calls made before the
  log began are not in it.
- The log holds the newest 4096 rows; `last(n)` says how many older rows were lost. An app that makes thousands of system
  calls a frame fills it within a few frames: use `calls="services"`.
- `waiting()` lists the threads that wait, each with its last call, as of the last frame, state load or reset. A thread
  that already waited when the log began says that its call is not known. The table holds 64 threads.
- A state load and a reset leave a mark row and keep the older rows.
- Speed: with the log on, the test app making a system call every 0.1 ms ran about 5 % slower on one Windows PC; with
  it off no cost could be measured (2026-12-26). An app that makes more calls pays more.
- `not implemented`: Azahar has no handler for this service command or, with `calls=True`, for this system call number.
  Nothing was done, and no result is shown; to the app a service command looks like it succeeded. Ordinary apps make
  such calls too: the test app's start has `ptm:sysm ConfigureNew3DSCPU`.
- A system call that returns no result (`SleepThread`, `GetSystemTick`) says `returned, no result`.
- `calls.ring` and `calls.txt` are deleted at the next boot in that work folder.
- `python -m libazahar run APP --calls` and the live verbs are in sections 2a and 2b.
- **Not there:** the contents of buffers, and calls made before the log was on.
- **Stop at a call:** `emu.call_stops` (section 12d, core lazpy.16) takes a system call number (`add(0x24)`), a port
  name (`add("fs:USER")`) or the first word of a request (`add(word=0x080201C2)`), as the log shows them.
- **Tested** on the real core on a Mac and a Windows PC with the test app: the request and answer words, a refused call, a hang, a state
  load, a reset, `calls.txt` after a dead worker, `calls="services"`, `run --calls`, the live verbs, an unknown service
  command, two unknown system call numbers and a thread that sleeps once and then spins. **Not tested:** an app that
  restarts itself.

## 12v. The draw list

New in 1.9.0, core lazpy.7. Something is wrong on the screen: what did the frame draw, where to, and with which textures?

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/draws") as emu:
    emu.run(60)
    emu.gpu.watch(draws=True)
    emu.run(1)
    for draw in emu.gpu.draws():
        print(draw)
```

- A row has a number, a kind (`draw`, `fill`, `copy` or `texture copy`), and for a draw its vertex count and topology,
  the target's address, size and format, the textures that were switched on, the blend register and the tests, all as the
  GPU's registers were when it started. A field its kind does not use is 0, empty or None.
- `draws()` gives the last full frame. A frame that draws nothing (an app at 30 frames a second draws every second frame)
  gives an empty list: run one more frame. So does a `draws()` right after a state load.
- A frame holds 2048 rows; `.dropped` counts the rows that did not fit.
- **The load of a frame** (core lazpy.14). `watch(pixels=True)` keeps the draw list and counts the pixels of every draw
  too: `draw.pixels`, and `draw.followed` (False: its area cannot be counted, `pixels` is None). `emu.gpu.load()` gives
  the last frame's `lists`, `words` (command words read), `pixels` (None while pixels are not counted) and
  `not_followed`; `words` needs only `watch(draws=True)`. What the figures mean is in section 22. Counting pixels costs
  time on this computer; the guest's clock does not change.
- `python -m libazahar speed` counts texture changes per frame from this list (section 22).
- `watch(draws=True)` also switches the texture list on (section 12q); `watch(False)` stops both.
- Inside a frame that a debug stop holds open, `draws()` raises `StateError`. Without `watch(draws=True)` it raises
  `StateError` too.
- **Tested** on the real core on a Mac and a Windows PC with the test app, in order: 4 fills, 19 draws (14 textured quads and 2 depth
  quads among them) and 2 screen copies. **Not tested:**
  texture copies, vertices sent one by one, indexed draws on the fast path, geometry-shader draws, more
  than 2048 rows and the empty frame of a 30 frames a second app.

## 12w. Which code ran

`emu.cover` notes which functions of your app ran. A test suite keeps that in one table, and the table answers "which
tests reach the code I changed?", so that a change can be tried with those tests first. It needs our core lazpy.9 (an
older one raises `NeedsLazpyCore`), `elf=` with the app's ELF, and the fast CPU mode (the JIT). Source files are known
only for an ELF built with `-g`.

```python
with Emulator("app.3dsx", "work", elf="app.elf") as emu:
    with emu.cover.record("tests.json", "open the menu"):      # from the first frame: start-up code counts too
        emu.run(120)                      # get to the place under test
        emu.do("press A 2; wait 30")
```

- `emu.cover.start()` forgets what ran and notes what runs from then on; `stop()` ends it. `functions()` gives the
  names of the functions that ran since `start()`; a function that was already running then counts when it runs on.
  `outside()` gives the addresses of code that ran and is in no function of the ELF, as a code module loaded at run time
  would be. A state load or a reset keeps what was noted. Not in a `Wireless` link. In a `Pool` each emulator has its own
  notes.
- `save(FILE, NAME)` writes the entry of the test `NAME`; `record(FILE, NAME)` is `start()`, the block, `save()`,
  `stop()`. A block that raises writes nothing, and `save` raises `ArgumentError` when nothing at all was marked (the
  interpreter marks nothing). A `NAME` that is already in the table is replaced, so give every test, and every emulator
  of one test, its own. An entry holds the app's sha256, the functions, every source file named
  in the debug lines of those functions (so code inlined from another file counts) and the number of marks outside.
  Tests that run side by side may write one table: `FILE.lock` beside it is held while it is written.
- After every test of the suite has recorded, `libazahar.Cover.full_run("tests.json")` marks the run: the table keeps
  the list of its tests and of their source files.

A pytest suite does it with one fixture:

```python
@pytest.fixture
def emu(request, tmp_path):
    with Emulator("app.3dsx", tmp_path, elf="app.elf") as emu:
        with emu.cover.record("tests.json", request.node.nodeid):
            yield emu
```

(A test that fails after the `yield` still writes its entry, because pytest does not raise into the fixture: mark the
full run only after a run that passed.)

```
python -m libazahar reached tests.json --test NAME             # the functions that the test reached
python -m libazahar reached tests.json --function NAME         # the tests that reached the function
git diff --name-only | xargs python -m libazahar reached tests.json --files    # any exit but 0: run all
python -m libazahar reached tests.json --never app.elf         # functions of the ELF that no test reached
```

`--files` takes each test's entry whatever build of the app it was recorded with, so a rebuild does not throw the table
away. A name matches a file of the table when one is the last parts of the other; a longer stored path does not match
when the disk shows that it is another file of this checkout (asked for `a/util.c`, `lib/a/util.c` is not it). It exits
3, with the reason on standard error, when the table cannot say and every test has to run: no full run is marked, a test
of the marked run has no entry, an entry has no source files, a file is not in the marked run's list, or a file is not C
or C++ (a header, assembly, data, or anything else). Exit 2: the table, the test or the ELF cannot be read. Through
`xargs`, as above, the exit code is `xargs`'s own and not 3, so take any exit but 0 as "run all".

What it does not say:

- "Reached" since `start()`, not how often.
- Code that ran before `start()` is not in the entry. A test that boots with `state=` does not hold the code that made
  the state, so a change in that code does not name it.
- In an ELF built with `-g` only in part, the files without it are not seen, and `--files` can leave a test out without
  saying so. Build every object with `-g`.
- A module loaded at run time is not in the `.elf`; its code shows only in `outside()`.
- A change in data, timing or memory layout is not seen. Run the full suite before a release; that also marks the table
  again.

**Source lines as an lcov file (core lazpy.16).** `emu.cover.lcov("ran.info")` writes which source lines of an app
built with `-g` ran since `cover.start()` (call it before the run), in the format that `genhtml` and editor plugins
read, and returns `Lcov(text, undecided, thumb)`. A `1` says that the line ran, **not how often**. A line gets no row
when nobody can say: none of its instructions was seen and one of them is conditional, which the watch cannot note
unless it is a branch (`undecided` counts these lines). Thumb functions are left out (`thumb` counts them). The file
names are the ones in the ELF: names relative to the folder the app was built in, so run `genhtml` there, and absolute
ones of the libraries' own builders, which your disk does not have: keep only yours first
(`lcov --extract ran.info 'source/*' -o mine.info`, with your folder's name). A core
older than lazpy.16 raises `NeedsLazpyCore`; `start()` and the function notes above work there as before.

## 12x. What already happened (backwards debugging)

`Emulator(rewind=Rewind(debug=True))` keeps, beside the points of section 12n, one ordered history: every run part,
stop, step, breakpoint and watch change, memory and register write, input change, crash and fault. `emu.past` replays it
and answers questions about the past. Nothing changes for an emulator without `debug=True`.

```python
from libazahar import Emulator, Rewind

with Emulator("app.3dsx", "runs/past", elf="app.elf", rewind=Rewind(every=120, debug=True)) as emu:
    emu.run(600)
    change = emu.past.changed("score")          # who wrote it last
    print(change.frame, change.function, change.pc, change.sure)
```

| Python | Live (start with `--rewind EVERY,KEEP,MB --past`) | What it answers |
|---|---|---|
| `emu.past.changed(addr, length=4, go=False)` | `live past NAME changed ADDR [--length N] [--go]` | the write that last changed those bytes, as a `Change` |
| `emu.past.fault(go=False)` | `live past NAME fault` | the first access to memory that is not there, as a `PastFault`; None when there is none |
| `emu.past.last(addr, kind="w", length=4, go=False)` | `live past NAME last ADDR [r\|w\|rw\|x] [--length N] [--go]` | the last access to those bytes (`x`: the last time that instruction ran), as a `Place` |
| `emu.past.cont()` | `live past NAME cont` | runs backwards to the last hit of your breakpoints and watchpoints |
| `emu.past.step(n=1)` | `live past NAME step [N]` | goes back `n` instructions of the thread you stand in |
| `emu.past.stop(n=1)` | `live past NAME stop [N]` | goes back to your own n-th stop or step before this place; returns the frame |
| `emu.back(n)` | `live back NAME n` | goes back `n` frames, also after a crash |

- **`changed()`** judges "changed" by the value at the end of each frame: a value written and written back inside one
  frame is no change. It finds the frame F of the last change, replays F with an exact write watch and reports the
  writing instruction (`pc`, `function`, `thread`, `stack`) of the last hit. `hits` counts the writes in frame F (past
  64 the `stack` is empty), and `sure` is True only for one write, at an exact instruction, that left the bytes seen at
  the end of the frame and seen now; `note` says why it is not. `by` is `"store"`, `"script"` (your own `memory.write`
  changed those bytes), `"none"` (no change in what is kept, `frame` is the oldest frame looked at; or a change inside
  the open frame you stand in: `note` says which) or `"unseen"`. `go=True` leaves the guest at that write and forgets what came after: `pc` is the storing instruction and
  registers and memory are as before it (core lazpy.13; with lazpy.12 the memory already holds the new value). With
  `debug=True` and lazpy.13 your own exact watch stops are the same.
  A change during your own `step()` is found too, but never `sure`: another thread or a device can write while one
  instruction is stepped. A step that writes the same value again is not counted in `hits`. `go=True` leaves the guest
  just after that step.
- **`last()`** differs from `changed()`: it counts every write, also one that leaves the same value, and also `r`
  reads and `x` executions. It returns a `Place`: `frame`, `reason` (`"watchpoint"`, `"breakpoint"`,
  `"history_start"`), `pc`, `function`, `thread`, and for data `addr`, `value` (the bytes **before** that
  instruction) and `stack`. `go=True` leaves the guest just before the instruction; else it is left as it was. A hit
  where you stand does not count, so asking again goes further back. When nothing kept has it, `reason` is
  `"history_start"`, the frame is that of the oldest kept point, and nothing moves, also with `go=True`. A write is
  found only when it touches the asked bytes: a neighbouring word's writer is not named. An instruction that writes
  several words (`STM`, `VSTM`) is found by any of them. The writes that are not seen (below) are not found either.
  An exclusive store (`STREX`) cannot be stopped before: `pc` is the store itself, `value` the bytes **after** it,
  `note` says "this instruction has already run", and `go=True` stands after it. The question lists what it asks for
  beside your own: with 64 breakpoints (16 watchpoints) of yours set it can be refused, remove one first.
- **`cont()`** is the same for all your breakpoints and watchpoints at once; it always moves. With none set, or none hit,
  it stands at the oldest kept point (`"history_start"`).
- **`step(n)`** always moves. It goes back over instructions of the thread you stand in; from the first instruction of
  its turn it goes to the end of that thread's turn before. When that is older than the history: `StateError`
  ("the thread last ran before frame N"). A `step(n)` refused part way leaves the guest where its last good step
  reached. On an app that runs on more than one core, single instructions do not move
  the other cores as a run does: the place is then found by the thread's registers and cycle count, and `note` says
  so ("other threads stood elsewhere"). If the walk does not meet where you stand: `StateError`.
- **Your own watchpoints** stay set. One over the asked bytes must have the same address, length and kind `"w"`, else
  `changed()` refuses (`StateError`): its hits could not be told from the writes.
- **Ways of writing that are not seen** (`by="unseen"`): a system call of another process, a file or socket read done
  later, a second address of the same memory, the GPU and the DSP. A system call of the writing thread is put down to
  that thread, and `changed()` reports an exclusive store (`LDREX`/`STREX`) after the instruction: both are never
  `sure`.
- **`fault()`** gives frame, address, kind (`load` or `store`), size and `pc`. With core lazpy.13 and `exact_watch`
  (set by `debug=True`) `pc` is the failing instruction (`pc_exact` True) and `go=True` leaves the guest just before
  it; with an older core it is the start of the block of code. `go=True` needs lazpy.13. When the access was not counted,
  nothing moves and `note` says so. An access that a single `step()` of your own made is not seen by `fault()`.
- **`stop(n)`** undoes a step taken too far; after a crash it is your last stop before it.
- **After a crash** the run returns `app_crashed` (`debug=True` sets `after_end="stay"`), and all of the above and
  `back()` work from there. `debug=True` also sets `exact_watch=True`, whatever was given for both.
- **How far back:** to the oldest point kept (`rewind_range`), and never past a break of section 12n: your own
  `load_state`, `reset`, injected code, an SD file changed between runs. The error says why. `step` and `set_reg`, which
  end plain rewind's reach, are part of the history here. The questions also stop at a jump to another title (the core
  refuses the older title's state), and are refused where there is no way back to the present: history broken and the
  guest at a stop, after a crash or with injected code.
- **A read-only card** (`sd_read_only(True)`): no point is saved (a point is loaded as soon as it is saved) and the
  questions are refused; call `sd_read_only(False)` first. Points are saved again afterwards.
- **What a question can change.** A point saved to ask from runs the frames a save has to drain, as `save_state` does
  (a live recipe does not hold them), moves the guest clock a little, because it is loaded again (7183 cycles back in
  our test app; nothing moves when a point already stands at this frame), and may make the ring one point larger than
  `keep` and `max_mb` until the next one. A `calls` log that is on and `emu.cover` marks also get the rows of the replays: switch them off first. An app
  that has local wireless open by itself loses it at every point. An interrupted question (Ctrl-C) is not put back:
  `reboot()`.
- **The check.** Every replay is compared with the run: busy time and guest clock every 10 frames and at each stop, and at
  the end of each stretch a fingerprint of the guest memory, the registers of every thread and the clock. A replay that
  went another way raises `StateError` ("the replay went another way between frame A and B: ...") after one more try;
  the guest then stands where it stood, or, if it could not be put back, at the last frame that was still equal (the text
  says which). Likely causes are in section 10a. **Not compared:** GPU and DSP state inside the emulator, sound,
  pictures, the SD folder.
- **A run differs a little from a plain run.** Each point is loaded again right after it is saved, so that the run goes on
  the same way its replays do. Compare runs with `debug=True` with each other, not with plain runs.
- **Going on** after `stop()`, `cont()`, `step()` or `go=True` is allowed. A place in the middle of a block of code has
  not counted that block's cycles yet, so the run that follows may differ by a few cycles from the one you came from
  (the same each time you do it). At a stop inside a block of code `cycles` is still that of the block's start. After
  `step()` every instruction is counted, so `cycles` can be a little **higher** than at the later place you came from (10
  in our test app). Compare places by frame and `pc`, not by `cycles`.
- **What a crash does:** the guest stays (`after_end="stay"`), and every question, `back()` and GDB's reverse commands
  work from there.
- **Refused** (`ArgumentError`): the interpreter, `mic=`, and on Windows `sd_links=`; with `rewind=`, also `Wireless`.
- **`times=`** is allowed, `cpu` too. Its waits are fixed when code is translated; every point is loaded, which drops
  the translated code, in the run and in the replay alike. Measured equal 3 of 3 on the small test app while it writes a
  new function every frame; not measured on a large app.
- **A crash chain by hand:** `fault(go=True)` stands before the failing instruction; see which register held the bad
  address and where it was loaded from (section 12k), ask `last(that_address)` with `go=True`, see what the storing
  instruction's register was loaded from, and ask again (`examples/past.py`). There is no call that does this for you.
- **How far back:** the points `Rewind` keeps: `every` × `keep` frames (the default 20 points of 120 frames are 2,400
  frames, 40 s of play; with `every=600`, 200 s), less when `max_mb` is reached first.
- **What it costs** (Mac, busy with other work, 2026-12-30, core lazpy.11; fastest of 5, median in brackets; all numbers in
  `docs/research/phase-57-measurements.md`). The large scene is a heavy app that draws both screens:

  | | `changed()`, written a frame or two ago | `changed()`, never written: all history is replayed | running forward |
  |---|---|---|---|
  | large scene, `every=120` | 2.4 s (3.9) | 22 s (34), about 1,900 frames | 6.2 ms a frame against 1.8: 3.5 times slower |
  | large scene, `every=600` | 3.5 s (4.4) | 20 s (36), about 3,300 frames | 5.0 ms a frame against 3.0: about 1.5 times slower |
  | test app, `every=120` | 0.9 s (0.9) | 9.6 s (9.7), 1,500 frames | 2.4 ms a frame against 0.18: 13 times slower |

  Most of the cost of running forward is the point itself (saved, loaded and, for the check, fingerprinted), so a larger
  `every=` runs faster and a smaller one answers a recent question sooner. A large `sd/` folder adds its copy to every
  point and every load.
- **Stepping back** (Mac, large scene, `every=120`, core lazpy.12 with the backwards interface, 2026-12-30, nothing
  beside it): the first `step()` 3.0 to 3.2 s, each next one 0.47 to 0.52 s (median), 30 in 17 to 18 s; `changed()` on
  a value just written 2.7 s there. `last()` and `cont()` search the history as `changed()` does.
- An emulator run is not a hardware pass.

## 12y. When the SD card fails: `emu.sd_fault`

Does your app notice a full, locked or missing card, and keep the old save file? `emu.sd_fault` makes the emulated card
fail from that moment. It needs our core lazpy.15.

```python
emu.sd_fault("full")                  # no room left
emu.sd_fault("full", after=65536)     # room for 64 KiB more
emu.sd_fault("write", after=1000)     # writing fails after 1000 bytes
emu.sd_fault("locked")                # the card is read-only now
emu.sd_fault("out")                   # the card was pulled out
emu.sd_fault(None)                    # it works again
```

| kind | what the app sees |
|---|---|
| `full` | `fopen` works, and `"w"` empties the old file and so frees its room. `fwrite`/`fflush` fails when the bytes going out need more room; nothing of that write is in the file. Overwriting old bytes works. `fclose` fails when the last bytes do not fit; the file is closed. |
| `write` | `fopen` works until the first failure; after it `"w"` over an old file fails. The bytes that fit are in the file, and the call says 0 bytes. Later writes fail. `fclose` fails when bytes are left. |
| `locked` | `fopen` fails for writing and works for reading; `fwrite` fails also for a file opened before; `fclose` fails when bytes are left. Create, delete and rename fail; "can the card be written" says no. |
| `out` | everything fails; `fclose` always fails and gives the handle back. "Is there a card" says no and nothing opens. After the card is back new opens work, but files that were open stay dead. A folder opened before keeps reading. |

- Under `full` the free space the app is told is what is left. `GetArchiveResource` and `GetSdmcArchiveResource` count
  whole 16 KiB clusters, so 4,096 free bytes read as 0 there and as 4,096 in `GetFreeBytes`. An empty new file works, a
  new file with a size needs room. Room comes back when a file is shortened or deleted, so a save of the same size over
  the old one works with `after=0`.
- **`full` can leave an old save emptied. That is meant**: a careful app writes a second file, then renames it. `write`
  shows whether a save survives a failing card.
- `ftruncate` fails like a write (under `full` when the file would grow past the room). `fsync` fails after the `write`
  failure and under `locked` and `out`; under `full` it succeeds. `fflush` does not call `fsync`: look at the answer of
  `fclose`.
- After the `write` failure, delete, rename, a new folder and a new empty file still work: only writing a file's bytes
  and giving a file a size fail.
- **The error codes are our best guess**: nobody has measured on a console what an app gets in these cases. libctru
  passes them on as an error, but `errno` is not "no space left" for a full card, and a locked card looks like a missing
  file. Test that your app notices an error and keeps its old file; do not test for the number. If you know the real
  code, pass `code=`. (`full` 0xC86044D2; `write` and `out` 0xC8804465; `locked` 0xC8804478.) A `code` of 0 is an
  `ArgumentError`, one without bit 31 warns.
- Only the card fails: save data is left alone, and so are your own files on the host. A half-written file stays on that
  workdir's card. `emu.sd` still shows the folder. The app is not told that a card came or went, the file system is not
  damaged, and no time is modelled.
- The fault is not part of a save state: a load or a reset keeps it (a file open in the loaded state counts as opened
  now). `back()` and `live past` put it back where it was, with the room left.
- `sd_read_only()` is unchanged. Command line: `--set FRAME:sd-fault=full|write|locked|out[:AFTER[:CODE]]` and
  `--set FRAME:sd-fault=off`; `write` takes `:failed` last for a card whose failure is over already (a recipe that took
  such a card over writes it). Live session (protocol 17): `live sd-fault NAME full [--after N] [--code 0x...]`,
  `live sd-fault NAME off`; it is a line of the recipe.

## 12z. Smooth motion

**It judges the pictures the emulator made: how even the steps are. It does not say that a console draws them in time.**
For that there is `speed` (section 22) and a console.

`smooth` looks at the top screen after every frame and gives one row for every new picture: how far it moved, how long
the picture before it was on, and how much the speed changed.

```python
from libazahar import Circle, Emulator

with Emulator("app.3dsx", "runs/smooth") as emu:
    emu.run(60)
    emu.set_input(circle=Circle(32767, 0))
    emu.run(30)                            # walk up to speed first, then look
    with emu.smooth(box=(0, 40, 400, 160), small=(184, 100, 32, 40)) as s:
        emu.run(120)
    print(s.result.jump, s.result.mean)
    print(s.result.check(limit=1.0, holds=0))
```

`smooth(box, small=None, max_shift=16)` watches until `stop()` or the end of the `with` block. `s.result` can be read at
any time. It is refused, as `record` is, with a picture factor other than 1 and in a
`Wireless` link. When `record` runs too, both use the same picture of each frame.

**Choosing the box.** `(x, y, width, height)` on the top screen, at least 32 x 24. Take 280 by 140 or more, or the full
width and at least 100 high. A smaller box says `cannot tell` more often: in made-up pictures 78 of 80 even walks passed
with 400 x 160, 50 with 200 x 100 and 34 with 128 x 96. It can also miss a jerk: with 200 x 100, about 1 jerk in 70 of
the near ground alone went unseen (13 of 900), and none of 700 in each larger box. Put it on what scrolls, and leave a
still status bar out: with a still bar in the box about one tile in five is spoiled. `small` (at least 8 x 8) is a small
thing inside the box, such as the character. It gets its own shift on the screen (0 when it stays in the middle), and
its pixels are left out of the box. The box has twelve tiles that outvote a wrong one; the small box is alone, so it
says None sooner, and it can still be wrong. In made-up pictures of a 32 x 40 thing over a moving background, the share
of its numbers that was wrong by more than a pixel:

| The thing, and the room round it in the small box | Wrong |
|---|---|
| plain, 4 pixels, moving on the screen | 1 in 293 |
| plain, 8 pixels, staying | 1 in 139 |
| patterned, 4 pixels, staying | 1 in 51 |
| patterned, 8 pixels, moving on the screen | 1 in 21 |

A character has a pattern. A thing that moves on the screen needs a few pixels of room round it: in a box its own size
about one number in eleven was wrong as it wandered over the edge. So read it over many rows, never from one. `jump`
and `check` do not use it.

**The columns** of a row (`s.result.rows`):

| Column | Meaning |
|---|---|
| `frame` | the first frame that shows the new picture |
| `held` | how many frames the picture before it was on |
| `dx`, `dy` | the shift in pixels: what is at (x, y) now was at (x - dx, y - dy). The box is cut into 4 x 3 tiles; this is the middle value of the tiles that could be told |
| `spread` | the smallest and largest shift of the tiles: (least dx, most dx, least dy, most dy) |
| `speed` | pixels a frame (x, y): a tile's shift divided by the frames the picture before was on |
| `jump` | how much the speed changed, taken for each tile by itself, then the middle value. Near ground at 4 and far ground at 2, both steady, is 0 |
| `small_dx`, `small_dy` | the small box's shift, or None; one row can be wrong (see above) |
| `why` | None, or why there is no number: `flat`, `repeats`, `cut`, `layers` |

The result also has `jump` (the largest) with `jump_frame`, `mean` (pixels a frame), `holds` (how often the picture was
on for 1, 2, 3 ... frames while in motion) and `untold` (rows in motion without a number, by reason).

**Holds.** A frame shown late and then caught up, and a held picture followed by a double step at the same speed,
change no speed: there is no `jump`. Only `holds` finds them. An app that draws 30 even pictures a second is no fault:
every picture is on for 2 frames and the holds do not differ.

**The answer.** `s.result.check(limit, holds=None)` judges the frames in motion:

- `fail`: a jump over `limit` (pixels a frame), or, with `holds`, the longest and shortest hold of one stretch of motion
  differ by more than `holds`;
- else `cannot tell`: a row is a `cut` (another scene, or a step too large to tell: it could be the worst jerk of all;
  half of the tiles that have a pattern, at least 4, are enough), or more than one row in ten has no number, or nothing
  moved. The reason says which, from which frame, and what to do;
- else `pass`. It names any rows without a number by their reason.

Every answer names the rests (`rested 1 time, before frame 57`): a rest does not fail, so read this if a freeze is what
you look for. It also names our own cuts, as a step across one is not judged. Without `holds` the answer names them:
`pass; held 1 to 3 frames`. A cut that our own `load_state`, `back` or `reset` made is shown in the rows and in
`untold`, but does not count. The same holds for the cut after frames that ran unseen (a rewind point, a save's extra
frames). Take `limit` from a good build: measure it, then allow a little more.

| Case | What you get |
|---|---|
| Fewer than 4 tiles with anything to match | `flat`, no number |
| A pattern that repeats within the search range | `repeats`, no number. A step of one whole period cannot be seen |
| Another scene, or a shift too large to tell, in half the tiles or more | `cut`, no number; the next row starts anew |
| Some tiles stand still while others move | `layers`, no number; choose a smaller box |
| Something that moves through the box | outvoted while it covers less than half of the told tiles |
| `load_state`, `back`, `reset` in the middle | `cut`; the list goes on |

**Limits.**

- A shift is told up to one pixel less than `max_shift` (16, at most 32), and less than half a tile. A picture held for
  8 frames needs more than 16.
- A shift is told to a quarter pixel on each axis. An even walk can show a jump of up to 0.36 from that: do not ask
  for a limit under 0.5.
- Motion drawn between pixels that is slower than 1/8 pixel a frame is told as 0: the answer is then `cannot tell`,
  `nothing moved`. After 20 held frames the picture rests: the start after it is not a jump.
- A turn, a start, or a stop of under 20 frames is a jump, however even. Judge one straight walk at a time.
- At whole pixels a slow walk or a ramp has uneven holds by nature: `holds=0` then says `fail`.
- A layer that covers under half of the box is outvoted and not judged at all, such as near ground in the lowest third
  of a 3D view. Judge each layer with a box of its own.
- The first picture, and the one after a load or a rest, has no speed and is not in `holds`.
- **Fast 3D motion is unproven.** The matcher looks for a flat shift: a picture that turns or zooms may be `cannot tell`.
- Hold a direction for at least two frames if the app thinks 30 times a second. It can miss a shorter one.
- Only the green of each pixel is compared: motion in red or blue alone counts as held.
- The last picture's hold is never told, so a film that ends in a freeze does not show it.
- Every row is kept until `stop`, about 540 bytes each.

**A recording.** `python -m libazahar smooth FILE.png --box X,Y,W,H` reads an animated PNG that `record` wrote, with no
emulator; it also takes `--small`, `--max-shift N`, `--limit L`, `--holds N` and `--json`. With `--limit` it exits 0 for
pass and 1 for fail or cannot tell. Of a film of both screens the upper one is used. A bottom-only film and side by side
stereo are refused. A recording with `every` over 1 cannot show shorter holds, and a load during a recording cannot be
seen in the file.

**A live session** (protocol 18):

```
python -m libazahar live smooth s1 --box 0,40,400,160 --small 184,100,32,40
python -m libazahar live do s1 "circle 32767 0 120"
python -m libazahar live smooth s1 stop --limit 1 --holds 0
```

`stop` gives the summary; `--limit` adds `check` (`answer` and `reasons`) and sets the exit code, 0 for pass and 1 for
fail or cannot tell; `stop --json` gives every row too. In Python: `session.smooth(box, small=..., max_shift=...)` and
`session.smooth_stop(limit=..., holds=..., rows=True)`. A session that ends with smooth on keeps nothing of it.

## 12za. A real pad and a thumb

A script asks for exact stick positions. A real Circle Pad need not give them: it can rest a few units off the middle,
wobble, and not get as far in every direction (our guess at what a worn pad does; we measured none). An app that is
fine with exact numbers could then drift or walk unevenly on a console. A `Thumb` bends what you ask for before the
guest sees it:

```python
from libazahar import Circle, Emulator, Thumb

with Emulator("app.3dsx", "runs/pad") as emu:
    emu.thumb = Thumb(rest=(5, -3), jitter=1, reach=140, seed=7)
    emu.run(60)                                  # nothing asked: the pad rests at (5, -3) and wobbles
    emu.run(120, inputs=[(1, Circle(32767, 0))])
    emu.thumb = None                             # exact again
```

These numbers are `made-up`, to show the form. **We ship no numbers that claim to be a real pad**: none were measured.
Take yours from your own console.

- `rest` (x, y), `jitter` (the most a side moves by chance, each frame) and `reach` (the radius the pad gets to) are in
  the console's own units, as an app reads them: the Circle Pad goes to 154, the C-stick to 156.
- The same `seed` gives the same jitter on the same frame number, also when a run is cut in pieces, and after `back` or
  `load_state`.
- What you ask for stays what you asked: `keys`, `do` and `set_input` speak of it. `recorded_inputs()`, a rewind and a
  live recipe hold what was sent, so they play again with no thumb and no pad file.
- `set_input` sends the bent position of the next frame's number at once.
- When you go on from a breakpoint or a step inside a frame, a stick you do not move keeps what was sent for that frame.
- A thumb and a `Wireless` link do not go together.

**Exact inputs on or off.** Without exact inputs the emulator hands the app the mean of the last three reads of the
Circle Pad, so a change arrives over part of a frame. With exact inputs the app reads one position for the whole frame,
and the thumb takes that mean itself. Either way a position is averaged once: the thumb's mean starts from the
position the frame before **wanted** (with `reach` and `rest`, without `jitter`), so a held position arrives whole in
the second frame and a side sits at most `jitter` from it. A release that a live session or a script holds back for the
next run is averaged like any other step; one that is sent at once (`set_input`, and before a save or `record`) arrives
whole. To compare two builds of an app, keep exact inputs on.

**Your own pad file.** One `[name]` per pad; every line may be left out:

```ini
[made-up]
rest = 5 -3
jitter = 1
reach = 140
seed = 7
cstick = made-up-c      # the C-stick's own numbers; without this line it is left alone

[made-up-c]
rest = 2 0
jitter = 1
```

```python
emu.thumb = Thumb.read("pads.ini", "made-up")
```

**A live session** (protocol 19):

```
python -m libazahar live thumb s1 --file pads.ini --name made-up
python -m libazahar live thumb s1 --rest 5 -3 --jitter 1 --reach 140 --seed 7
python -m libazahar live thumb s1 off
```

`status` shows `thumb` while one is on. In Python: `session.thumb(Thumb(...))` and `session.thumb(None)`.

**A recording of a real stick.** `stick` turns a console's input recording (`MCPT`, Circle Pad only) into a path file
for `path @FILE` (section 2b), or with `--to inputs` into a script for `run --inputs` (section 4a):

```
python -m libazahar stick walk.mcpt --out walk.path
```

A recording has one entry per input scan of the app, so for an app that reads the pad every other frame add
`--every 2`. Play it **with exact inputs and without a Thumb**: the values are what the app saw, faults included.

## 12zb. Variables and waits

### Variables by their C names: `emu.vars`

Start the app with its ELF (`elf="app.elf"`, or run an `.elf`), built with `-g` and not stripped.

```python
emu.vars["g_ctl.rooms"]             # a number, by its C name and field
emu.vars["g_heap_record->frame"]    # through a pointer
emu.vars["g_grid[2][0]"]            # elements of arrays and pointers
emu.vars["*g_cursor"]               # what a pointer points to
emu.vars["game::player.hp"]         # C++: namespaces and classes with ::
emu.vars["scene3d.c:g_program"]     # one of several statics of that name
emu.vars["g_room"] = 2              # written with the variable's own size
emu.vars.names("g_*")               # what there is
addr, size, type = emu.vars.at("g_ctl.rooms")   # for watch=, freeze, watchpoints, emu.memory
```

What comes back: a number, `bool` or `float`; an enum as an `int` whose text is its name; a pointer as its address; a
`char` array as `bytes` up to the first zero; another array as a list; a struct or union as a dict (a whole array or
struct up to 64 KB). A C `float` has 32 bits, so one that was set to 0.1 is not `== 0.1` in Python: compare with `<` and
`>`. If two files have a static of one name, the bare name is refused and the error lists the choices, also when the
compiler removed one of them; where the file names are equal too, a longer end of the path is listed and taken.

You can write one number, `bool`, `float`, enum (number or name) or pointer. A value out of range, a struct, an array or a
bit field is an `ArgumentError` and nothing is written. To write those, use `emu.memory.write` at `emu.vars.at(PATH).addr`
(for a bit field, `at` gives the bytes that hold it). A write to a `const` variable is not refused.

Limits:
- Values are those between two frames. An app in the middle of a change shows half of it.
- Only variables outside functions, and static class members. Locals and statics inside functions are not offered
  (use GDB over `emu.gdb_server`).
- A variable the compiler or the linker removed has no address; the error says which. Thread-local variables and plain
  constants have none either.
- Modules loaded at run time are not in the ELF.
- An array with no length (`x[]`) can be indexed, not read whole. C++ references and pointers to members are not read.
- DWARF 4 and 5 (devkitARM's `-g`). Type units, split debug files (`-gsplit-dwarf`) and zstd-packed sections are not read.
- A struct that a file only declares is looked up in the other files, and refused if they do not agree.
- An ELF that changed since the boot is refused: start the app again. An ELF of another build than the app is not
  noticed: its addresses are then wrong.

### Wait until something holds: `wait_until`

```python
waited = emu.wait_until(lambda e: e.vars["g_room"] == 2, 600)     # at most 600 frames
if not waited:
    print("still in room", waited.last, "after", waited.frames, "frames")

emu.wait_until(ScreenIs("title.png"), 600, every=10)              # until the screen looks like a stored picture
emu.wait_until(check, 600, inputs=[(1, Buttons.A)])               # any option of run
```

The condition is a function of the emulator (true means met) or a `ScreenIs` (12zc). It is looked at before the first
frame, then every `every` frames counted from where the wait starts, and after frame `frames`, all in one `run` (a run
that something else ends early, such as a breakpoint, gets no look there). The
reply is `Waited(met, frames, result, last)`: `met` (also the truth of the reply), the frames that ran, the
`RunResult` (None when it held at once) and the last value or comparison. Never met is not an error. When it holds at
once nothing runs, so a wrong `inputs` is then not reported either.

- A `GuestMemoryError` in the function means "not yet" (a pointer that is null or wild); `last` then holds its text.
  Every other exception ends the wait and is raised.
- With `every` above 1 a condition that is true only between two looks is missed.
- Values are those between two frames.
- A look at a picture copies both screens: about 0.7 ms on an Apple Silicon Mac. With `every=1` the run is also cut at
  every frame, so such a wait cost about 1.4 ms a frame more there (a small app ran 0.27 ms a frame without). A larger
  `every` pays this less often. Right after a boot, a reset or a load there is no picture yet; the wait looks again
  one frame later.
- It is refused inside a callback and in a Wireless link. For more than a condition (count, record, decide), use
  `on_frame` with `stop_run` (12h).

### In a live session: `live var` and `live wait-until` (protocol 20)

The session needs `--elf` (for `--picture` it does not).

```
python -m libazahar live var s1 g_ctl.rooms
python -m libazahar live var s1 'g_heap_record->frame'
python -m libazahar live var s1 g_ctl.rooms --set 1
python -m libazahar live var s1 --names 'g_*'
python -m libazahar live wait-until s1 600 --var 'g_room==2'
python -m libazahar live wait-until s1 600 --picture title.png --box 0,0,200,40 --every 10
```

- `var` answers `value` (an enum also `name`), `type`, `addr_hex` and `size`. `--set` takes a whole number (also `0x`),
  a float, `true`, `false` or an enum's name; write a negative one as `--set=-0x10`. The recipe cannot replay a write:
  it says so and counts as incomplete.
- `--var` is `"PATH OP VALUE"`, with `==`, `!=`, `<`, `<=`, `>` or `>=` and a value as for `--set`. A wrong path, or a
  value the variable cannot hold, is refused (exit 2) before a frame runs. For a C `float` the value is rounded to 32
  bits first, so `g_speed==0.1` holds when the app set 0.1.
- `--picture` takes `--screen top|bottom`, `--box X,Y,W,H`, `--max-delta` and `--max-pixels`, as `ScreenIs` does.
- `wait-until` answers `met`, `frames`, `last` and what a `do` answers. Not met is `ok` false and exit 1. The recipe
  gets one `wait` of the frames that ran (none when the condition held at once), so a replay needs no condition.
- In Python: `session.var(path, set=None)`, `session.var_names(pattern)`, `session.wait_until(frames, var=...)` or
  `(frames, picture=...)`.

## 12zc. Tests with pytest, and stored pictures

The pytest part gives each test an emulator of its own, compares a screen with a stored picture and keeps the evidence
of a failure. It loads only when you ask for it, in the top `conftest.py`:

```python
pytest_plugins = ["libazahar.pytest_plugin"]        # or on the command line: pytest -p libazahar.pytest_plugin
```

Say what to boot in your ini file (`pytest.ini`, `pyproject.toml`, ...). Paths are relative to that file's folder.

```ini
[pytest]
laz_app = build/game.3dsx
laz_elf = build/game.elf      # optional: for emu.vars, and names for emu.memory
laz_states = states.ini       # optional: a state library
laz_pictures = pictures       # the default
laz_failures = laz-failures   # the default
```

A whole test file:

```python
import pytest

@pytest.mark.laz(state="menu")          # a name in the library, or a state file
def test_second_room(emu, screen_is):
    emu.do("press A 6; wait 60")
    screen_is("second room")                                # pictures/second room.png
    screen_is("score", screen="bottom", box=(0, 0, 80, 16)) # only that part: x, y, width, height
```

- **`emu`** is a new `Emulator` in the test's `tmp_path`, closed at the end. The mark
  `laz(state=..., app=..., elf=..., **options)` passes the other words to `Emulator`, such as `model="old"`. A mark on a
  test wins over one on its class or module. The log has no lines for each run unless you say `log_runs=True`.
- **`laz_emulator()`** opens one more, with the same words. A fixture of your own named `emu` replaces ours.
- **With `laz_states`**, a state that is old is made first. The app, `model`, `speedup`, `strict`, `times` and linked
  files are the library's: an ini setting or a mark that says otherwise is an error.
- **`screen_is(name)`** is exact. `max_delta=` and `max_pixels=` allow a difference, as `images.compare` does (they need
  numpy). The stored file is a cut of the box's size or a whole screen. `NAME.darwin.png`, `NAME.win32.png` or
  `NAME.linux.png` is used instead of `NAME.png` on that system.
- **A missing picture fails the test.** `pytest --laz-update=missing` stores what the screen shows now;
  `--laz-update=failing` also replaces the ones that differ. Both list what they wrote at the end. Look at the pictures
  before you keep them. Without the switch nothing is written there.
- **When a test fails**, `laz-failures/<test>/` gets both screens and the last 200 lines of `host.log`; for a picture
  also the wanted one, the found one and the differing pixels in white (with numpy), also of a `screen_is` failure that
  the test caught itself before it failed; two picture names that differ only in characters a file name cannot hold
  share one file. The report names the folder. A new failure of the same test replaces it.

**`ScreenIs`** is the same comparison without pytest, and what `wait_until` takes:

```python
from libazahar import ScreenIs

title = ScreenIs("title.png", box=(0, 0, 200, 40))   # the file is read here
emu.wait_until(title, 600)                           # at most 600 frames
met, last = title.look(emu)                          # or look once
```

`last` tells what differs, and is None when there is no picture yet (after a boot, a reset or a load, until a frame ran).
Only PNGs written by libazahar are read (`shot`, `live shot`, `--laz-update`).

## 12zd. Work on the SD card: `emu.card_work`

What the file service was asked for since the boot, in three groups. Needs core lazpy.17; an older core raises
`NeedsLazpyCore`.

```python
before = emu.card_work
emu.run(600)
work = emu.card_work - before
print(work.sd.opens, work.sd.reads, work.sd.read_bytes)       # also .writes and .written_bytes
print(work.romfs.reads, work.rest.reads)
```

| Group | Holds |
|---|---|
| `sd` | the SD card |
| `romfs` | the app's RomFS, and also other titles' RomFS and system data |
| `rest` | save data, extra data, ExeFS and everything else |

- **Counted:** a file opened, read or written, and the bytes really moved. A read that was refused counts as a request
  with no bytes. Requests of other programs of the emulated system count too.
- **Not counted:** listing a folder, creating, deleting or renaming, changing a size, flushing, and links of an open
  file.
- A load or a reset changes nothing: the numbers are of the work this copy really did. Frames that `back()` runs again
  count again.
- A group minus an earlier group, or a `card_work` minus an earlier one, is the work between the two readings.

`run` prints one line `card: ...` for the SD card and, when the RomFS was read, a line `card, RomFS: ...`; `speed`
has five figures of it (section 22). `run --json` has no card figures: read `emu.card_work` from Python.

**These are counts, not times.** To see what they cost on a console, multiply the reads by your own console's
milliseconds for a read (see "Many small reads" in section 10d).

## 12ze. A thread that is ready and gets no time: `emu.watch_threads`

A thread of the app that is ready to run and never runs: a loop in a stronger thread that never waits, on the same
core. Needs core lazpy.17.

```python
with emu.watch_threads(seconds=2.0) as watch:
    emu.run(600)
for found in watch.found:
    print(found.tid, found.priority, found.function, "held by", found.running_tid, found.running_function)
```

It looks at the threads every 30 frames and reports a thread that stayed ready, without running once, for `seconds` of
the emulated console. Each thread is reported once until it runs again. `found` can be read while the watch is on;
`stop()` or the end of the block ends it. A load or a reset begins the count anew.

A report has `tid`, `core`, `priority`, `seconds`, `first_frame`, `pc`, `function`, and `running_tid` with
`running_function`: the thread that held that core (the weakest one there that was running at the look, or had run
since the look before, and was at least as strong), or None for both when none was seen. Function names need the ELF
(`elf=`); without it they are addresses.

From the shell, `run --starved [SECONDS]` (2.0 when no number is given) prints a warning line for each such thread;
with `--json` the key `starved` holds them. **It does not change the exit code.**

What it does not find: a better thread that waits for the GPU between its turns leaves the weaker one some time, so
nothing is reported; new pictures of `speed` (section 22) show that case. A thread that runs only rarely is not
reported either. It does not work on a copy in a `Wireless` link.

## 12zf. Free memory: `emu.memory_use`, `emu.watch_memory`

How much heap (`malloc`), linear memory (`linearAlloc`) and VRAM (`vramAlloc`) the app has in use, now and over a
long run. Needs the app's ELF (`elf=`) and our core. **It reads the lists of libctru and of its C library, by their
names in the app's ELF. 'Keeps rising' is a leak or a cache that is not full yet: play the same round again and again,
and longer.**

```python
from libazahar import Buttons, Emulator

with Emulator("app.3dsx", "work", elf="app.elf") as emu:
    emu.run(60)
    use = emu.memory_use()
    print(use.heap.used, use.linear.free, use.vram.largest)      # bytes
    rounds = [(1, Buttons.A), (2, Buttons(0))]                   # your inputs that play one round
    with emu.watch_memory(every=60) as watch:                    # a look every 60 frames
        for _ in range(12):
            emu.run(600, inputs=rounds)
    found = watch.result
    print(found.heap.trend, found.heap.per_minute)
    print(found.check(limit=0))                                  # pass, fail or cannot tell
```

- `memory_use()` returns a `MemoryUse`: `heap`, `linear`, `vram`, each with `total`, `used`, `free`, `largest` (the
  largest free piece) and `at_least` (a list too long to read whole). For linear memory and VRAM `used`, `free` and
  `largest` are None when the list of free pieces is empty: never used, or no byte free.
- `watch_memory(every=60)` returns a watch; `result` can be read while it is on, `stop()` or the end of the block
  ends it. A load or a reset begins a new series (`restarted` counts them). A look that cannot be trusted is left
  out (`skipped`); over a quarter left out is "cannot tell". `not_started` counts the looks that found no heap yet,
  and `last` holds the figures of the last good look.
- The `trend` of `heap` and of `linear` is "steady", "rose, then flattened", "keeps rising" or "cannot tell" (VRAM has
  no trend). With fewer than 30 looks or 3,600 frames between the first and the last (about a minute; about 3,700
  frames from a boot, which has no heap at first) it is "cannot tell". `per_minute` is bytes a minute over the second
  half.
- "keeps rising" means that the use rose in each of the five steps between the sixths of the run. A use that goes up
  and down needs a much longer run: until then the answer is mostly "cannot tell".
- `linear` is "full all the time" when every look was read and showed no free piece (never used, or no byte free).
  It does not stop `check` from passing; a pool that could not be read does.
- **steady = less than 16 KB more in this run, and no more than about 1 KB in each sixth of it.**
- `check(limit=0)`: "fail" when one keeps rising by more than `limit` bytes a minute; "cannot tell" when one of the
  two cannot be told; else "pass".
- An allocator of your own inside one big block: the whole block counts as used.
- The place of a leak is not named. Next: a break at `malloc` with a list of the callers (section 12d).
- Without the ELF, or with a C library made for small size, the call raises `StateError` and says why. So does the
  ELF of another build: one more frame does not help then. And so does a look after the app has ended (`--stay`). The
  call is also refused inside a callback; `watch_memory` also in a `Wireless` link (`memory_use()` between runs works there).

From the shell, `run --free-memory` (give `--elf`) prints after the run the trend and, on one line a pool, the free
figures of the last good look; `--json` has both under `free_memory`. A run that fails shows them too. **It does not
change the exit code.** `speed --elf` adds the heap and linear memory used at the end of each piece to its figures
(section 22), and says so in one line when it could read none.

## 12zg. Sound: `run(audio=True)`, `sound()`, the `sound` command

Silence, clipping and gaps in the app's sound. **It judges the sound the emulator made. It does not say that a console
plays it without gaps.** **It does not find clicks: in the samples, a drum or a note that starts hard looks the same
as a click.**

```python
r = emu.run(1200, audio=True)
s = r.sound()
print(s.silent, s.longest_silence, s.clipped, s.clipped_share, s.gaps)
print(s.check())                                   # only a run silent from end to end fails
print(s.check(silence=2.0, clipped=0, gaps=0))     # your limits
```

```sh
python -m libazahar sound FILE.wav [--silence S] [--clipped N] [--gaps N] [--json]     # exit 1: fail or cannot tell
```

- **Reads:** a WAV file of 8 or 16 bits, mono or stereo, 8,000 to 192,000 Hz, at most 96 MB (about 12.8 minutes of
  the emulator's sound). Anything else exits 2.
- **Silent:** both channels within 8 of zero; in an 8-bit file within one of its steps (256). So a level that stands
  still inside that limit counts as silent, and one beyond it does not. **Clipped:** 3 or more samples in a row at 32767 or -32768 in one
  channel; `clipped=N` counts places. **Gap:** 32 or more quiet pairs, at most 0.5 s, with sound before and after and
  a level over 300 in the 32 samples before.
- Places are seconds and samples of sound. They have frames only when the run's samples fit all its frames (within two
  frames' worth): a run that begins before the sound library starts has none, and a WAV never has.
- `libazahar.sound_of([r1, r2])` joins runs that follow each other. One minute of sound is 7.9 MB.
- No samples at all is "cannot tell": no sound came in this run. Has the sound library started? It needs
  `3ds/dspfirm.cdc` on the SD card.
- `--json` has `exit_code` and lists at most 1,000 places of each kind; `clipped_count` and `gaps_count` give them
  all.
- **A sound that is right can be full of gaps:** the test app's short notes with rests give 73 gaps in 19 seconds, so
  give `gaps=N` only for a sound that should not stop.
- **Voice by voice:** `emu.voices.stems()` (section 12s) writes one WAV a voice; run `sound` on each. A voice that
  runs dry under others leaves no zeros in the mix. One stem is full of hard ends, so its gaps are only a list to look
  at.
- **A live session:** `live do NAME STEPS --audio` saves a WAV; then `python -m libazahar sound` on it.

### What the emulator hides from a console

| on a console | here |
|---|---|
| the sound chip's program can come late and drop frames (`ndspGetDroppedFrames`) | its step is set by the emulated clock, never late (Azahar's source, `src/audio_core/hle/hle.cpp:49,473`); the count is always 0 |
| an app too slow to refill in time makes a gap | the same gap appears, a silent block of 160 samples added at its end, but the app's work can be cheaper here. **No gap here is no proof; a gap here is worth a look.** A slowed processor, `times=`, and sounds that stop on purpose make gaps too |
| too loud is clipped softly by default (`NDSP_CLIP_SOFT`), with a limiter and a compressor | cut hard at 16 bits, none of the two. Too loud here is too loud there, but sounds different |
| sample rates are changed by a better filter | by straight lines between samples |
| memory not flushed from the cache plays old data | not seen here |

## 12. The Gen3D mapping

Rows 1-17 of docs/research/gen3d-harness-needs.md:

| Gen3D mechanism | libazahar-py |
|---|---|
| 1 Qt profile pins | `options` |
| 2 SD staging | `sd_seed` |
| 3 locks, focus, bundle clones | dropped (plain processes, own folders) |
| 4 curtain window | dropped (no pacing) |
| 5 CTM movies | `inputs` (poll-exact: our core exports it; the host and Python do not use it) |
| 6, 7 SD control channel, netlogs | `emu.sd` files and `run_until` |
| 8 `voxel.log` flip lines | `emu.sd` file and `run_until` |
| 9 window screenshots | `shots` / `screens()` (400x240 top, 320x240 bottom) |
| 10 framebuffer via gdb | `screens()` |
| 11, 12 gdb RAM reads | `emu.memory` on our core (the test app's 32-byte record: magic 0, frame 4, vblank 8, keys 12, tx 16, ty 18, cx 20, cy 22, tick 24) or an app log line |
| 13 `see rec` | `shots` with frame numbers |
| 14 `gdbio resume` | gone |
| 15, 16 savewarp, picture judges | unchanged |
| 17 savestates | `save_state` and `Emulator(state=)` |

Forced-mode seed: a seed folder holding the app's control file, so one Emulator boots straight into a mode (the test
app's control.txt shows it). For the long world build: boot once, `save_state`, start every test from the state, and
reuse the instance folder's `sys/` for the shader cache.

## 13. Many instances

`Pool(n, app, root, **emulator_kwargs)` runs jobs on fresh Emulators, `n` at a time. `submit(fn, item, **overrides)`
returns a `Future`; `map(fn, items, **overrides)` returns the results in item order and raises the first error after
every job ends; `close(wait=True)` stops it (a `with` block closes it). Each job gets a new instance in
`root/job-0000`, `job-0001`, ... (its own `sys/`, `shots/`, `host.log`, `host.map`), closed when the job ends, however
it ends. `fn(emulator, item)` is the job. Per-job overrides, such as `sd_seed`, win over the Pool's keywords:

    with Pool(3, app, "runs/x") as pool:
        results = pool.map(job, seeds, sd_seed=seed_folder)      # job(emu, item) -> result, in item order

`examples/pool_shots.py` is a runnable one. The machine-wide cap holds the number of live instances: a fixed set of
lock files, one per slot, shared by every libazahar process on the Mac. `LAZ_MAX_INSTANCES` sets the cap (default 4,
from a real 3D scene on an M3 Pro: `docs/research/real-scene-v3.md`), `LAZ_SLOT_DIR` the lock folder, `LAZ_SLOT_TIMEOUT` how long an Emulator waits
for a slot (default 3600 s). When it runs out, `SlotTimeout` is raised (a `HostTimeout`; `.op == "slot"`, `.seconds`;
its text names the cap and the slot folder). The kernel frees a slot when its worker dies, however it dies. The cap
counts only libazahar's own workers, so other emulators on the machine are not counted. `Pool(n)` above the cap warns
(`UserWarning`) and the extra jobs wait; a load above twice the core count warns with `LoadWarning`. Workers run at
`nice` 10 at least (a parent that is already nicer keeps its value).

- A wireless link (section 12g) takes one slot for each of its copies; `Wireless.open` takes them all at once.
- An `Emulator` is used from one thread at a time. Separate `Emulator` objects may run in parallel threads or in
  parallel processes.
- A `Pool` that reuses a `root` reuses `root/job-NNNN/sys/`, the SD card included, unless `fresh_sd=True` is passed
  in its keywords.
- When the body of a `with Pool(...)` block raises, jobs that are still queued are cancelled; jobs already running
  finish and close their Emulators. A body that ends normally waits for every queued job.
- `factory=` is a test hook outside the promise.

## 14. Our core's profile

On our core `core/options-lazpy.txt` is applied first (the extra option lines our core takes), then the default
profile and your `options`. `azhost run --lazpy-profile FILE|none` and `LAZ_LAZPY_PROFILE` (a file, or `none`) change
it. The stock core never sees it.

The tick seed: with `citra_init_ticks_type=Fixed` (the profile's value), `citra_init_ticks_override` sets the base CPU
ticks (core lazpy.2; default `0`; any decimal from 0 to 4294967295, else `ArgumentError`). It takes effect at boot. It
also shifts the guest's clock by that many ticks (268 MHz), a played movie replaces it with the movie's own, and a
loaded state keeps the ticks it was saved with.

`times=` sets three of these boot options itself: `citra_lazpy_sd_times`, `citra_lazpy_call_times` (the word `calls`)
and `citra_lazpy_cpu_times`.

The option-profile format:

A profile is a text file of `key=value` lines. `--profile`, `--lazpy-profile` and Python's profile argument all read it
by the same rules. `options=` pairs and `--opt` pass the same rule for one `key=value` line; a bad Python pair is
`ArgumentError` naming the key (a newline or trailing `\r` in a value is refused too).

1. Lines are split on `\n` only; one trailing `\r` is removed. A last line without a newline counts. Every line,
   comments included, is valid UTF-8 with no NUL byte, and no line starts with a BOM.
2. A line is at most 511 bytes (the newline excluded). A file has at most 4096 lines, comments and blank lines
   included. Going over either limit is an error, never a silent cut. Lines are checked in file order and the first
   error is reported; a 4097th line is reported as line 4097.
3. A line that is empty is skipped. A line whose first byte is `#` is a comment. A `#` anywhere else is part of the
   text.
4. Every other line is `key=value`, split at the first `=`. The key is not empty and has no space, tab or `=`. The
   value is everything after the `=`, as written: inner spaces are kept (`citra_is_new_3ds=New 3DS`), and it may be
   empty, in which case the host decides.
5. Nothing is trimmed. A line that starts or ends with a space or tab is an error. This includes an indented `#`.
6. Pairs are applied in file order, after the earlier sources: the lazpy profile, then the default (or given) profile,
   then `options=` / `--opt` in order. The later line wins, inside a file and across sources.
7. An unknown key, or a value outside the core's list, is refused by the host and never ignored. On the stock core a
   key that only our core has is unknown.
8. How errors show up:
   - Python: a bad line raises `ArgumentError("<path>:<line>: <reason>")` (`<path>:4097: more than 4096 lines` for a
     long file); an unreadable file raises `HostError`; an
     unknown key raises `ArgumentError` at boot.
   - azhost: a bad line or an unknown key prints `UsageError: <path> line N: <reason>` and exits 2; an unreadable file
     prints `IOError` and exits 6.

The tests in `tests/data/profile-cases/` (one `.txt` and one `.expect` per case) run through both parsers.

## 14a. Cheats and keyboard text

`Emulator(cheats=...)` and `run --cheats FILE` place a cheat file in Azahar's Gateway format before boot. The core loads
`<workdir>/sys/Azahar/cheats/<title id, 16 upper-case hex digits>.txt` when the game loads; a `.3dsx` has no program
id, so its file is `0000000000000000.txt` (a `.cia` or `.cxi` uses the title id of its NCCH header). `cheats=` is a
`Path` to a cheat file (copied as is behind our marker line, so it holds its own `[name]` and `*citra_enabled`
lines) or a list of code lines (one enabled cheat is written around them: `["0XXXXXXX YYYYYYYY"]` writes the word
`YYYYYYYY` at `XXXXXXXX`). A bare string is an `ArgumentError`.

- Our file starts with the comment `* libazahar-py cheats`. `<workdir>/sys/` is kept between runs, so with
  `cheats=None` (the default) our file from an earlier run is removed; a file without the marker is never touched, and
  a `RuntimeWarning` says so when it would have been replaced or removed.
- Cheats run about every 0.19 s of guest time (50,000,000 ticks), not every frame. With `state=`, a state load
  reconnects the cheat engine, so the cheat applies within a few frames after the load.
- After `reset()` an edited cheat file is not read again: the core keeps the loaded cheats for the same title id.
- The cheat folder is under the PC's `sys/` too; the Windows paths are run in the phase 11 PC deploy step.

**On and off while the app runs** (core lazpy.6; from 1.8.0). `emu.cheats` lists the loaded cheats:
`len()` and iteration give their names. `emu.cheats["name"]` (the first cheat of that name, else `KeyError`) or
`emu.cheats[0]` (from 0, else `IndexError`) is a `Cheat` with `index`, `name` and `enabled`, which you can set. The
cheat file is never written. A switch is not in a save state; the host sends it again after a load or a reset. A cheat
you switch off stops writing; what it already wrote stays. `emu.cheats` raises `StateError` in a Wireless link and may be
used inside a callback.

Tested on the real core (on a Mac and a Windows PC, with the test app): a cheat from a list of code lines wrote its word, and wrote no more
after `enabled = False`. Not tested there: `len()`, the names, picking by name, switching on again, the switch being sent
again after a load or reset, and the refusal in a Wireless link.

```python
from pathlib import Path
from libazahar import Emulator

with Emulator("app.3dsx", "runs/cheat", cheats=Path("cheats.txt")) as emu:
    emu.run(60)
    print(list(emu.cheats))
    emu.cheats[0].enabled = False
    emu.run(60)
```

`Emulator(keyboard_text=...)` and `run --keyboard-text TEXT` set the text the app's software keyboard returns. The
core answers every keyboard with the console's user name, so this sets that name: 1 to 10 characters (UTF-16 units),
else `ArgumentError`; it is refused together with `state=` (the state carries its own name). Python patches the name
block `0xA0000` of the config file (the system settings file `config` in the NAND's `00010017` save folder) in place; the
file is never deleted, because the core would draw a new random console id. In a fresh workdir the file does not
exist yet: Python boots once, closes, patches the file, and boots again. The first patch saves the original name
beside the file as `config.lazpy-orig`; a later run with `keyboard_text=None` restores it, so a default run sees
`AZAHAR` again. One text per boot; text the app's keyboard rejects leaves the app waiting, and the run's frame timeout
ends it.

`Emulator(username=...)` is the console's user name, the same field as `keyboard_text`: 1 to 10 characters, and passing
both is an `ArgumentError`. `Emulator(birthday=(month, day))` sets the console's birthday: a real date (29 February is
one). Neither works with `state=`. A fresh workdir boots twice for either, and a later run without them puts the
original back. (New in 1.7.0.)

```python
from libazahar import Emulator

with Emulator("app.3dsx", "runs/who", username="TESTER", birthday=(2, 29)) as emu:
    emu.run(60)
```

### Answering the software keyboard: `emu.keyboard`

`keyboard_text=` sets one name at boot. `emu.keyboard` types an answer of your choice into each keyboard the app opens,
with the button you choose, and says what the app asked for. It needs our core lazpy.15 (an older one raises
`NeedsLazpyCore`).

```python
with Emulator("app.3dsx", "runs/kbd") as emu:
    emu.keyboard.answer("RED")                      # the next keyboard: RED, then OK
    emu.keyboard.answer(button="cancel")            # the one after: cancelled
    emu.run(120)
    for row in emu.keyboard.asked:                  # what the app asked, oldest first
        print(row.frame, row.hint, row.max_length, row.text, row.button)
```

- `answer(text="", *, button="ok")` puts one answer in a line (up to 64 wait; `button` is `ok`, `cancel` or `middle`).
  Each keyboard takes one. An empty text gives today's answer (the console's user name), still noted in `asked`.
  `clear()` drops the waiting answers and empties `asked`. With nothing waiting, keyboards answer as before.
- A keyboard the app marks as a password one has its `text` and `initial` in `asked` as one `*` for each character. The
  recipe and `--set` hold the answer in clear, because a replay needs the text: treat those files as holding it.
- `asked` is a tuple of `Asked` rows: `frame`, `hint`, `buttons`, `submits`, `max_length`, `max_digits`, `must`,
  `forbidden`, `password`, `kind`, `multiline`, `initial`, `text`, `button`, `scripted`, `refused`, `app_said`. `missed`
  counts rows that no longer fit.
- **A refused answer stops the run.** When the keyboard's rules, or the app's own check, refuse an answer, the run ends
  with `stopped_by` `"keyboard"` and raises `libazahar.KeyboardError` (`error.result` is the run), for example
  `keyboard answer 2 "TOO LONG NAME": the app allows 8 characters`. The app never gets an answer nobody gave: the
  keyboard stays open. Give another answer and run on, or `clear()` to let it answer as it does without a script. Run
  on without doing either and the same error comes after one frame. A password is never written into the error.
- A new answer, or `clear()`, takes effect at the next frame: until one has run the keyboard still counts as waiting,
  and `save_state` is refused.
- While a refused keyboard waits no state can be saved (`StateError`), and `rewind=` leaves out that point. A state from
  the moment a keyboard is open, or while the app checks a text, does not load well.
- The line is not part of a save state: a load or a reset keeps it. `back()` and `live past` put it back where it was,
  and `asked` with it: openings after that frame are no longer listed.
- Command line: `run --keyboard-answer TEXT` (repeatable, always OK), or `run --set FRAME:answer:TEXT=ok|cancel|middle`
  and `--set FRAME:keyboard=clear`. A `TEXT` that is not printable, or starts with `"`, is written as a JSON string.
- Live session (protocol 17): `live keyboard NAME answer TEXT [--button cancel]`, `live keyboard NAME asked`,
  `live keyboard NAME clear`. The answers are lines of the recipe. A refusal is the reply of the `do` that ran into it,
  exit code 11, and the session goes on. `run` on such a recipe ends at the refusal.
- Nothing draws the keyboard on the screen, and in a Wireless link a refused answer does not raise: the link's run just
  says `stopped_by` `"keyboard"`.

## 15. Environment

Library and host (the last column says who reads it). Only this first table is part of the promise; the test and
build variables below may change in a minor release:
The defaults are those of a checkout. An installed package without one looks for the host, the core and MoltenVK in the
folder `python -m libazahar fetch` fills (section 1), and brings both option profiles itself.

| Variable | What it does | Default | Read by |
|---|---|---|---|
| `LAZ_ROOT` | the repo folder | the folder the package sits in | Python |
| `LAZ_HOST` | the host library | macOS: `<root>/build/libazhost.dylib`; Windows: `<root>/build/libazhost.dll` | Python |
| `LAZ_CORE` | the core | `<root>/dl/lazpy-core/azahar_lazpy_libretro.dylib` (Windows: `.dll`) | Python, `azhost` |
| `LAZ_MVK` | the Vulkan loader: MoltenVK on macOS | macOS: `<root>/dl/moltenvk/MoltenVK/MoltenVK/dynamic/dylib/macOS/libMoltenVK.dylib`; Windows: `vulkan-1.dll` from System32 | Python, host |
| `LAZ_PROFILE` | the option profile | `<root>/host/options-default.txt` | Python |
| `LAZ_LAZPY_PROFILE` | the extra options on our core: a file or `none` | `<root>/core/options-lazpy.txt` when present | Python |
| `LAZ_VK_DEVICE` | which Vulkan device the host uses: its index in the loader's list, or a part of its name (see below) | unset: the first device | host |
| `LAZ_MAX_INSTANCES` | the slot cap, 1 to 64 | 4 | Python |
| `LAZ_SLOT_DIR` | the slot lock folder | macOS: `~/Library/Caches/libazahar-py/slots`; Windows: `%LOCALAPPDATA%\libazahar-py\slots` | Python |
| `LAZ_SLOT_TIMEOUT` | seconds to wait for a slot; after 5 s, then every minute, a line on stderr says so and names the processes that last took the slots | 3600 | Python |
| `LAZ_FFMPEG` | the ffmpeg that `record` starts for video files (section 12j; new in 1.7.0) | the first on `PATH` | Python |
| `LAZ_PNG_LEVEL` | PNG compression, 0 to 9 (a bad value gives 1) | 1 | host |
| `LAZ_LOG_LEVEL` | `host.log` threshold: `debug`, `info`, `warn`, `error` (or 0 to 3) | `info` | host |
| `LAZ_LOG_RUNS` | `0`: no `batch frames=` line for a batch that ran all its frames, one sum line at close (section 7). `Emulator(log_runs=True or False)` wins over it. `LAZ_LOG_LEVEL=warn` hides the sum line too, and a worker that is killed or crashes writes none | unset: a line for every batch | host |
| `LAZ_ANY_CORE` | `1` accepts any core version | unset: only the stock core (`2126.2`, or `219d743` as Azahar's Windows build names it) and our core (`2126.2-lazpy.1` to `2126.2-lazpy.16`; this release's is `lazpy.16`) | host |
| `MVK_CONFIG_LOG_LEVEL` | MoltenVK's log level | 1 | host |
| `LAZ_STATE_ANY_APP` | `1` loads a state made with another build of the app | unset | host |

`LAZ_VK_DEVICE`: a value of digits only is always an index from 0, with no name fallback. A name part is matched with
the case ignored. No match is an `AZH_E_VULKAN` error at boot that names every device, never a silent fallback. The
choice goes to `host.log`, and to stderr when the variable is set or when more than one device exists.

Live sessions (section 2b), read by Python and by the holder (a session keeps the `LAZ_*` variables it was started
with):

| Variable | What it does | Default |
|---|---|---|
| `LAZ_LIVE_DIR` | the folder of all live sessions | macOS: `~/Library/Caches/libazahar-py/live`; Windows: `%LOCALAPPDATA%\libazahar-py\live` |
| `LAZ_LIVE_MAX` | live sessions allowed at once, 1 to 4 (`--max` wins) | 2 |
| `LAZ_LIVE_BRIEF` | `1` makes live replies short (as `--brief`) | unset |
| `LAZ_LOG_MAX_MB` | the most `host.log` may hold, in MB; past it no more core lines are written | 256 |
| `LAZ_CRASH_REPORT` | `1` keeps the system's crash window when a host or worker process crashes (macOS, Linux) | unset |
| `LAZ_LIVE_ALONE_FILE` | a path: while that file exists, `start` exits 13 (`PC reserved (ALONE)`) and a running session ends with reason `alone` once no call is running | unset |
| `LAZ_LIVE_ALONE_OK` | `1` lets the owner of the reservation in: `start` is allowed and the session is not ended for it | unset |
| `LAZ_LIVE_ALONE_S` | seconds between the holder's looks for the ALONE file | 30 |
| `LAZ_LIVE_IDLE_S` | idle seconds before a session ends; replaces `--idle` (a test seam) | unset |

Tests only: `LAZ_LIVE_TESTING=1` and `LAZ_LIVE_HOLDER_SNIPPET` (Python source that starts a stand-in holder), used by the
fast live tests. `LAZ_REQUIRE_EMULATOR=1` (a missing emulator fails instead of skipping) and `LAZ_STOCK_CORE` (a stock core
you downloaded; unset, the comparison tests skip), `LAZ_CORE_LAZPY1` (a lazpy.1 core, for the test that it still
boots), `LAZ_CORE_OLD` (a lazpy.2 core, for the tests that the lazpy.3 calls are refused on it), `LAZ_OPTIONAL_INPUTS`
(input names, such as `probe_app old_core source_app mic_gate`, whose tests skip even under `LAZ_REQUIRE_EMULATOR=1`; the CI runners
set it; `source_app` is the test app built from source, whose ELF and hooks the released app lacks). `LAZ_CORE` is the only variable the library reads to find a core.

Build and fetch time (the scripts' header comments are the reference):

| Variable | What it does | Default | Script |
|---|---|---|---|
| `LAZ_ROOT` | use this folder instead of the repo root (the same meaning as for the library; the old name `LAZPY_ROOT` still works in 1.x) | the repo root | `fetch.sh`, `build-core.sh`, `mkrelease.sh` |
| `LAZ_RELEASE_BASE` | where the release downloads come from; a `file://` folder works for a local release | the release page | `fetch.sh` |
| `LAZ_CORE_PIN` | the pin file | `core/PIN-nokeys` | `build-core.sh` |
| `LAZ_CORE_PATCHES` | the patch folder | `core/patches` | `build-core.sh` |
| `LAZ_CORE_LTO` | link-time optimisation | `ON` | `build-core.sh` |
| `LAZ_CORE_JOBS` | build jobs | 4 | `build-core.sh` |
| `LAZ_OPENSSL_PREFIX` | install prefix of the static OpenSSL | the pin's `OPENSSL_PREFIX` | `build-core.sh` |

## 15a. Windows differences

The 1.0 promise holds on Windows. These are the differences from macOS; nothing else in this guide changes.

| | macOS | Windows (x64) |
|---|---|---|
| Build | `make` with Xcode tools | `make` in the MSYS2 MINGW64 shell (the Makefile refuses the other MSYS2 shells), with MINGW64 gcc and a static zlib |
| Files | `libazhost.dylib`, `azhost`, `azahar_lazpy_libretro.dylib` | `libazhost.dll`, `azhost.exe`, `azahar_lazpy_libretro.dll` |
| Vulkan loader (`LAZ_MVK`) | MoltenVK, fetched by `fetch.sh` | `vulkan-1.dll` from System32. A GPU driver with Vulkan is required; nothing Vulkan is shipped |
| `LoadWarning` | can be raised | never raised |
| Worker priority | a nice value | BELOW_NORMAL |
| Slot folder (`LAZ_SLOT_DIR`) | `~/Library/Caches/libazahar-py/slots` | `%LOCALAPPDATA%\libazahar-py\slots`; `Slot.fd` is a HANDLE |
| `doctor`: who holds a slot | `lsof` | the Restart Manager (from 1.7.0; v1.6.0 prints `unknown`) |
| Paths | any | ASCII only and under 260 characters: clone into a short path such as `C:\src` |
| SD folder names | follows the volume | case-insensitive |
| `runs/` behind a junction | n/a | not supported |
| Savestates between macOS and Windows | a Windows state is refused (expected; not run) | a macOS state is refused (checked on Windows): `StateError` "the core refused the state", and `host.log` gives the reason, "incompatible native format - size of long" (Azahar's boost archives store `long`, 8 bytes on macOS and 4 on Windows). Make states on the system that loads them |
| The guest's HTTPS (CA file) | Homebrew's `openssl@3` paths | the compiled-in OPENSSLDIR is `C:/Program Files/Common Files/SSL` (since v1.2.0; v1.1.0's was not a usable Windows path); nothing is installed there, so none unless you put `cert.pem` there (not tested) |
| States from the v1.1.0 Windows core | n/a (the macOS core is unchanged) | may not load: v1.2.0's Windows core is a new build. Make new states |
| Live session: how the holder starts (section 2b) | a double spawn: a short helper starts the holder in its own session, then exits (`posix-double-spawn`) | route a (`win-a-breakaway`, the default): the base `python.exe` with breakaway-from-job, detached, new process group and below-normal priority, so the holder leaves the job an ssh login puts its children in and has no console. `LAZ_LIVE_ROUTE=b` (`win-b-wmi`) starts `pythonw.exe` through WMI instead, as a child of the WMI service. No fallback on an error: if route a is refused, the error says to set `LAZ_LIVE_ROUTE=b`. GitHub's Windows runners refuse it (their job forbids breakaway), so CI sets `LAZ_LIVE_ROUTE=b`. The route used is `route` in `ready.json` and `live list` |
| Live session: the control channel | an AF_UNIX socket in the session folder | a named pipe `\\.\pipe\libazahar-live-<NAME>-<16 random hex>`, opened as the first instance (a squatted name fails the boot) and guarded by the session's key |
| Live session folder access | mode 0700 | `icacls` removes inheritance and grants full control to the current user alone (by SID); the live root is protected once (marker `.protected`) so `slots/`, the claim and lock files and every new folder inherit it, and each session folder is protected while still empty, before any file is made in it; if that fails the start is exit 13 and the empty folder is removed |
| Live session memory check | none | a start needs free RAM of at least 2 GB plus 0.9 GB per live session (those running and this one), and on Windows also free commit headroom of at least 2 GB plus 1.4 GB (measured with the test app: about 1.3 GB while running, about 1.1 GB more for a moment while a state is saved); otherwise exit 13 "free RAM x GB, need y GB" or "commit headroom x GB, need y GB (free RAM z GB): close programs that use much virtual memory" |
| Live session SD files | a file above `--link-min` is cloned (copy-on-write) | the file is a hard link (the report says `linked`), so an app that writes to a `--sd-link` file or to a hard-linked seed file changes the original; change the source while the session runs and the session ends with `sd-link-modified`. Keep the seed on the same drive as the session folder |
| `LAZ_LIVE_ALONE_FILE` (a reserved machine) | the file ends and refuses sessions | the same; a deployment sets it in its launcher's environment file |

No windows: the worker and `azhost.exe` create no top-level window, hidden ones included. A live test on Windows lists
every top-level window of the desktop during a run and finds none that belongs to the worker. The test first makes a
hidden window of its own and requires the list to hold it, so an empty list cannot pass. Whether a run can take the
focus is not yet checked: that test needs a logged-in desktop, and over SSH it skips.

### From a Mac over ssh

A Windows machine that runs live sessions can be driven from another computer with `tools/live_remote.py` (standard
library only; run it as `python3 -I tools/live_remote.py`). It reads a JSON config (`--config FILE` or the
`LAZ_LIVE_REMOTE` variable) with the ssh and scp command lines, the Windows machine's `python.exe`, the launcher
`live_pc.py` and the live folder. Each verb is one ssh call that runs `live VERB ...` there and ends with
`exit $LASTEXITCODE`; the program prints the one JSON object the call returned and exits with its `exit_code`. The
code comes from the JSON because a bare exit code reaches the caller as 1 through PowerShell. `do NAME STEPS` sends
the steps base64-encoded (`--b64`), never on stdin (PowerShell adds a byte-order mark and a newline to piped text). The
shots come back inside the JSON; the tool writes them to `--out/NAME/` and puts those paths in the reply. `--route b`
sets `LAZ_LIVE_ROUTE=b` for that call. With `--embed none` the reply has no image data, so one scp call fetches the
shots into `--out/NAME/` and the reply's `top` / `bottom` become those local paths (`top_remote` / `bottom_remote` keep
the PC paths; a failed scp keeps the PC paths and adds `fetch_error`). `-h` or `--help` among the arguments prints the
PC's own help text and exits 0. A reply with no JSON is exit 13 with class `RemoteError` and the tail of
ssh's output. `put LOCAL...` uploads files or folders (an app, an `--sd-seed` folder) into the live folder's `inbox/`
under a content-hash name and prints their paths on the Windows machine, to use in `start`. `copy-sd NAME REL DEST`
copies a file out of the session's SD card to the Windows machine's `pull/NAME/` and then to DEST here. An argument
may not hold a double quote (it cannot cross the ssh shell), may not be empty, and may not hold a space and end in a backslash (PowerShell 5.1 drops or mangles those; exit 2 before any ssh call); steps are exempt because they travel as base64.
`tools/win/stage_live.py` makes and installs the code folder the launcher runs from (`stage`, then `install` with the
two DLLs' hashes; a mismatch changes nothing and is exit 13).

Windows has no lazpy.1 core: the Windows core is lazpy.2. The limits of what was tested are in `STATUS.md`: one PC,
Windows 10, an NVIDIA GPU. Windows 11 and AMD and Intel GPUs are untested.

## 16. The two cores

| | Our core | Azahar's own core (stock) |
|---|---|---|
| Where it comes from | our release (`sh tools/fetch.sh --lazpy-core`) or `tools/build-core.sh` | Azahar's releases page, by hand, for comparisons |
| Input, shots, SD files, savestates | yes | yes |
| Guest memory, the watch list (`emu.memory`, `watch=`) | yes | `NeedsLazpyCore` |
| Debug-text stop (`debug_text=`) | yes | `NeedsLazpyCore` |
| Thread registers (`emu.threads()`) | lazpy.2 only (lazpy.1: `NeedsLazpyCore`) | `NeedsLazpyCore` |
| Lid, battery, POWER, 3D slider, steps, cycles (section 12o) | lazpy.6 (older: `NeedsLazpyCore`) | `NeedsLazpyCore` |
| Voices, textures, physical memory, cheat switches (sections 12p, 14a) | lazpy.6 (older: `NeedsLazpyCore`) | `NeedsLazpyCore` |
| Call log, draw list (sections 12u, 12v) | lazpy.7 (older: `NeedsLazpyCore`) | `NeedsLazpyCore` |
| Which code ran, busy ticks (sections 12w, 22) | lazpy.9 (older: `NeedsLazpyCore`) | `NeedsLazpyCore` |
| Exact repeats | yes (gated) | no: recorded as a difference only |
| Poll-exact movies | our core exports it; the host and Python do not use it | no |
| Option profile | `core/options-lazpy.txt` first (section 14) | the default profile only |

States move between the two cores both ways in the gate, but a state may not load across core versions. v1.6.0's host
refuses a lazpy.6 core.
A state written on lazpy.5 loads on lazpy.6 and the other way round, with the same frame count and screens 120 frames on
(tested on a Mac with the test app, lid open, no control set). A state saved while the app sleeps is another matter
(section 12o). That v1.6.0's host refuses lazpy.6 comes from its list of versions and is not tested. v1.8.0's host refuses a lazpy.7
core, for the same reason. v1.9.0's host refuses a lazpy.8 core in the same way, and v1.14.0's host a lazpy.9 core.
A state saved on lazpy.8 loads on lazpy.9 and the other way round, with the same screens 30 and 60 frames on (tested on
a Mac with the test app on the New 3DS model, one state each way).

## 17. Getting our core

The release: `sh tools/fetch.sh --lazpy-core` puts it at `dl/lazpy-core/azahar_lazpy_libretro.dylib`, the default path,
so no `LAZ_CORE` is needed. Or build it: `nice -n 10 tools/build-core.sh --detach` (15 to 90 minutes; the exit code
lands in `build-core/build.exit`, the log in `build-core/build.log`), then set
`LAZ_CORE=build-core/azahar_lazpy_libretro.dylib`. The build needs a static OpenSSL at the version in `core/PIN`
(3.6.5). Homebrew ships only its current `openssl@3`. If that is 3.6.5, the build finds it. If not, build 3.6.5 from
`openssl-3.6.5.tar.gz` (a release asset; the recipe in `core/OPENSSL.md` is not tested by this project) and set
`LAZ_OPENSSL_PREFIX` to its install prefix. The build starts from our stripped source asset (`core/PIN-nokeys`, the
default); to start from Azahar's original tarball instead, set `LAZ_CORE_PIN=core/PIN`. `core/README.md` lists the
patches; `core/OPENSSL.md` covers OpenSSL. The core needs macOS 15 or later (core lazpy.2's header says 15.0; the
lazpy.1 header said 11.0, although its OpenSSL already needed 15). An older lazpy core
loads too; a call it does not have raises `NeedsLazpyCore`, which names the core it needs.

The core of 1.15.0 is lazpy.9. Use the host and the Python package of the same release with it.

The core of 1.10.0 is lazpy.8. Use the host and the Python package of the same release with it. It adds no call to lazpy.7.
The calls new in lazpy.7 have been tried on a Mac and one Windows PC.
Core lazpy.6, the core of 1.8.0, was tested on a Mac and one Windows PC with this project's own test apps; no real 3DS. On Linux it was built and
run in CI only, without its new calls.

## 18. Contributors

`.venv/bin/pip install pytest numpy` (the tests import numpy), then `.venv/bin/python -m pytest -q tests/python -m "not slow"` (the fast set needs no
emulator). The full set needs our core and the test app: `LAZ_REQUIRE_EMULATOR=1 .venv/bin/python -m pytest -q
tests/python`. On Windows use `.venv/Scripts/` for `.venv/bin/`. `make check` runs the rest (on Windows it also
needs `mingw-w64-x86_64-clang` from pacman). To compare with Azahar's own core, download Azahar's libretro core for
macOS from Azahar's releases page yourself and set `LAZ_STOCK_CORE` to the file. Tests that compare the two cores skip
without it. To run your own app in GitHub Actions, see `docs/CI.md`. Build the test app with the line in the README (`make testapp` needs `DEVKITPRO` and `DEVKITARM` set and
devkitARM first in `PATH`).

## 18a. Which of your own helpers can go

**Take the old helper out first**: one that replaces `save_state` with a function of the path alone breaks the new
`leave_links_out` option. The calls below are from 1.11.0.

| Your helper | Use instead |
|---|---|
| functions that press a button and wait | `emu.do("press A 5; wait 25")`, repeated as `emu.do("press A 5; wait 25; " * 10)` (section 2b) |
| code that keeps a copy of the game file out of your states | `Emulator(sd_links=...)` and `save_state(path, leave_links_out=True)` (section 10) |
| work-arounds for the C-stick | the step `cstick X Y N` in `emu.do`, or a `CStick` item in `run(inputs=...)` (section 6a) |
| long fixed waits for a save to be written | the step `until FILE TEXT N`, last in `emu.do`, or `run_until` (section 3) |
| prepared console ID and MAC files | `Emulator(fixed_ids=True)` (section 10a) |
| a script that makes your test states again after a rebuild (from 1.12.0) | a state library: `states make FILE` and `StateLibrary(FILE).path(name, make=True)` (section 10) |
| a file on the SD card or a memory write that only tells a `.3dsx` app what to do at start (from 1.12.0) | `Emulator(args=[...])`, when the app reads `argv` (section 10a) |

## 19. Troubleshooting

- `BootError: cannot load core <path>: dlopen(...) ... (no such file)`: no core at that path. Run
  `sh tools/fetch.sh --lazpy-core`, or set `LAZ_CORE` to a core file.
- A host library or MoltenVK not found: run `make`, or `sh tools/fetch.sh --moltenvk`; check `LAZ_ROOT`, `LAZ_HOST` and
  `LAZ_MVK`.
- A dylib you downloaded with a browser is quarantined: `xattr -d com.apple.quarantine <file>` (`curl` sets none).
- `make testapp` stops with "Set DEVKITARM": set `DEVKITPRO` and `DEVKITARM` and put devkitARM first in `PATH`;
  Homebrew's arm gcc gives other results.
- `SlotTimeout`: other instances hold every slot. Look in the slot folder (`LAZ_SLOT_DIR`), or raise
  `LAZ_MAX_INSTANCES` if the machine can take it.
- A `LoadWarning`: other sessions' emulators share the machine; wait, or run fewer instances.
- `HostTimeout` in the first frames: shader compiles. Raise `boot_timeout` (default 300 s).
- A hang inside one frame never reaches `wall_limit` (it is checked between frames) and the heartbeat is the only
  watch, so a script that must not hang inside one frame relies on the heartbeat `timeout`, which does catch it. An
  `azhost` run needs an outer limit of your own: `timeout` (coreutils; `gtimeout` on macOS with Homebrew coreutils), a
  `subprocess.run(..., timeout=)` wrapper, or PowerShell `Wait-Process -Timeout` on Windows. (Windows' own `timeout`
  command only waits.)
- The core refuses to load on macOS older than 15.
- Windows: a boot error naming `vulkan-1.dll` means no Vulkan driver is installed; install the GPU maker's current driver.
  A path error at start usually means a long or non-ASCII folder: clone into `C:\src`.
- The guest never sees the picture or the tag: it has not opened the camera or the reader yet (`nfc_state()` says `off`).
  That is not an error. A tag that comes back unchanged was never written by the guest.
- No sound (the app's sound library fails to start, captured audio is empty): libctru looks for `3ds/dspfirm.cdc` on the
  SD card. Any small made-up file there lets it start, since the core's DSP does not run it (put it in your `sd_seed`;
  `tests/python/dsp_component.py` writes one). Never take or share a console's own file.

**Find a hang.** In a live session with `--elf`: `do 'wait 60'`, then `where`; `threads[0]` is the main thread, with its
function and `backtrace` lines. Run more frames and ask again: the same function and no progress is a hang. `run`
with a `--frames` limit, or `until` in `do`, ends a wait that never comes.

**Find a crash.** Start with `--elf` and `--keep`. The `do` that crashes answers exit 11 with `error.class`
`GuestError` (the message has the type, the address and the function), or `stopped_by` `fault` with `fault.function`,
`fault.pc_hex` and `fault.addr`. `host.log` in the session folder has the whole report. In Python, `GuestError` has
`.where`, `.pc` and `.thread`.

Errors by their opening text. Each line is the start of `str(error)`; every error raised once the worker has started ends with the
`host.log` and newest-shot line (section 8), so look at the log first.

| The error starts with | Class | Meaning and next step |
|---|---|---|
| `cannot load core` | `BootError` | No core at that path: fetch our core or set `LAZ_CORE`. |
| `core ... is missing` | `BootError` | The same, found before the worker started. |
| `<call> timed out after N s (last guest message: ...)` | `HostTimeout` | No new frame for N s; the worker was killed. In the first frames raise `boot_timeout`. |
| `no libazahar slot free after` | `SlotTimeout` | Other instances hold every slot (`LAZ_SLOT_DIR`, `LAZ_MAX_INSTANCES`). |
| `the worker died (signal N)` or `(exit code N)` | `HostCrashed` | Read the `host.log` and `worker.err` tails in the text. |
| `the guest stopped with a fatal error` or the guest's own message | `GuestError` | A guest crash; `.result` holds the batch while the Emulator is open. |
| `the guest exited during <call>` | `HostError` | A guest exit outside `run`. |
| `the emulator is closed` | `HostError` | A call after `close()`, a dead worker or a guest exit. |
| `cannot load the host` | `HostError` | The host library is missing or its ABI differs: run `make`, check `LAZ_HOST`. |
| `guest memory 0x...: a page is unmapped` | `GuestMemoryError` | An unmapped guest page; the write changed nothing. |
| `host library ... not found` | `HostError` | Raised in the caller before any worker: run `make`, check `LAZ_ROOT` and `LAZ_HOST`. |
| `cannot make the working folder` | `HostError` | The `workdir` could not be created: check the path and its rights. |
| `cannot read the option profile` | `HostError` | `LAZ_PROFILE` or the profile file is unreadable (section 14). |
| a bad argument, such as a frame outside the range or an address | `ArgumentError` | Also a `ValueError`. Fix the call; a profile line that breaks the format names its file and line. |
| `... needs the libazahar core (this core is stock)` | `NeedsLazpyCore` | The call needs our core: section 17, or set `LAZ_CORE`. |
| `camera / nfc needs core lazpy.5` | `NeedsLazpyCore` | An older core, or Azahar's own: fetch ours (section 17) or set `LAZ_CORE`. |
| `<file> is not a PNG`, or a PNG that is 16-bit, interlaced or over 2048 | `ArgumentError` | Save the picture as an 8-bit PNG that is not interlaced, at most 2048x2048 (section 12e). |
| `unknown camera`, or one lens given twice at boot | `ArgumentError` | Use the names in the text (section 12e). |
| a `camera=` or `nfc=` frame outside the batch, or not in rising order | `ArgumentError` | Nothing has run: fix the list. |
| `a tag file is 540 bytes, this has N` | `ArgumentError` | Another kind of file; it is neither padded nor cut. |
| `not a plain (unencrypted) tag file` | `ArgumentError` | Only the plain layout is read, and this project has no keys. Make a test tag (section 12f). |
| `a tag is on the reader: nfc_remove() first` | `StateError` | Take the first tag off; also raised by `nfc=` with a state that holds one. |
| `no tag on the reader` | `StateError` | `nfc_remove` or `nfc_read` with an empty reader; a `reset()` empties it. |
| `a frame is open: run on first` | `StateError` | A debug stop ended the batch inside a frame (`RunResult.frame_open`): call `run` once, then change it. |
| `frame N:` and one of the texts above | as above | A change in a `run` list was refused at that frame; the frames before it have run (sections 12e, 12f). |
| `<verb> needs live protocol 8: restart the session` | `ArgumentError` | The live session runs older code: stop it and start it again (section 2b). |
| `copy N already has local wireless open` | `StateError` | The app opened wireless before the join: join first (section 12g). |
| `this copy is in a Wireless group` | `StateError` | Use `link.run`, or `link.close()` before you run, save, load or reset one copy (section 12g). |
| `wireless: copy N sent more than 512 packets` or `8 MiB in one step` | `HostError` | The app floods the link; the link has ended. Close it and fix the app (section 12g). |
| `<call> inside a callback` | `StateError` | Call it after `run()` has returned (section 12h). |
| `a recording is already running` | `StateError` | Call the first recording's `stop()`. |
| `<file> is encrypted` | `BootError` | Only unencrypted homebrew runs; there are no keys here (section 12m). |
| `<file> is damaged:` | `ArgumentError` | The `.cxi`, `.cia` or patch is broken or cut short: build or copy it again. |
| `<file> is neither an IPS nor a BPS file` | `ArgumentError` | `patch=` takes one of the two, known by its first bytes. |
| `This patch was made for a different file` | `ArgumentError` | A BPS names its source: apply it to that file, or make the patch again. |
| `mods= needs a .cxi or .cia` | `ArgumentError` | Replaced files need one of the two; for other apps use `patch=`. |
| `<folder> would add files to the app that a state cannot see` | `ArgumentError` | Remove the folder or file it names, or boot without `patch=` and `mods=` (section 12m). |
| `cannot prepare <app>:` | `HostError` | The copy could not be read or written: check the disk space and the rights of the path named. |
| `record(): no ffmpeg found` | `HostError` | Install ffmpeg, name it with `ffmpeg=` or `LAZ_FFMPEG`, or record a `.png`. |
| `the recording failed` | `HostError` | ffmpeg or the disk failed; the text quotes it (section 12j). |
| `unfreeze: nothing is frozen at` | `ArgumentError` | That address is not frozen; `unfreeze()` ends all. |
| `session NAME crashed: its process ended` | `HostError` | The live session died while you waited: read `holder.log` and start it again. |
| a savestate message | `StateError` | The state could not be saved, read or restored (section 10). |

## 20. API reference

One line per name in `libazahar.__all__`. Units: seconds in Python, frames are guest VBlanks.

- `ScreenIs(path, *, screen="top", box=None, max_delta=0, max_pixels=0)`: a screen looks like a stored PNG; `look(emu)` returns `(met, last)` (section 12zc). `Waited(met, frames, result, last)`: what `wait_until` returns. `VarPlace(addr, size, type)`: what `emu.vars.at(path)` returns (section 12zb).
- `Thumb(rest=(0, 0), jitter=0, reach=None, seed=0, cstick=None)`: a pad that is not perfect, for the property `Emulator.thumb` and `session.thumb`; `Thumb.read(file, name)` reads your pad file; frozen (section 12za).
- `stick_path(rows_or_file, start=1)`: a stick path as `(frame, Circle)` and `(frame, CStick)` pairs for `run(inputs=)` (section 2b, The stick path).
- `Emulator(app, workdir, *, sd_seed, state, core, options, timeout, boot_timeout, fresh_sd, elf, cheats, keyboard_text, motion, stereo, mic, home, exact_watch, camera, nfc, username, birthday, patch, mods, rewind, calls, sd_links, fixed_ids, args, model, speedup, log_runs)`: one headless instance in its own worker process. Context manager; `close()` may be called twice. `model` (`"old"`, `"new"` or None) and the property `model` choose and say the console; `libazahar.MODELS` and `libazahar.state_model(path)` (section 10d; from 1.14.0). `speedup` (True or False) is the New 3DS's fast mode (section 10d). `cheats` (a `Path` to a cheat file or a list of code lines; a bare string is refused) and `keyboard_text` (the console name the software keyboard returns, at most 10 characters; refused with `state=`) are set at boot (section 14a). `camera` (a picture, or a dict of them by lens name; section 12e) and `nfc` (a tag as bytes or a path; section 12f) are there before the first frame. `args` (a list of strings) is a libctru `.3dsx` app's `argv` behind its own name (section 10a; from 1.12.0). `speedup`, `strict` and `times` (`"sd"`, `"calls"`, `"cpu"`, `"draw"`, or several of them): section 10d, fixed at boot. `log_runs=False` leaves out the line of each full batch in `host.log` (section 7); None (the default) leaves `LAZ_LOG_RUNS` as it is.
  - `app`, `workdir`: read-only `Path` properties. `timeout` (no-progress limit, default 30 s) and `boot_timeout` (default 300 s) may be set at any time.
  - `sd`: the emulated SD folder. `pid`: the worker's process id. `closed`: True after `close()`, a dead worker or a guest exit. `frame_total`: frames since boot. `memory`: guest memory (our core only). `symbols`: the ELF's symbols by name (read-only, empty without an ELF); `elf=` is a path, and an explicit one that cannot be read raises `ArgumentError` before the worker starts. `watch=` entries and `memory` addresses take a symbol name (section 12a).
  - `memory_use()` returns a `MemoryUse`; `watch_memory(every=60)` returns a watch with `result` (a `MemoryResult`) and `stop()` (section 12zf); they need `elf=`.
  - `vars`: the app's variables by their C names (`vars[path]`, `vars[path] = value`, `at(path)`, `names(pattern)`); `wait_until(check, frames, *, every=1, **run_options)` returns a `Waited` (section 12zb).
  - `do(text, *, audio=False, exact_inputs=False, stop_on_fault=False)`: run the step language of `live do` and return a `RunResult` (section 2b; from 1.11.0).
  - `run(frames, *, ...)`, `run_until(file, text, max_frames, *, ...)`, `run_frame()` (one frame): return a `RunResult`. `run` and `run_until` take `camera=` (items `(frame, picture)` or `(frame, picture, which)`) and `nfc=` (items `(frame, tag)`): changes made before those frames of the batch, None for black or for taking the tag off.
  - `on_frame(fn, *, every=1)`, `on_stop(fn)`, `on_log(fn, *, every=30)`, `on_save_written(fn, *, every=30)`: callbacks, each returns a `Hook`; `stop_run()` ends a run from inside one (section 12h). `username` and `birthday=(month, day)`: section 14a. (These and the next two lines are new in 1.7.0.)
  - `press(*keys)`, `release(*keys)`, the property `keys`; `freeze(target, value, *, size=4)` returns a `Hook`, `unfreeze(target=None)` (section 12i).
  - `patch=`, `mods=` and the property `save_dir` (a `Path` or None): an app patched or with replaced files, in a copy (section 12m; new in 1.7.0).
  - `record(path, *, screens="both", every=1, audio=True, ffmpeg=None, timeout=30.0)` returns a `Recording` (section 12j).
  - `smooth(box, small=None, max_shift=16)` returns a `Smoothing` (section 12z).
  - `close_lid()`, `open_lid()`, the property `lid`; `set_battery(level=None, *, charging=None, adapter=None)`, `battery`; `press_power()`; `set_slider(value)`, `slider`; `set_steps(total, *, per_hour=0)`; `cycles`; all need core lazpy.6 (section 12o; from 1.8.0).
  - `voices`, `gpu` (section 12p) and `cheats` (section 14a): core lazpy.6; from 1.8.0.
  - `cover`: `start()`, `stop()`, `functions()`, `outside()`, `save(file, name)`, `record(file, name)`; core lazpy.9 (section 12w; from 1.15.0); `lcov(path)` needs core lazpy.16. `libazahar.Cover.full_run(file)` needs no emulator.
  - `keyboard`: `answer(text="", *, button="ok")`, `clear()`, `asked`, `missed`; `libazahar.KeyboardError` (beside `GuestError`; exit code 11) when an answer is refused (section 14a).
  - `sd_fault(kind, *, after=0, code=None)`: `"full"`, `"write"`, `"locked"`, `"out"` or None (section 12y).
  - `hot`: `start()`, `stop()`, `spots()`, `frames`, `table(rows)`, `saved()`, `save(path)` (section 22); these three need core lazpy.15.
  - `set_camera(picture, which="all")`: the picture the guest's cameras show from now on, None is black (section 12e).
  - `nfc_place(tag)`; `nfc_remove()` and `nfc_read()` return the tag's bytes; `nfc_state()` returns an `NfcState`; `nfc_wait_searching(max_frames=600)` runs until the guest searches and returns the frames it ran (section 12f). They and `set_camera` need core lazpy.5.
  - `set_input(buttons, touch, circle, cstick, motion)`, `set_keys(raw)`: change the held input now. `motion=Motion(...)` sets the held sensors (section 6b).
  - `paced(frames=None)` returns an iterator that runs one frame a step at the console's speed, with `result`, `waits_missed` and `lost` (section 3).
  - `screens(out=None)`: both screens as read-only arrays (or `bytes`), or copied into your pair of buffers (section 9). `shot(prefix)`: save both screens as PNG, returns two `Path` (three under `stereo=True`, the third is `<prefix>_right.png`).
  - `right_eye()`: the right eye as a `(240, 400, 4)` uint8 copy; `stereo=True` only, else `ArgumentError`. An earlier `screens()` array then shows the right eye; copy it first.
  - `save_raw_state(timeout=None)` returns the state as `bytes` (no files, no SD copy); `load_raw_state(data, timeout=None)` restores it: the same app only, frame counters back to the saved ones, a refused buffer raises `StateError` and leaves the guest as it was (section 10b).
  - `save_state(path, timeout=None, *, thumbnail=False, leave_links_out=False)` returns a `SaveInfo` (section 10; `sd_links=` and `leave_links_out` from 1.11.0); `load_state(path, timeout=None)`; `threads()` returns a tuple of `ThreadInfo` (our core only).
  - `set_mic(wav)`, `mic_info()`: swap the microphone feed (`None` is silence) and read its counters; both need `mic=` at boot to do anything (section 12c). `MicInfo`: `delivered`, `due`, `state`, `bytes`.
  - `regs(tid=None)` returns `Registers`; `set_reg(index, value, tid=None)`; `step(n=1)` returns `StopInfo`; `breakpoints` (`add`, `remove`, `clear`, `len`, iteration) and `watchpoints` (`add(target, length=4, kind="w")`, `remove`, `clear`, iteration); all need core lazpy.4 (section 12d). `home=True` accepts `Buttons.HOME`; `exact_watch=True` makes a watch stop report the accessing instruction.
  - `call_stops` (`add`, `remove`, `clear`, `len`, iteration; section 12d), `atomics()` returns `BadAtomics` and `align_stop=True` (section 10f): core lazpy.16.
  - `disasm(target=None, count=10, *, thumb=None)` returns `Instruction`s, `backtrace(tid=None, *, limit=64)` returns `Frame`s (section 12k); `gdb_server(port=0)` returns a `GdbServer` (section 12l).
  - `reset()`: the core's own reset (section 10b); waits up to `boot_timeout`; frame counters keep counting; a shot before the next frame raises `HostError`; a failed reload raises `BootError` and ends the instance.
  - `running`, `suspended`, `resume_app()`, `close_app(frames=600)`, `set_net(mode)`; arguments `after_end=`, `home="hold"`, `net=`, `app_memory=` (section 10e).
  - `count_pictures()`: a count of the new pictures of each screen (`frames`, `top`, `bottom`, `longest_top`, `longest_bottom`, `cuts`, `stop()`; context manager; section 9).
  - `card_work`: the file service's counts since the boot (section 12zd); `watch_threads(seconds=2.0)`: a thread that is ready and gets no time (section 12ze).
  - `stats()`: a `Stats` snapshot. `close()`: stop the worker.
- `Pool(n, app, root, **emulator_kwargs)`: `submit`, `map`, `close`; section 13.
- `StateLibrary(file, app=None, folder=None, model=None, speedup=False, strict=False, times=None)` (`speedup`, `strict`, `times` and the properties of the same names: section 10d): the states of one INI file (section 10, "A library of states"; from 1.12.0; `model` and the property `model`: section 10d, from 1.14.0). `app` (a read-only `Path`); `status()` returns a tuple of `StateStatus` in file order (`name`, `shows`, `parent`, `fresh`, `why`, `path`, `picture`, `made`; `picture` and `made` are None until the state was made); `make(names=None, *, force=False, report=None)` returns a tuple of `MadeState` (`name`, `result`: `made`, `fresh`, `failed` or `skipped`, `why`, `seconds`, `picture_changed`), and `report` is called with each; `path(name, make=False)` returns the state file. `StateStatus` and `MadeState` are in `libazahar.library`; their fields are under the 1.x promise (fields may be added, none renamed or removed).
- `Wireless(copies, *, step=1)`: a local wireless link between 2 to 8 open copies; `Wireless.open(app, workdirs, *, each, step, **emulator_kwargs)` boots and joins them. `copies`, `run(frames, *, inputs, shots, timeout)` (`inputs` and `shots` are dicts keyed by copy; `timeout` is as in `Emulator.run`), `close()`; context manager; needs core lazpy.5 (section 12g).
- `WirelessResult`: what one `Wireless.run` did: `frames` (whole steps), `stopped_by`, `stopped` (a copy's index or None), `packets` (a tuple of `(frame, copy, bytes)` in delivery order, `copy` the sender), `shots` (`shots[copy][frame]` is a `Shot`).
- `Buttons`: the button bits (libctru names plus `UP`, `DOWN`, `LEFT`, `RIGHT`); a value is the whole held mask. `Touch(x, y)` and `Touch.up`: the touch point; `Circle(x, y)`: the circle pad; `CStick(x, y)`: the C-stick; `Motion(accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z)`: accelerometer in milli-g (lying flat `accel_z=-1000`, the default) and gyroscope in milli-degrees per second, held until changed, reaches the guest only with `Emulator(motion=True)`; the accel is exact, the gyro is scaled by the core from the host's frame time (section 6b); `MemoryFault`: `addr`, `pc` (approximate), `kind`, `size`, `frame`, `count`. `Buttons.HOME` (`1 << 12`) needs `Emulator(home=True)`.
- `RunResult`: what one batch did (`frames`, `stopped_by`, `first_frame`, `last_frame`, `frame_total`, `vblanks`, `wall_s` in seconds, `message`, `shots`, `watch`, `frame_open` (1 when a debug stop ended the batch inside frame `frames + 1`, else 0), `fault` (a `MemoryFault` or None), `stop` (a `StopInfo` on a breakpoint, watchpoint or thread-switch stop, else None), `audio` and `audio_rate` (section 12b; `audio` is not compared)); `sound()` returns the `SoundResult` of that audio (section 12zg). `"callback"`, `"closed"` and `"interrupt"` are new (section 7). New `stopped_by` values may be added; callers must accept unknown ones.
- `MemoryUse`, `MemoryResult`: what `memory_use` and a memory watch give (section 12zf). `SoundResult`: what `sound()` and `libazahar.sound_of(results)` give (section 12zg).
- `Shot`: `frame` (batch frame), `top` and `bottom` (`Path`), `frame_total` (frames since boot), `right` (`Path` of the right eye under `stereo=True`, else None).
- `WatchRow`: one row of a watch list: `frame`, `status`, `data` (one `bytes` per entry), and `u32(entry, word)`.
- `title_info(app)` returns a `TitleInfo` (`path`, `kind` 3dsx/cia/ncch/ncsd, `short_title`, `long_title`, `publisher`, `title_id`, `product_code`; `as_dict()`) read from the file alone, no boot (section 2a "info"). `Emulator.title` gives the same for the running app.
- `Memory`: the type of `Emulator.memory`, exported for type hints; users never construct it. `read`, `write`, `u8` to `u64`, `s8` to `s64`, `write_u8` to `write_u64`, `raw_read`, `raw_write`; `domains()` (a tuple of `Domain`), `domain(name)`, `search(value, *, width, domain, limit, align)` returns `SearchResults` (section 12a).
- `StopInfo`: `reason` (`"breakpoint"`, `"watchpoint"`, `"thread_switch"`, or `"frames"` from `step`), `addr`, `value`, `size`, `pc`, `pc_exact`, `tid`; frozen. `Registers`: `r` (16), `cpsr`, `fpscr`, `fpexc`, `vfp` (64), `tid`, property `pc`; frozen (section 12d).
- `Domain`: one guest memory domain (a named tuple): `name`, `base`, `size`.
- `SearchResults`: what `Memory.search` found: `addresses`, `values()`, `width`, `truncated`, `bytes_scanned`, `len()` and iteration; `narrow(mode, value=None)` keeps the addresses that are `changed`, `unchanged`, `increased`, `decreased` or `equal` to `value` and returns itself.
- `SaveInfo`: `path` (`Path`), `k` (guest VBlanks the save's drain ran; a state "at frame N" is at N + k), `frame_total`, `thumbnail` (the PNG's `Path`, or None).
- `Hook`: one callback or freeze; `remove()` (safe to call twice); context manager (sections 12h, 12i; new in 1.7.0).
- `Rewind`: the options of `Emulator(rewind=...)`: `every`, `keep`, `max_mb`; frozen (section 12n; new in 1.7.0). `emu.back(n)`, the properties `rewind_range` and `recorded_from` and `recorded_inputs()` go with it.
- `Recording`: a running recording; `path`, `audio_path` (the WAV beside an animated PNG, else None), `frames`, `stop()` (safe to call twice); context manager (section 12j; new in 1.7.0).
- `Smoothing`: what `emu.smooth(box, small=None, max_shift=16)` returns; `result`, `stop()`; context manager. `SmoothResult`, `SmoothRow`, `SmoothCheck`: what it gives (section 12z).
- `Battery`: `level` (0 to 5), `charging`, `adapter`; frozen (section 12o; from 1.8.0, as the next four lines).
- `Voices`: `emu.voices`: `mute`, `unmute`, `solo`, `muted`, `table()`, `stems(folder, frames=600, *, inputs=(), voices=None)` (section 12s; returns `Stems`). `Voice`: one row of `table()`; frozen (section 12p).
- `Gpu`: `emu.gpu`: `watch(on=True)`, `textures()`, `targets()`, `read(address, size)`, `picture(row)`, `save_textures(path, *, limit=256, alpha=False)`, `depth_image(target=None, *, turn=None)` (sections 12q and 12r). `Texture` and `Target` (a `Texture`): one entry of the lists; frozen (section 12p).
- `Picture`: `width`, `height`, `rgba`, `save(path)`. `Sheet`: `path`, `drawn`, `skipped`, `dropped`. `DepthImage`: `width`, `height`, `bits`, `values`, `save(path)`. `Stems`: `folder`, `rate`, `frames`, `mix`, `files`, `rest`, `clipped`. All frozen; from 1.8.0 (sections 12q to 12s).
- `Cheats`: `emu.cheats`: `len()`, iteration over names, `[name or index]`. `Cheat`: `index`, `name`, `enabled` (section 14a).
- `Instruction`: one item of `disasm`: `addr`, `size`, `raw` (bytes), `text`, `symbol` (`"name+0x4"` or None); frozen (section 12k; new in 1.7.0).
- `Frame`: one call of `backtrace`: `pc`, `function`, `file`, `line` (None when unknown), `how`, `guessed`; frozen (section 12k; new in 1.7.0).
- `GdbServer`: what `gdb_server` returns: `port`, `serve(*, wait=None)`, `close()`; context manager (section 12l; new in 1.7.0).
- `Stats`: `frames` (since boot), `wall_s`, `user_s`, `sys_s` (seconds), `peak_rss` (bytes), `core_name`, `core_version`, `is_lazpy_core`.
- `ThreadInfo`: one guest thread: `tid`, `pid`, `status`, `status_name`, `core`, `priority`, `is_current`, `pc`, `lr`, `sp`, `cpsr`.
- `LibAzaharError`: the base class of every error raised on purpose.
- `ArgumentError`: a bad argument (also a `ValueError`). `BootError`: the core, Vulkan or the app failed to start. `GuestError`: the guest stopped with a fatal error; `.result` holds the `RunResult` while the Emulator is open.
- `HostTimeout`: no progress in time; `.op`, `.seconds`, `.message` (the last guest message). `SlotTimeout`: a `HostTimeout` with `.op == "slot"`, `.slots`, `.folder`.
- `HostCrashed`: the worker died; `.returncode`, `.signal`, `.message`, `.log_tail`, `.err_tail`; `HostCrashed.signal_name(number)` gives a signal's name (the digits when unknown, `none` for None).
- `StateError`: a savestate could not be saved, read or restored. `NeedsLazpyCore`: the call needs our core. `GuestMemoryError`: an unmapped guest address; `.addr`, `.length`. `HostError`: wrong call order, I/O, memory, an unsupported call, an ABI mismatch or a missing host.
- `make_test_tag(path=None, *, serial=1, name="lazpy", character_id=0xFEED, app_id=None, app_data=b"")`: the 540 bytes of a made-up tag, also written to `path` when given. `check_tag(data)`: raises `ArgumentError` unless `data` is a plain tag. `NfcState`: `state`, `tag_on` (section 12f).
- `LoadWarning`: the machine's load average is above twice its core count.
- `__version__`: the package version string.
- `elf.Symbol` (a frozen dataclass, `libazahar.elf.Symbol`): `name`, `addr`, `size`, `kind` (`"func"`, `"object"` or `"other"`) and `thumb`; it is frozen by the 1.x promise with the rest of this section.
- `libazahar.elf` (import it with `from libazahar import elf`; it is not in `__all__`; standard library only):
  - `elf.symbols(path)`: a dict of `Symbol` by name from an ELF32 little-endian ARM file (`.symtab`, else `.dynsym`; defined functions, objects and untyped symbols; section, file and `$a`/`$t`/`$d` symbols dropped; a global definition beats a local one, and a name defined only as several locals at different addresses is left out). `ArgumentError` names the path for a file that is not that kind of ELF, has no symbol table or is truncated.
  - `elf.resolve(table, spec)`: an address from an `int`, a number string, `NAME` or `NAME+OFFSET`.
- `libazahar.images` (import it with `from libazahar import images`; it is not in `__all__`):
  - `images.digest((top, bottom))`: a SHA-256 hex string of the two screens from `screens()` (arrays or `bytes`); it needs no numpy.
  - `images.compare(a, b, *, max_delta=0, max_pixels=0)`: each side is a `(H, W, 4)` uint8 array or the path of a PNG the host wrote. Returns a `CompareResult`: `largest_delta` (the measured largest single-channel difference; the `max_delta` argument is the limit), `pixels` (pixels that differ at all), `over` (pixels with a channel off by more than the `max_delta` limit), `within` (`over <= max_pixels`). `result.write_diff(path, *, over_only=False)` saves a PNG of the same size, white for every differing pixel and black elsewhere; with `over_only=True` only the pixels over the limit are white. A `CompareResult` is made by `compare`; one built by hand has no picture, and `write_diff` raises `ArgumentError`. Needs numpy (`pip install 'libazahar-py[numpy]'`), else an `ImportError` names the extra.
  - `images.stats(picture)`: an `ImageStats(width, height, colours, mean_luma, digest)` of one picture, with no numpy. `picture` is a PNG path the host wrote, one screen as `bytes` (384000 or 307200 bytes) or an `(H, W, 4)` uint8 array. `colours` counts distinct RGB values (alpha ignored), `mean_luma` is the mean of 0.299 R + 0.587 G + 0.114 B (0.0 to 255.0), `digest` is the SHA-256 hex of the RGBA bytes. It is not equal to `images.digest((top, bottom))`, which covers two screens.
  - The PNG reader takes only the host's own files (8-bit RGBA, filter 0 on every row, one IDAT) and raises `ArgumentError` for any other PNG, a bad CRC or a different picture size.

Evidence on failure and parent death:
- `.workdir`, `.log_path` on `BootError`, `GuestError`, `HostTimeout`, `HostCrashed`, `StateError`, `HostError` and `GuestMemoryError` once the worker has started: the instance's folder and its `host.log`, both `None` on any other error (`SlotTimeout` too) and on errors raised before the worker exists; the error text names `host.log` and the newest shot (its top and bottom PNG) under `shots/`, read when the text is first asked for (section 8).

Audio (section 12b):
- `run(frames, *, ..., audio=False)` and `run_until(file, text, max_frames, *, ..., audio=False)`: with `audio=True` the batch's audio is kept in `RunResult.audio` and `RunResult.audio_rate`. Both are keyword-only argument and field names new in 1.2.0; the host's `azh_audio_capture` and `azh_audio_info` are in `docs/HOST-API.md`.

The call log and the draw list (sections 12u and 12v; core lazpy.7; from 1.9.0):
- `Emulator(..., calls=True | "services")`, `emu.calls.watch(calls=True)`, `emu.calls.last(n=20)` (a list of `Call`) and
  `emu.calls.waiting()` (a list of `ThreadWait`). **The log hides nothing.**
- `emu.gpu.watch(draws=True)`, then `emu.gpu.draws()`: a tuple of `Draw`, with `.dropped`.
- `emu.gpu.watch(pixels=True)`, `Draw.pixels`, `Draw.followed` and `emu.gpu.load()` (a `GpuLoad`): core lazpy.14.

Live sessions (section 2b; `from libazahar import live`, a lazy import; `SessionEnded` and `SessionNotFound` are in
`libazahar.__all__`):
- `live.start(name, app, *, sd_seed, sd_files, sd_links, link_min, state, idle_min=30, exact, fault="die", log, max_sessions, slot_wait=60, boot_timeout=300, wait=True, elf, watch=(), motion=False, cheats=None, keyboard_text=None, stereo=False, mic=None, home=False, exact_watch=False, camera=None, username=None, birthday=None, patch=None, mods=None, rewind=None, fixed_ids=False, leave_links_out=False, speedup=False, strict=False, times=None)`: start a session and return a `LiveSession`; the holder keeps running after your process ends. `motion=True` lets the step `motion AX AY AZ GX GY GZ N` reach the guest, `cheats` is a cheat file and `keyboard_text` (1 to 10 characters, not with `state`) answers the software keyboard, all as `live start --motion/--cheats/--keyboard-text` (live protocol 4, section 2b); `stereo=True` adds the shot replies' `right` path and `mic` (a WAV path) feeds the microphone (live protocol 5); `home=True` lets the `home` step press HOME and `exact_watch=True` boots with exact watchpoints (live protocol 6); `camera` (a PNG path, or a dict of them by lens name) sets the pictures (live protocol 8); `username`, `birthday`, `patch`, `mods` and `rewind` are the `Emulator` arguments (live protocol 9, section 2b; from 1.8.0); `fixed_ids` and `leave_links_out` are `live start --fixed-ids` and `--leave-links-out` (live protocol 11, section 2b; from 1.12.0). Raises `ArgumentError` (exit 2), `BootError` (3), `HostTimeout` (12) and `HostError` (13: cap full, ALONE, a host crash).
- `live.attach(name)`: a `LiveSession` for a running session. Raises `SessionNotFound`, or `SessionEnded` (with `.end`, the end record) when it has ended.
- `LiveSession`: `name`, `folder`, `ready` (the ready record: `pid`, `worker_pid`, `session`, `exact`, `fault`, `core`, `sd`). `do(steps, *, no_shot=False, audio=False, wait, timeout)` returns a `DoResult` (a fault or a guest exit is a result with `exit_code` 11 or 10, not an exception; `audio=True` fills `DoResult.audio` with the segment's WAV path, frames and rate; steps include `drag` and a last `until`, section 2b); `shot()`; `save_state(path)` returns a `SaveInfo`; `load_state(path, show=True)`; `copy_sd(rel, dest)`; `threads()` returns a tuple of `ThreadInfo` (live protocol 2, core lazpy.2 or later); `domains()` returns a tuple of `Domain`; `search(value, *, width, domain, limit)` returns the reply dict (`count`, `addresses`, `values`, `more`, `width`, `truncated`, `bytes_scanned`) and the holder keeps the results; `narrow(mode, value=None)` narrows them; `reset(shot=False)` snapshots the SD, resets and starts a new recipe segment (these four need live protocol 3; section 2b); `last()`; `wait(timeout=None)`; `stop(keep=False)` returns the end record; `call(op, args)` sends one raw request and returns the reply dict. A call on a session that is not running raises `SessionEnded`; a busy session or a holder that died in the call raises `HostError`.
- `LiveSession.regs(tid=None)`, `.step(n=1)`, `.breakpoint(op, target=None)`, `.watchpoint(op, target=None, length=4, kind="w")` and `.continue_(frames=60)` (live protocol 6) return the holder's reply dict (section 2b, Debugging); a protocol 5 session raises `ArgumentError` with the restart text.
- `LiveSession.set_camera(picture, which="all")` (a PNG path or None), `.nfc_place(path)`, `.nfc_remove()` and `.nfc_read()` (the tag's bytes) and `.nfc_state()` (an `NfcState`): live protocol 8, sections 2b, 12e and 12f.
- `LiveSession.set(mapping)` (True and False are on and off, bytes a freeze's hex), `.record(path, *, screens=None, every=None, audio=True)`, `.record_stop()`, `.back(frames)`, `.textures(path=None)`, `.depth(path=None)` and `.stems(folder, frames=600)` return the reply dict; `.backtrace(tid=None, *, limit=64)` returns `Frame`s; `call("status")` returns the status reply. Live protocol 9 (section 2b; from 1.8.0).
- `LiveSession.calls(n=20)` and `.draws()` return the reply dict; `set` takes the keys `calls` and `draws`. Live protocol
  10 (section 2b).
- `live.sessions(all=False)`: a list of `SessionInfo` (`name`, `state`, `pid`, `frames`, `idle_s`, `app`, `size_mb`, `route`, `folder`). `live.clean(all=False, older_than_h=0.0)`: the names removed. `live.exit_code_of(exc)`: the exit code of an error, 14 for `SessionNotFound` and `SessionEnded`.
- `SessionEnded`: the session is not running; `.name`, `.end`. `SessionNotFound`: no session of that name.

Command line (section 2a):
- `python -m libazahar doctor` and `python -m libazahar run APP (--frames N | --steps TEXT|@FILE) [--inputs FILE] [--shot F ...] [--state P] [--save P] [--leave-links-out] [--fixed-ids] [--json] [--workdir DIR] [--sd-seed DIR] [--timeout S] [--elf PATH] [--watch TARGET:WORDS ...] [--watch-every N] [--camera [WHICH=]FILE ...] [--camera-at FRAME:[WHICH=]FILE|none ...] [--nfc FILE] [--nfc-at FRAME:FILE|none ...] [--nfc-out FILE] [--set FRAME:KEY=VALUE ...] [--record FILE] [--username NAME] [--birthday MM-DD] [--patch FILE] [--mods DIR] [--calls [services]]` (`--calls` from 1.9.0); `python -m libazahar make-test-tag OUT [--serial N] [--name TEXT] [--character N] [--app-id N]`. All take `--help`. The module `libazahar._cli` is private; the commands, their flags, the `--json` keys (`ok`, `exit_code`, `workdir`, `result`, `saved`, `save_dir` (from 1.8.0), `calls_path` (with `--calls`, from 1.9.0), `error`) and the exit codes of section 3 are the promise.

- `run --keyboard-answer TEXT` (repeatable; section 14a) and `python -m libazahar hot APP --elf FILE` (section 22).
- `python -m libazahar reached FILE (--test NAME | --function NAME | --files [F ...] | --never ELF)`: section 12w; no emulator (from 1.15.0).

## 21. Two builds side by side: `compare`

After a change, `compare` shows the same saved places in the older and the newer build, side by side, for you to look
at. It gives **no verdict**: it never says that a build is right or wrong, or that nothing changed.

```
python -m libazahar compare LIB.ini --old OLD.3dsx [--new NEW.3dsx] [STATE ...] [--frames 300]
                            [--steps FILE] [--max-places 20] [--out DIR] [--model old|new]
```

The places are the states of a library (section 10, "A library of states"). Each build gets states of its own, made by
the library's steps up to their `until`, in `DIR/old` and `DIR/new`. `--new` defaults to the library's app. `--out`
defaults to `LIB-compare` beside the INI file, then `-2`, `-3`; a folder that already holds a `report.md`, `places`,
`old` or `new` is refused, and nothing else of yours in it is touched. Keep the old app file: a state holds the old app's code, so it cannot be
loaded into the new one.

At each place it first runs 90 frames without input in both builds and looks for the shift (up to 30 frames either way)
at which they show the same; the build that is ahead waits that long. Then it plays `--frames` frames without input, or
each `--steps` file (the step language of `emu.do`, `;` or one step a line, `#` for a comment; a piece is as long as its
steps when they are longer; two files may not have one name). A look is taken every 100 frames and at the last one. Nothing is random.

`DIR/report.md`, titled "Look at these", lists the pieces sorted by how many of the 432 screen cells differ, with the
first frame that differs, `places/NAME/old.png`, `new.png`, `side.png` and `steps.txt`, and the work numbers of both
builds (section 22). Only cells that hold still in both builds are compared, on the top screen's left eye and the bottom
screen; where nothing holds still in both builds, the report says so in place of a number, and where only some cells move it says how many were left out: look at the pictures. A place that could not be made, could not be played, or has **no start fit** is listed under "Not compared"; a
missing fit is not counted as a difference of your app. Exit code 0 when it ran, whatever it found; else the CLI's code
of the error (also when nothing at all could be compared).

**Limits, measured.** A way of replayed steps often does not lead to the same place in a new build: in one app 8 of 13
places had no start fit, in another 0 of 8. A difference can also be state that the replay did not carry over, or a
random number the app draws: seed your app's random numbers in test builds, and give the steps an `until` line. With
core lazpy.8 the emulator host can crash after loading a state of a scene that has a cube map texture. It has run on a
Mac; it has not been tried on Windows or Linux by hand.

Why there is no verdict: a rule that called a difference on its own reported 16 of 432 pieces between builds that,
by their source history, should look the same (`docs/research/hunt-trial.md`).

## 22. The speed watch: `speed`

**Counted in the emulator, not speed on a real 3DS.**

```
python -m libazahar speed LIB.ini [STATE ...] [--app FILE] [--frames 600] [--steps FILE]
                          [--save FILE] [--against FILE] [--limit 5] [--model old|new] [--speedup] [--strict] [--times NAMES]
                          [--pixels] [--elf APP.elf]
```

For each state (made first when it is old) it loads the state and plays `--frames` frames, without input or with
`--steps`, three times: at once, 7 and 13 frames later. It prints per scene: draws, vertices, fills, copies and texture changes per frame,
the frames with draw calls per 60, the frames to the place (the frame count of the state: loading time), the frames to the
text of an `until` in `--steps`, the vertices of the worst 5 frames, the host seconds (the last two are never warned
about) and, with core lazpy.9, the busy ticks per frame of each CPU core that did anything. With core lazpy.14 it also
prints the command words per frame and, with `--pixels`, the pixels filled per frame.

`--save` writes the numbers. `--against` compares with saved ones and exits 1 when a scene **needs more**: above
`--limit` percent and above the scene's noise (the spread of its three plays, printed for each scene; the waits themselves are not counted as noise of a text). Fewer frames with
draw calls counts as more work, and so does a text that no longer comes. A file of another core, system, console, `speedup`, `strict` or `times`, or of other
`--frames` or `--steps`, is refused: measure the old build again.

**New pictures per 60.** `speed` also prints, for each scene, how often each screen showed a new picture per 60
comparisons (a comparison is a frame beside the one before it, so a play of N frames has N-1), and the longest time one
picture stayed (section 9; it costs 0.049 ms a frame, 4.5 %). `--against` exits 1 when a scene shows fewer new pictures
than the saved one, beyond `--limit` and the noise: `fewer new pictures: slower, or stiller on purpose`. It may be on
purpose (a screen that now stands still). The longest still picture is printed and never warned about. A still menu
reads 0 and is no fault; a blinking dot or a fade counts as new, so a frozen game with a blinking dot is not found; the
right eye is not counted; a picture that is new here may come later on a console.

**Card work.** For each scene `speed` prints `card opens per frame`, `card reads per frame`, `card KB read per frame`,
`RomFS reads per frame` and `card reads in the worst frame`; `--against` compares them like the other figures. With an
older core the lines say `needs core lazpy.17`. They are counts (section 12zd).

**Texture changes.** A draw counts 1 for each texture unit that is on with another texture (address, size or format)
than the last draw that had this unit on. Every frame starts with none, so its first texture counts; fills and copies do
not count. Not seen: a texture that is replaced before any draw uses it, new contents at the same address, and a changed
filter or wrap mode. A scene file (`Scene.to_json`) written by this version cannot be read by 1.18.0; this version
reads older ones, where the figure is not known.

**Memory used** (`--elf APP.elf`, the ELF of the app that runs). Adds `heap used KB` and `linear memory used KB` at the end
of each scene's piece, and `--against` compares them like the other figures (section 12zf).

**Command words.** The words of the GPU's command lists as far as they are read: up to where a list ends, stops or jumps
to another; the rest of a list after a jump is not counted. Not seen: how long a word takes, and memory fills and
display transfers, which use no command list.

**Pixels filled** (`--pixels`). The area of every triangle of every draw, in pixels of the draw's target, after
clipping, culling and the scissor box and before the depth, stencil and alpha tests: **area, not touched pixels**. A
pixel covered four times counts 4; a pixel a later test drops counts too. Every triangle is counted, none is sampled.
Not followed: draws with a geometry shader, vertices sent one by one, an excluding scissor box and clip planes. A scene
with such a draw says `pixels filled per frame at least N`: the true figure is higher. Such a figure never changes the
exit code; `--against` compares a figure only when both sides are exact, and names every figure it did not judge in a
line `not judged: FIGURES in SCENE`. The mark of any of the three plays marks the
scene, and the saved file keeps it under `marks`. With an older core the line says `needs core lazpy.14`.

Counting costs time on this computer, more the more triangles the app draws (about a quarter of a second a frame in a
very heavy scene): `--frames 60` is enough for this figure. Without `--pixels` nothing is counted.

Neither figure is a time, and neither has been compared with a console: they say that a build asks more of the GPU
than before, not how long a frame takes. A scene saved by this version cannot be read by 1.18.0.

The draw list holds 2048 rows of one frame. A scene with more says "draw list full": its counts are too low. With
`--against`, such a scene (now or in the saved file) is not called fine: unless it already needs more, it is listed as
"cannot tell" and the exit code is 1. With `--app` the states of that build are kept in
`LIB-speed/states`, not in the library's folder; with `--speedup` they are kept in `LIB-speed/states-speedup`; `--strict` adds `-strict` and
`--times` adds `-sd` to the folder's name.

```sh
python -m libazahar speed states.ini --save before.json          # the old build
python -m libazahar speed states.ini --against before.json       # after the change
```

**Busy ticks.** A tick count of how long a core ran code and did not wait (`emu.busy` gives the running totals to a
script of your own). One frame of one core is about 4.48 million ticks. A core at 95 % of that or more is reported as
"this scene spins or is full": an app that waits in a loop looks just like one that works. With the test app, `load=200`
(plain arithmetic in every frame) adds twice the ticks of `load=100`, and without `load=` it is busy for a few percent
of a frame.

**What it cannot see.** These are the emulator's counts. The core charges each instruction from a fixed table and knows
no cache misses and no slow memory, and graphics work takes no guest time apart from small fixed waits. So the watch
finds that a build does more in a scene, not that the scene misses frames on a console. A 2D app that draws with the
processor has no draws ("no draws to compare"); its work shows in the busy ticks. The draw list needs core lazpy.7 or
later, the busy ticks lazpy.9.

### Which functions take the time: `hot`

`hot` counts the emulated ticks each function of your app takes, per core and thread. It needs our core lazpy.15, `elf=`
and the fast CPU mode (the JIT). **Counted in the emulator, not speed on a real 3DS.** Every instruction costs a fixed
number of ticks and there are no caches, so it finds more work, not memory waits (`times="cpu"` adds some waits). A
console decides.

```python
with Emulator("app.3dsx", "runs/hot", elf="app.elf") as emu:
    emu.run(120)
    emu.hot.start()                       # forgets what was counted before
    emu.run(600)
    emu.hot.stop()
    print(emu.hot.table(10))
    emu.hot.save("new.json")
```

```
function            ticks a frame   share   core  thread
mix_audio               1,204,000  26.9 %      1      42
(outside)                 310,000   6.9 %      0       1
Counted in the emulator, not speed on a real 3DS.
```

`share` is the part of one frame of one core. `(outside)` is code the ELF does not name. The instructions around a
system call count for their caller, but the ticks the call itself costs are in no function: they are in `emu.busy`, and
the table's last row `(not booked)` holds them (its core and thread print `-`, and are -1 in `spots()` and in the saved
file). So the rows with `(not booked)` add up to `emu.busy` but for rounding. The time of a waiting thread is nobody's,
and an idle core books nothing. System modules, the GPU and sound are not seen, and inlined code counts for the function
it was inlined into.

With `speedup=True` (New 3DS, 804 MHz), and with `citra_cpu_clock_percentage` in `options=` (section 10d), the ticks
are those the clock takes, so a share stays a part of the frame's time.

- While counting, each guest thread that has run keeps a table of 2 MiB of address space for each core it ran on, until
  the next `start()` (two after the clock's speed changed in the count). Only the pages that are written use memory,
  from 16 KiB a table. An app that starts a thread each frame for 600 frames holds 1.2 GiB of address space and about
  10 MiB of memory or more.

- A state load or a reset keeps counting. Frames that `back()` or `live past` run again are not counted twice; frames
  you went back over stay counted. `start()` and `stop()` are part of the history, so going back replays them.
- Switching it on or off drops the translated code once, which can move the guest's clock by some ticks. Off, no
  code is counted; core lazpy.15 as a whole ran 1.6 to 1.7 % more instructions a frame than lazpy.14 in our test app
  on a Mac, also when nothing is watched. Under the interpreter it is an error.

```
python -m libazahar hot app.3dsx --elf app.elf [--skip 120] [--frames 600] [--script FILE] [--rows 20]
                        [--save new.json] [--against old.json] [--state P] [--sd-seed DIR] [--model old|new]
                        [--speedup] [--times NAMES]
```

The table is the same on every run. `--against` compares with a saved file and lists each function's change in ticks a
frame (functions are matched by name; new and gone ones are marked); changes under 0.5 % of a frame are summed in one
line. Exit code 1 when a listed function got slower. A file measured with another `--times`, console or clock is
refused. The core's version, `--script`, `--state` and `--skip` are not stored or compared: keep them equal yourself.
