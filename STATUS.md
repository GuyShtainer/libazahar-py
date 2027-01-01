# libazahar-py status

As of 2027-01-01. v1.22.0 is the published release (laz-6200). The 1.6.0 items below are
the phase 15 and 16 work (laz-1500, laz-1600). The 1.5.0 items are
the phase 10 to 13 work (laz-1000 to laz-1300); the 1.4.0 lines (phase 9, laz-901 to laz-912) stay below. The lines for
v1.3.0 and older follow, unchanged. v1.3.0: The cores, the host's code and the Python layer are as in v1.2.0; the items new in 1.3.0
are the prebuilt host, CI for outside users and an example (see "macOS in v1.3.0" below). The items new in 1.2.0 ran
on the Windows PC; for macOS see "macOS in v1.2.0". Each item below names the work item (`laz-NNN`) whose
Evidence, in `docs/status/lazpy/5-done/`, proves it. Nothing is listed as working that no gate ran. The next sections are
about 1.23.0, 1.22.0, 1.21.0, 1.20.0, 1.19.0, 1.18.0, 1.17.0, 1.16.0, 1.15.0, 1.14.0, 1.13.0, 1.12.0, 1.11.0, 1.10.0, 1.9.0, 1.8.0 and 1.7.0; they say for each part what has been run.

## New in 1.23.0

In preparation (laz-6700, laz-6500; core lazpy.17 on all three systems, host ABI 20, live protocol 21).
`docs/release-notes/v1.23.0.md` says for each part what ran, on which system, and what did not.
- `emu.count_pictures()`, `run --count-pictures` and figures of `speed`: how often each screen shows something new.
- `emu.card_work`: the files the app opened, read and wrote, as counts, not times.
- `emu.watch_threads()` and `run --starved`: a thread that is ready to run and gets no time, and who holds its core.
- `emu.memory_use()`, `emu.watch_memory()` and `run --free-memory`: heap, linear memory and VRAM in use, and a trend over a long run.
- `r.sound()` and `python -m libazahar sound FILE.wav`: silence, clipping and gaps in the app's sound.
- Free memory and the sound check were tried with a running emulator on a Mac and on Linux, not on Windows.
- The card, thread and picture counts were tried on a real core on a Mac, Windows and Linux. The Windows run was during development, before two corrections to the thread watch and the picture count. Not tried: a real 3DS.

## New in 1.22.0

Published in v1.22.0 (laz-6200; core lazpy.16 on all three systems, host ABI 19, live protocol 21).
`docs/release-notes/v1.22.0.md` says for each part what ran, on which system, and what did not.
- 64-bit atomics at an address that does not divide by 8: `emu.atomics()` counts them, `align_stop` ends the app there. One Old 3DS was reported to stop on one; we have not measured it.
- `emu.call_stops` and `live break --call`: a stop before a system call or a service request that you name.
- `emu.cover.lcov(path)`: which source lines ran, as an lcov file. ARM instructions only; it says ran, not how often.
- `speed`, `compare` and `hot` say that their numbers are counted in the emulator; the guide says how to try an app with less processor.
- Installed from GitHub after the release, with the public files: a fresh copy of v1.22.0 up to the quickstart passed on a Mac and on a Windows PC, and GitHub ran the released files on Windows and Linux.
- Tried with the new core on a Mac, Windows and Linux (under WSL): the tests of the three parts on a real core. Not tried: a real 3DS.

## New in 1.21.0

Published in v1.21.0 (laz-6300; core lazpy.15 on all three systems, host ABI 18, live protocol 20).
`docs/release-notes/v1.21.0.md` says for each part what ran, on which system, and what did not.
- An app's variables by their C names: `emu.vars`, read and write (needs the app's ELF, built with `-g`).
- Waiting until a condition holds or a screen looks like a stored picture: `emu.wait_until`, `live wait-until`.
- A pytest plugin: an emulator per test, stored pictures, and what a failed test leaves behind.
- A worn pad: `emu.thumb`, `live thumb`, and `python -m libazahar stick` for a console's Circle Pad recording.
- No new core: the core files are 1.19.0's.
- 1.21.0 installs from GitHub on a Mac and a Windows PC up to the quickstart; GitHub's Linux test passed on the published files.
- Not tried: a real 3DS with anything new in 1.21.0.

## New in 1.20.0

Published in v1.20.0 (laz-6100; core lazpy.15 on all three systems, host ABI 18, live protocol 18).
`docs/release-notes/v1.20.0.md` says for each part what ran, on which system, and what did not.
- A stick path: `path circle`, `path cstick` and `path @FILE` move a stick one value a frame.
- `smooth`: how even the steps of a scrolling picture are, live or from a recording. It does not say that a console draws them in time.
- No new core: the core files are 1.19.0's.
- The release files passed their checks on a Mac, a Windows PC and GitHub's Windows and Linux machines. A state saved by 1.19.0 loads (Mac, Windows).
- 1.20.0 installs from GitHub on a Mac and a Windows PC up to the quickstart; GitHub's Linux test passed on the published files.
- Not tried: a real 3DS.

## New in 1.19.0

Published in v1.19.0 (laz-6000; core lazpy.15 on all three systems, host ABI 18, live protocol 17).
`docs/release-notes/v1.19.0.md` says for each part what ran, on which system, and what did not.
- `times="draw"`: drawing takes about a console's time. Off by default. Large draws are sampled; a heavy scene can come out too short.
- Backwards debugging: `emu.past.last`, `cont` and `step`, the exact instruction of a bad access, and GDB's reverse commands (LLDB not tried).
- `emu.keyboard`: answers for the software keyboard. `emu.sd_fault`: a full, failing, locked or missing SD card; the error codes are a guess.
- `hot`: emulated ticks per function, counted in the emulator; not speed on a real 3DS. `speed`: texture changes, command words and, with `--pixels`, pixels filled.
- `emu.paced()`, `screens(out=...)` and `log_runs=False` for programs that show the picture while it runs.
- Checked on the release files: a fresh install on a Mac; on a Windows PC the full suite, 2568 passed, 145 skipped and none failed (two pool tests are left out there); GitHub's Windows and Linux test runs; a state saved by 1.18.0 loads (Mac, Windows); then installed from GitHub on both.
- Not tried: a real 3DS.

## New in 1.18.0

Published in v1.18.0 (laz-5600; core lazpy.12 on all three systems, host ABI 15, live protocol 15).
`docs/release-notes/v1.18.0.md` says for each part what ran, on which system, and what did not.
- `times`: the words `calls` and `cpu` beside `sd`. Off by default.
- Backwards debugging: `Rewind(debug=True)` and `emu.past`: who wrote a value last, the first bad access, earlier stops.
- Checked on the release files: a fresh install on a Mac; on a Windows PC the full suite, 2428 passed and none failed (two pool tests are left out there); a state saved by 1.17.0 loads on both; then installed from GitHub on both.
- Not tried: a real 3DS.

## New in 1.17.0

Published in v1.17.0 (laz-5400; core lazpy.11 on all three systems, host ABI 15, live protocol 14).
`docs/release-notes/v1.17.0.md` says for each part what ran, on which system, and what did not.
- `strict`: refuse what a console refuses. `times="sd"`: a console's times on the SD card. Both are off by default.
- Checked on the release files: a fresh install on a Mac; on a Windows PC the full suite, 2388 passed and none failed (two pool tests are left out there); a state saved by 1.16.0 loads on both; then installed from GitHub on both.
- Not tried: a real 3DS.

## New in 1.16.0

Published in v1.16.0 (laz-5500; core lazpy.10 on all three systems, host ABI 15, live protocol 13).
`docs/release-notes/v1.16.0.md` says for each part what ran, on which system, and what did not.
- A guide for agents; crashes that name their place; an app that ends or crashes while the emulator goes on; app events.
- HOME held, resumed and closed; the network off or loopback; faults on request; less memory per copy on a Mac.
- Checked on the release files: a fresh install on a Mac; on a Windows PC the full suite, 2352 passed and none failed (two pool tests are left out there); a state saved by 1.15.0 loads on both; then installed from GitHub on both.
- Not tried: a real 3DS.

## New in 1.15.0

Published in v1.15.0 (laz-5200; core lazpy.9 on all three systems, host ABI 14, live protocol 12).
`docs/release-notes/v1.15.0.md` says for each part what ran, on which system, and what did not.
- Which of an app's code ran, busy ticks, and the New 3DS's fast mode.
- Three faults are fixed: the crash after loading a state with a cube map texture, a thread on core 2 or 3 of an Old 3DS, and
  HOME without video memory mapping.
- Checked on the release files: a fresh install on a Mac; on a Windows PC the full suite, 2251 passed and none failed (two pool tests are left out there); a state saved by 1.14.0 loads on both; then installed from GitHub on both.
- Not tried: a real 3DS.

## New in 1.14.0

Published in v1.14.0 (laz-5000; `docs/USING.md` sections 1, 10c, 10d, 21 and 22; core lazpy.8 and host ABI 13 as in 1.13.0, live protocol 12).
The macOS and Windows cores are the files of v1.10.0; the lines below ran with them.
- The map of screens, `hunt --map` (laz-4100): a by-product of the hunt. A trial of a smarter explorer found no more screens than
  plain random play, so there is none.
- Two builds side by side, `compare` (laz-4200): it shows pictures and gives no verdict. The rule for a verdict was tried and dropped:
  it reported 16 of 432 pieces between builds that, by their source history, should look the same. Two builds of each of two larger apps were compared on the Mac.
- The speed watch, `speed` (laz-4600): draws, vertices, app frames and frames to a place, counted in the emulator. Not a real 3DS's speed.
- Old 3DS or New 3DS, `model=` and `--model` (laz-4900): the core's own two models, both at the same clock.
- Linux x86-64 files (laz-4700): built, loaded and leak checked by GitHub; the release's kind of files gave equal pictures on Ubuntu 24.04,
  Debian 13 and Fedora 45 with software Vulkan. No real graphics card, no Linux desktop, and several copies at once (`Pool`) not tried.
- The pip package (laz-4300) holds no binaries.
- Checked on the release files: a fresh install on a Mac; on a Windows PC the full suite, 2237 passed and one comparison test failed because the PC lacked two test apps, and with them it passed; a state saved by 1.13.0 loads on both; then installed from GitHub on both.
- Not tried: a real 3DS.

## New in 1.13.0

Published in v1.13.0 (laz-4000; `docs/USING.md` section 10c; core lazpy.8, host ABI 13 and live protocol 11, as in 1.12.0).
The cores are the files of v1.10.0; the lines below ran with them (laz-3900, laz-3800).
- The crash hunter, `hunt states.ini`: on the Mac it found a planted bad memory access and a planted hang in this
  project's test apps, shortened the steps of the first and repeated it in a new emulator. On two larger apps it
  played 12 sessions of 3,600 frames each and found nothing. Findings of the kinds `HostTimeout`
  and `HostCrashed` were tried with a stand-in emulator only. For `guest_error` and `guest_break` only the rule that names
  their function was tested, on a sample report. Ctrl-C with real emulators was not tried.
- The fix of the crash after loading a state: on the Mac a shot before the first frame is refused, and works one frame
  later, after `load_state` and `Emulator(state=)` on two test apps and `load_raw_state` on one; a live session goes on after the refusal.
- Two clock faults on Windows (laz-3800): a linked file rewritten at once with the same size was missed 8 times in 1000 on the
  Windows PC by the old code, 0 times by the new. `live clean` missing a session made just before was not reproduced there; its cause is likely, and fixed.
- Checked on the release files: a fresh install on a Mac; on a Windows PC the full suite, 2169 passed and one hunter test failed because the PC had an older test app, and with the current test app both hunter tests passed; a state saved by 1.12.0 loads on both; then installed from GitHub on both.
- The macOS host zip of this release was built on the maintainer's Mac, not by GitHub, and has no attestation; the Windows one has.
- Not tried: the hunter on Windows by hand; Linux with an emulator; a real 3DS.

## New in 1.12.0

Published in v1.12.0 (laz-3700; `docs/USING.md` sections 2b, 10 and 10a; core lazpy.8 and host ABI 13 as in 1.10.0, live protocol 11).
The cores are the files of v1.10.0; the lines below ran with them and this project's own test app (laz-3600).
- A library of saved states: one INI file, `StateLibrary` and `states list|make|path`. On the Mac and on the Windows PC a
  library of two states was made, used, and made again after the app file changed; a step that never came true left the old
  state in place. That run used `StateLibrary` from Python; the `states` commands ran on a real core on the Mac only. Its
  order, lock and repair rules were tested without an emulator.
- `live start --fixed-ids` and `--leave-links-out`: two sessions one after the other had the same ids, and a saved state
  left the linked file out and loaded again. Run on both. The replay command with `--fixed-ids` was not run, and
  `--leave-links-out` with a state that had left files out was tested with a stand-in emulator only.
- `Emulator(args=)`: the test app got its arguments, also after a reset. Run on both.
- Fresh installs of the staged v1.12.0 files: on the PC, a fresh clone by the README's no-compiler steps, then the full suite: 2157 passed, 78 skipped (all on the list of allowed skips), 2 left out (tests that start a pool of copies). On the Mac, the same steps and three test files (saved states, live sessions, the v1.10.0 fixture): 6 passed, in a second run; in the first, on a very busy Mac, starting from a state took 3.2 s, over the test's limit of 2.5 s. On both, a state that the published v1.11.0 saved with a file left out loads in v1.12.0. Going back to v1.11.0 in the same clone works on the Mac.
- The macOS host zip of this release was built on the maintainer's Mac, not by GitHub, and has no attestation; the Windows one has.
- Not tried: Linux with an emulator; a real 3DS.

## New in 1.11.0

Published in v1.11.0 (laz-3500; `docs/USING.md` sections 2b, 10, 10a and 18a; core lazpy.8, host ABI 13 and live protocol 10, as in 1.10.0).
The cores are the files of v1.10.0; the lines below ran with them and this project's own test apps (laz-3400).
- Text steps in one call: `Emulator.do("press A; wait 30")` and `run --steps`. On the Mac, the same steps through `do`
  and through a live session gave the app the same input on every frame.
- Linked game files: `sd_links=` places a file without giving the guest the original, and
  `save_state(path, leave_links_out=True)` keeps it out of the state. Tried on the Mac and on the Windows PC. A source
  that is missing or changed is refused at the load, before the emulator loads anything.
- Fixed ids: `fixed_ids=True` gives the same console ids and wireless address in every new working folder. Tried on both.
- An app that reads or writes files on the Windows PC can miss a short button press, because the emulator runs on while the
  file call waits. This is not new; `docs/USING.md` says how to wait for the app itself.
- Fresh installs of the staged v1.11.0 files: on the PC, a fresh clone by the README's no-compiler steps, then the full suite: 2074 passed, 2 failed, 78 skipped. Both failures were faults of the tests (Windows line ends in a stand-in; a console window the test did not expect); after the fix, which changed only tests and records, that test file passed in the same clone (45 passed), and the suite was not run whole again. One skip was missing from the list of allowed skips and is on it now. On the Mac, the same steps and three test files (saved states, live sessions, the v1.10.0 fixture): 6 passed; the shipped example works; going back to v1.10.0 in the same clone works, and v1.10.0 refuses a state with files left out, as it should.
- Not tried: Linux, apart from the tests that need no emulator, run on the Mac with the Linux way of placing files; a real 3DS.

## New in 1.10.0

Published in v1.10.0 (laz-3200; `docs/USING.md`, "Lighter points"; core lazpy.8, host ABI 13, live protocol 10).
- Saving a state is faster. On one quiet Windows PC, with development builds of the core, saving a state to a file
  took 0.32 s instead of 0.65 s in a large 3D scene, and 0.21 s instead of 0.47 s in this project's 3D test app. The
  state files were 9 % and 7 % larger. Loading changed little: 0.73 s instead of 0.81 s in the large scene, no clear
  difference in the test app. Copying the SD folder, which is part of every rewind point, is unchanged. Not measured
  on a Mac or with the released files.
- A state is written into one buffer that starts at about the size of the last one and is packed in one piece, with
  two copies less than before. The files are a little larger.
- The release cores (2026-12-26): end to end 39 of 40 checks passed and 1 skipped, on the Mac and on the Windows PC. The
  tests of saved states passed on both, and states saved with v1.8.0 and v1.9.0 load on the PC.
- Fresh installs of the staged v1.10.0 files: on the PC, a fresh clone by the README's no-compiler steps, then the full suite: 2009 passed, 1 failed, 77 skipped (all on the list of allowed skips), 2 left out (three copies at once). The one failure was the check for free memory refusing a fourth copy (5.5 GB free, 5.6 GB needed); run again alone in the same clone, that test passed. On the Mac, the same steps and two test files (saved states and the v1.9.0 fixture): 4 passed; going back to v1.9.0 in the same clone works, and v1.9.0 refuses the new core as it should.
- Not tried with lazpy.8: Linux; a real 3DS.

## New in 1.9.0

Published in v1.9.0 (laz-3000; `docs/USING.md` sections 2a, 2b, 12u and 12v; core lazpy.7, host ABI 13, live protocol 10).
The lines below ran on development builds of the core with this project's own test app; the release cores have their
own line.
- The call log: service requests and system calls with their answers, the threads that wait, `calls.txt` after a fault.
  Its tests (request and answer words, calls that Azahar does not implement, a hang after the list is full, state load
  and reset, a dead worker, torn and overflowing rows) passed on a Mac and on the Windows PC (Windows 10, RTX 3060); the
  last needs no emulator. **The log hides nothing.** Not tried: an app that restarts itself.
- The draw list: one frame (4 fills, 19 draws, 2 screen copies, in order) passed on both machines. Not tried: texture
  copies, vertices sent one by one, indexed draws on the fast path, geometry-shader draws, more than 2048 rows, an empty
  frame.
- The live verbs `calls` and `draws`, `set calls=` and `draws=`, and `run --calls`: on the real core, on both machines.
- The release cores (2026-12-26, laz-3100). Windows core and host as GitHub built them, on the Windows PC: the call log 7,
  the draw list 4 and the live verbs 4 passed; end to end 39 of 40 with 1 skip, golden record equal; v1.8.0's saved state
  loads. macOS core: `gate_f2` 0 failures; full suite 2060 passed, 32 skipped, 1 failed; end to end 38 of 40 with 1 skip and
  1 failed. Both failures are one start-up tick count in the recorded default run, which moves when the test app grows; it was
  recorded again (nothing else in the record moved) and both checks then passed.
- The log's cost, on one Windows PC with the test app making a system call every 0.1 ms: about 5 % slower with it on,
  no measurable cost with it off (2026-12-26, laz-3000). Not measured on a Mac.
- Fresh installs of the staged v1.9.0 files: on the PC, a fresh clone by the README's no-compiler steps, then the full suite: 2010 passed, 0 failed, 76 skipped (all on the list of allowed skips), 2 left out (three copies at once). On the Mac, the same steps and four test files (the new calls, the draw list, the new verbs and the 1.8.0 fixture): 16 passed; going back to v1.8.0 in the same clone works, and v1.8.0 refuses the new core as it should.
- Not tried: Linux; a real 3DS.

## New in 1.8.0

System controls (laz-2500; `docs/USING.md` sections 12a, 12o, 12p and 14a; core lazpy.6):
- Lid and sleep, battery, POWER, 3D slider, steps, cycle counter, voices, texture and target lists, physical memory
  reads, cheats on and off, code writes that take effect at once, and rewind repeating these controls. Tested with
  this project's own test apps on development builds of the core: the 17 rows of `test_p25_live.py` passed on a Mac and on
  the Windows PC (Windows 10, RTX 3060); the state test with lazpy.5 (`test_state_cores_live.py`) passed on the Mac only. Not every call is covered: `docs/USING.md` says which are not tested
  on the real core; rewind is shown to undo battery, slider and steps, not to repeat controls. The host and the Python
  layer are also tested against stand-ins; the sleep rule has its own C++ test (`make test-sleep-rule`). Linux:
  not yet for these calls.
- The release cores (2026-12-25, laz-2700). Windows core and host as GitHub built them, on the Windows PC: `test_p25_live.py`
  17, `test_p26_live.py` 14 and `test_p25_connect_live.py` 2 passed; end to end 39 of 40 with 1 skip, golden record equal;
  v1.6.0's saved state loads. macOS core: full suite 2034 passed, 31 skipped, 1 failed (`test_state_boot`, 5.64 s against
  2.5 s at a load of 42 to 57); end to end 39 of 40 with 1 skip; `gate_f2` red on its two time limits only, for the same reason.
  Run again the same day at a load under 8: `test_state_boot` passed, `gate_f2` "0 FAIL", a state loads in 1.11 s.
  Linux, in GitHub's CI only (software Vulkan, core lazpy.6 built from source there): 1736 fast tests passed, 39 skipped;
  emulator tests 105 passed, 0 failed, 164 skipped, and 14 stopped in their setup, because CI has the released test app and
  no symbol file, and these tests need the app built from source. The CI job is red for that reason.
- Fresh installs of the staged v1.8.0 files (2026-12-25): Mac: the quickstart, the 17 live tests of the system controls and v1.6.0's saved state passed, and going back to v1.7.0 worked; v1.7.0 refuses the new core, as meant. Windows PC: a fresh clone by the README's no-compiler steps, then the full suite: 1984 passed, 0 failed, 76 skipped, 2 left out (three copies at once). The skip check was red for one of the skips: the call-stack test needs `arm-none-eabi-objdump`, which that PC lacks and the list of allowed skips did not name. The same test then passed on the same clone with the tool's output made on the Mac from the same app file.
- What they change is what the app is told. Only a real console proves what a closed lid or POWER does.

Pictures, sound per voice and more controls on the command line (`docs/USING.md` sections 2a, 2b, 10a and 12q to 12t):
- `run --set`, `--record`, `--username`, `--birthday`, `--patch`, `--mods` and `save_dir` in `--json`. On the real core, on the Mac and the Windows PC, a replay with `--set` gave the same app log and last picture as the session it came from; the other flags ran once each on the real core on both (2026-12-25): a patched `.cia` with replaced files showed both changes in the app's memory, a film was written, the app's keyboard returned the user name, and the birthday was in the settings file.
- Live protocol 9: `set`, `record`, `backtrace`, `back`, `textures`, `depth`, `stems`, more `status` values and the start flags `--username`, `--birthday`, `--patch`, `--mods`, `--rewind`. On the real core, on the Mac and the Windows PC (`tests/python/test_p26_live.py`, 14 passed on each): `set` (battery, slider, lid), `record`, `textures`, `depth`, `back` and `--rewind`, and battery and slider reach the app in the frame the reply names. `backtrace`, `stems`, `--username`, `--birthday`, `--patch` and `--mods` in a session: once each on the real core on both (2026-12-25).
- `gpu.picture`, `gpu.save_textures`, `gpu.depth_image` and `voices.stems`. On the real core, on the Mac and the Windows PC: all 14 formats equal Azahar's own texture dump texel for texel, a colour target equals the screen, a near square is nearer than a far one, and two voices come out in two files whose sum is the mix. Only against made-up data: cube and shadow textures, depth targets with 24 bits.
- Azahar's texture dump and custom textures through `options=`: on the real core, on the Mac and the Windows PC, the dump wrote our 14 test textures and one of them was replaced by our own picture.
- Linux and a real 3DS were not run.

## New in 1.7.0

Scripting calls (laz-2000; `docs/USING.md` sections 10, 12h to 12j and 14a):
- A run can be cut into parts so that your code acts between frames. On the real core, on the Mac, a split run gave
  the same result, app log, shots and watch rows as an unsplit one, and a key pressed between two parts took effect.
- Callbacks (`on_frame`, `on_stop`, `on_log`, `on_save_written`, `stop_run`), `freeze`, `press`/`release`/`keys`,
  `record`, `username=`, `birthday=` and `save_state(thumbnail=True)`. All are tested without an emulator, against stand-ins.
  The video path ran a real ffmpeg on the Mac; on Windows it has not. `on_stop` and `stop_run` have no test of their
  own.
- On the real core, on the Mac (`tests/python/test_p20_live.py`, 5 passed): log and save callbacks fire, a freeze holds
  its value and trips no watchpoint, a recorded picture equals the host's own shot of that frame, the birthday is kept,
  and picture and sound start together with no break in the sound. Not run on the real core: `on_stop`, `stop_run`,
  `press`/`release`/`keys`, `username=`, thumbnails, video files, a freeze across a load or reset. The callback, freeze
  and recording tests also passed on the Windows PC (2026-12-24).

Debugger (laz-2200; `docs/USING.md` sections 12k and 12l):
- `disasm` (capstone, an optional extra that you install), `backtrace` and `gdb_server`, on the real core with our test
  app. On the Mac and on the Windows PC (`test_p22_live.py`): call stacks and disassembly on live memory, a real
  `arm-none-eabi-gdb` with breakpoints, a watch, single steps and a code write, and our own small client.
- Not run on the real core: `backtrace()` with no current thread, a GDB session
  longer than 100,000 frames. Unwind rules of CIE versions 3 and 4 are not read.

Patched apps and `.cia` files (laz-2300; `docs/USING.md` section 12m):
- `Emulator(patch=, mods=)` and booting an unencrypted homebrew `.cia`. On the real core, on the Mac and on the Windows
  PC, one test with our own files app (`test_p23_live.py`): a `.cia` with a BPS patch, a changed code file and a longer
  replaced file boots from its copy, the original file is unchanged, and its state loads in another folder. Without an
  emulator: damaged and oversized files are refused.
- Not run on the real core: `patch=` on a `.3ds` or `.3dsx`, a replaced `code.bin` or `code.bps`, an IPS on a whole file, a
  file near 4 GiB, and Linux. The test files were packed by one version of makerom (0.19.0).

Rewind (laz-2100; `docs/USING.md` section 12n):
- `Emulator(rewind=Rewind())`, `back`, `rewind_range` and `recorded_inputs`. Tested without an emulator, against
  stand-ins, and on the real core with our test apps, on the Mac and on the Windows PC (`test_p21_live.py`: same
  pictures, app log and all memory after `back` and the same frames; camera pictures and an NFC tag repeated;
  `test_p20_live.py`: sound and picture in step with points being saved). Not run on the real core: a larger app, `back`
  after a guest crash, a full disk, a load that fails. Its cost is not measured on a quiet
  machine; figures from a loaded PC are in `docs/research/phase-19-measurements.md`.

Fixes and speed-ups:
- Pictures on Windows are much cheaper (laz-1903). Measured on the Windows PC (Windows 10, RTX 3060), machine quiet,
  2026-12-24, `tools/picture_cost.py`, lowest frames a second with a picture taken on every frame: our test app's 3D
  scene 454.8 (before: 24.5), a homebrew app drawing a real 3D scene (game data supplied
  locally, not distributed) 151.9 (before: 22.5). Pictures of our test app's
  scene were byte for byte the same as v1.6.0's, on the PC and on the Mac. The Mac's speed was not timed. It needs a
  new host build.
- A live call no longer waits for ever for a session whose process has died (laz-1902): exit 13, or 14 when the
  session left an end record. Tested with a stand-in session on the Mac and the PC; the hang itself was not reproduced.
- `doctor` names the process that holds a slot on Windows (tested on the PC).
- Fresh installs of the staged v1.7.0 files: Mac: 13 live tests of the new features and the state from v1.6.0 passed, and going back to v1.6.0 worked (2026-12-25); Windows PC: the full suite passed, without the two tests that need three copies at once (2026-12-25).

## New in 1.6.0

The camera, tag, wireless and folder lines need core lazpy.5. They ran in the emulator on lazpy.5 dev builds on the Mac
and on the Windows PC (laz-1600). An emulator run is not a hardware pass.

- The release cores (Mac built on the maintainer's machine, Windows built by GitHub), laz-1700, 2026-12-23. Mac: "gate_c 28 passed 0 failed",
  "gate_p16_c 13 passed 0 failed", end to end "39/40 PASS, 1 SKIP, 0 FAIL", wireless 16 passed. A fresh clone's full suite:
  "1698 passed, 0 failed, 32 skipped". An earlier run of it on a very busy Mac (load 40 to 82) failed two tests: the time bound of `test_state_boot`,
  and a test whose own timing was wrong and is now fixed.
- The release cores on the Windows PC, laz-1700: "gate_p16_c: 13 passed, 0 failed", end to end "39/40 PASS, 1 SKIP, 0 FAIL", wireless 5 passed.
  A fresh clone's full suite: "1666 passed, 62 skipped, 2 deselected"; the two are the three-copy pool tests, left out because that PC runs two copies at most.

- Mac, lazpy.5: a full suite on 2026-12-22 had fast "434 + 444 + 525 passed" and slow "119 + 106 passed, 1 failed", the one
  failure the time bound of `test_state_boot` at load about 50; at load 6 `test_state.py` gave "3 passed" (laz-1600).
- Windows PC, lazpy.5: "gate_c: 28 passed, 0 failed", "gate_p16_c: 13 passed, 0 failed", end to end "39/40 PASS, 1 SKIP,
  0 FAIL". The fast suite: "1400 passed, 2 failed, 29 skipped"; both failures were a test's own fault, and after the fix
  the four repaired files gave "70 passed, 1 skipped" (the whole suite was not run again). The older slow tests are
  complete with no failure; `test_pool_live.py` was left out. Wireless N3, N7, N8, N10, N12, N14 to N17 and state rows S2
  and S4 did not run on Windows (laz-1600).

- Camera pictures for the guest, from Python, `run` and live sessions: core gate "gate_p16_c: 7 passed, 0 failed"
  (laz-1630).
- NFC tags, with a made-up plain tag, on the same three routes: core gate "gate_p16_c: 13 passed 0 failed" (laz-1640).
  For both, the lane with the command line and live forms: "1333 passed, 19 skipped, 225 deselected" (fast) and
  "10 passed" (live).
- Local wireless between copies, from Python only (`docs/USING.md` section 12g): the 16 live rows, last run on the
  built core: "16 passed" (laz-1620).
- A restored state follows its new working folder: the four rows, "4 passed, 9 warnings in 108.47s" (laz-530).
- Audio capture tested on macOS: `tests/python/test_audio_live.py` "3 passed" (core lazpy.4, our tone app; laz-1610).
- A live `combo` step holds touch, circle pad, C-stick and buttons together for N frames (live protocol 7; laz-1500).
- Linux x86-64, built from source; no Linux file is released. In GitHub's CI only: fast suite "1437 passed, 0 failed, 23
  skipped", slow tests "104 passed, 0 failed, 133 skipped" on software Vulkan (laz-1650).
- The NOTICES files now credit amiitool, bimg and the glslang C interface, whose code is compiled into the cores
  (laz-1660).

## New in 1.5.0

Every line below ran on dev builds of the core on the Mac and, where it says so, on the PC. The release cores' own runs
(laz-1400): a fresh clone against the staged release files passed the full suite on the Mac (1254 passed) and on the
Windows PC (1256 passed, 34 skipped, 0 failed), and the end-to-end check gave 31 of 32 PASS with 1 SKIP on the PC. An
emulator run is not a hardware pass.

- New in 1.5.0: live sessions, `python -m libazahar live ...` (`docs/USING.md` section 2b). End-to-end on the Mac and
  the PC: start, do, save and load a state, copy the SD card, recipe replay equal, stop, a guest fault ending the
  session (exit 11, then 14), an idle end (laz-1000, gate "M4 PASS on Mac and PC"). Cap, idle end, the ALONE
  reservation, killed holders and `--fault off` are tested (laz-1005).
- New in 1.5.0: Windows live sessions by route a (breakaway) or route b (WMI); a 35-minute survive run on the PC
  (laz-1000, 2026-12-15 19:14). CI uses route b because GitHub's Windows runners forbid breakaway.
- New in 1.5.0: phase 11 feature parity: memory domains and search, `reset()`, in-memory states, motion, cheats,
  keyboard text, title info and the live batch parity (laz-1101 to laz-1110). Gate lines: PC "test-host: 308070 checks, 0
  failed", layout "host abi 7, python abi 7, 165 fields", PC phase 11 tests "225 passed 1 skipped" (laz-1100, deploy
  D2); phase 11 end-to-end "E2E: 8/8 PASS" on the Mac and the PC (laz-1100, 2026-12-15 22:44).
- New in 1.5.0: the right eye (`Emulator(stereo=True)`, `right_eye()`) and the microphone WAV feed (`mic=`,
  `set_mic`), host ABI 9 (laz-1113, laz-1114). Gate lines: "test-host: 308280 checks, 0 failed" and "LAYOUT_GATE ok,
  host abi 9 python abi 9" on the PC (laz-1200, D3); phase 12 end-to-end 10/10 on the Mac and the PC (laz-1200, closed
  2026-12-17 00:51).
- New in 1.5.0: core lazpy.4: HOME (`Emulator(home=True)`), the gyro pin (a repeatable gyro with `exact_inputs=True`),
  the microphone read of 1024 (546.25 samples per frame, frames 60 to 170, Mac and PC), touch under stereo, and
  registers, single step, breakpoints and exact watchpoints (laz-1111, laz-1112, laz-1115, laz-1108; laz-1300). Gate
  lines: "test-host: 308308 checks, 0 failed" (host ABI 10, laz-1300 H); Mac dev core phase 13 end-to-end "31/32 PASS 1
  SKIP 0 FAIL", PC the same (laz-1300, M2 and F3); the old v1.0.0 and v1.4.0 state fixtures pass ("2 passed", M2 and
  F3). Watch cost and its limits: `docs/USING.md` section 12d.
- Not claimed for 1.5.0: Windows 11, AMD and Intel GPUs, and any speed figure on Windows.

## What works

- The host library `libazhost.dylib` and the `azhost` command boot a 3DS homebrew app on Azahar's libretro core with no
  window, run batches of frames, save PNG shots of both screens and report stats (laz-120)
- The test app (`build/testapp.3dsx`, ours) draws exact corner markers in 2D and 3D and logs one line per frame; its
  markers and four events are checked (laz-130)
- Input and stops: buttons, touch and circle pad as a per-frame movie; stops on SD-file text, a guest break, a guest
  exit, a guest error and a wall-clock limit (laz-210)
- The Python layer (`Emulator`, `run`, `run_until`, `screens`, `shot`, the error classes) and savestates, with an SD
  snapshot, gated on Azahar's own core; our core's gate below repeats the state checks (laz-220)
- Our patched core builds from Azahar's pinned source (the gated route is `core/PIN-nokeys`) with our patch files
  and a build script; the build itself is gated in laz-320 (laz-110)
- Our core's gate: built without Azahar's built-in key data and default HTTP client certificate, loading no keys; the
  debug-text stop; exact repeats; states restored into equal instances; states moving between the two cores
  (laz-320)
- Many instances at once: `Pool`, the machine-wide slot cap, `LoadWarning`, the speed table, a default cap of 4
  (the number from a real 3D scene, docs/research/real-scene-v3.md) (laz-310)
- Guest memory on our core: `emu.memory` reads and writes and the per-frame watch list (laz-330)
- A real app on our core: Gen3D's 3D scene (36000 frames, one batch) runs as fast as on Azahar's own core on a quiet
  machine, and its code reads back through `emu.memory`; bad arguments raise `ArgumentError`, `fresh_sd` and
  `Shot.frame_total` exist (laz-430)
- Core lazpy.2: `threads()` lists the guest threads, and `citra_init_ticks_override` seeds the guest's clock; states
  move between lazpy.1 and lazpy.2 both ways (laz-510)
- The 1.0 API freeze: keyword-only run options, `Path` returns, one strict option-profile format read the same way
  by the host and Python, the input-script bounds and the `azhost` exit codes, each with tests (laz-610)
- Depth-stencil readback on MoltenVK: exact on our test app's check (0 bad of 90 on core 88cc6188, the build before
  patch 0011; the release core 64026f4a passes the same test in the full pass) and on a user's own self-test (laz-520)
- Restoring a saved state, then drawing 3D: an Azahar bug crashed the first 3D draw after a state load; our core
  fixes it (patch 0011), with a test-app test, and both user projects pass on it (laz-660)
- New in 1.2.0: the release check prints SKIP or PEND, not PASS, for a check that could not run (laz-821)
- New in 1.2.0: what repeats run to run is written down (`docs/USING.md` section 10a) and tested, with `images.digest` (laz-822)
- New in 1.2.0: errors carry `.workdir` and `.log_path`, and name the log and the newest screenshot (laz-823)
- New in 1.2.0: `images.compare` with pixel limits, the pass/fail example `examples/verdict.py`, and one exit-code table (USING
  section 3) (laz-824)
- New in 1.2.0: the same button pressed twice registers twice when released for one frame between (laz-825)
- New in 1.2.0: a worker ends when the script that started it dies: a kill-on-close Job object on Windows, a kqueue watch on macOS
  (laz-826)
- New in 1.2.0: no window opens on Windows: a window watch during a full run (laz-827)
- New in 1.2.0: `Pool` with two live copies (laz-828)
- New in 1.2.0: a command line: `python -m libazahar doctor` and `python -m libazahar run` (USING section 2a) (laz-831)
- New in 1.2.0: audio capture: `run(..., audio=True)` gives the batch's samples as int16 stereo and the rate (USING section 12b),
  checked on Windows on a two-channel tone app of ours; not yet tested on macOS (laz-832)
- New in 1.2.0: the guest clock no longer depends on the host's time zone: the worker runs in UTC, so on our core one tick
  seed gives one clock on every machine (USING section 10a) (laz-834)
- New in 1.2.0: a rebuilt Windows core with OpenSSL's folders at their Windows defaults (`C:/Program Files/...`)
  instead of paths inside the build's own prefix; the same source and patches as v1.1.0's (laz-835)
- New in 1.4.0: exact-frame inputs on core lazpy.3: `run(..., exact_inputs=True)` (patch 0012), checked on the
  Mac and on the PC's dev core; the C-stick as `CStick` and `set_input(cstick=...)`; a lazpy.2 or stock core raises
  `NeedsLazpyCore` (laz-904)
- New in 1.4.0: the guest fault record: `run(..., stop_on_fault=True)` stops on a guest memory fault with
  `RunResult.fault` (patch 0014, the `pc` approximate), and svc 0x11 returns the processor number (patch 0015) (laz-904)
- New in 1.4.0: a watch list is read once more on the frame the guest exits (USING section 12a); `--elf`,
  `--watch` and `--watch-every` on the command line; `libazahar.elf` (ELF32 symbols) and `libazahar.images.stats`; the
  small probe test app `testapp-probe/` (laz-907)
- New in 1.4.0: host ABI 6 (the state meta ABI stays 3, so v1.3.0 states load); guest memory and thread
  calls are as in lazpy.2 (laz-904)
- New in 1.4.0: the Windows state-load handle leak is fixed in the core (patch 0013, a `std::shared_mutex`
  replaced by an SRW lock in the Vulkan memory allocator class; credit Advanced Micro Devices, MIT, as in `NOTICES.md`):
  0.07 handles per load on the PC's dev DLL against 2.10 before; the strict leak test passes on the attested release
  DLL too (laz-906)
- New in 1.4.0: the macOS core is built fresh for the first time since v1.0.0 (version `-lazpy.3`); the release
  tooling expects both cores new; the attested Windows DLL passed the full suite and a fresh clone on the PC; on the published release, the
  no-compiler route passed on the PC (fresh clone, 559 passed) and on a hosted macOS runner (`macos-live` with `host:
  release`, 532 passed, 44 skipped), and `test-windows-live` on lavapipe passed (78 passed) (laz-912)
- New in 1.3.0: the host, prebuilt: two release zips (macOS arm64, Windows x64) built by `host-bin.yml`, and
  `fetch.sh --host`, which fetches the one for your system against its sha256 pin; no compiler needed (README, "No
  compiler"); run on Windows (a fresh-clone check on the PC) and on macOS (a hosted runner from the published release) (laz-841)
- New in 1.3.0: a recipe for running your own app in GitHub Actions on a hosted macOS runner (`examples/ci/macos.yml`,
  `docs/CI.md`), run in this repository's `macos-live.yml` on the test app (laz-842)
- New in 1.3.0: `examples/gym_env.py`, a gymnasium-style environment over the test app, outside the promise (laz-844)
- New in 1.3.0: the state-boot time bound only records the time on a GitHub-hosted runner; elsewhere it is a gate
  (laz-842)
- New in 1.3.0: the emulator tests in Windows CI, on lavapipe (software Vulkan), best effort (see Windows below)
  (laz-843)

## What does not work yet

- macOS before 15 and Intel Macs. The core needs macOS 15 (see Known limits).
- Linux x86-64 beyond CI: it is built and tested on Ubuntu 24.04 with software Vulkan only (laz-1650). Not tested there: other
  distributions, real GPUs, the camera, NFC tags, local wireless, and several copies at once. No Linux file is released.
- Windows 11 and AMD and Intel GPUs: untested (see Windows below).
- Poll-exact movies: our core exports `lazpy_movie_play`, but its playback loses step once an app starts the ZL/ZR
  service, so the host and Python do not call it (laz-833). Since 1.4.0 `exact_inputs=True` gives the exact frame for
  scripted inputs instead.
- Audio playback: nothing plays sound; audio is captured only (USING section 12b).
- Guest memory and the watch list on Azahar's own core: they raise `NeedsLazpyCore`.
- Any app that is not homebrew: no console keys, no Nintendo system files, no encrypted titles.

## Windows (proven on one PC)

The native Windows build (core, host library and Python layer, no WSL) is proven on one PC only: Windows 10 Pro 22H2,
x64, an NVIDIA GeForce RTX 3060, driver 610.88, Python 3.10.11. There, a fresh clone built from the README's Windows steps
passes the host C tests and the full pytest with the emulator required; its only skips are the by-design ones (no
lazpy.1 Windows core, no `LoadWarning`, no nice values, the symlink test while Developer Mode is off, the thread test that needs
`build/testapp.elf`, which the release test app does not ship, and since v1.2.0 the two audio tests, which need the tone
test app that no release ships). For v1.2.0 the two 3-copy `Pool` tests were left out there (that PC runs at most two
copies); they passed in the macOS CI emulator suite.
- CI adds Windows Server 2025 for the build, the fast tests and the core load test.
- Since v1.3.0 CI also runs the emulator tests there (`test-windows-live.yml`) on lavapipe, MSYS2's software Vulkan
  driver (pinned by sha256), best effort: the job's result is read from its own result step. It passed three
  dispatches in a row and runs on pushes to main. One test is left out there: on lavapipe the depth of cleared pixels
  reads back other than the clear value, while the stencil counts match (`test_stencil_readback_counts`; it runs on
  the PC's GPU and in the macOS CI). The tests that need a second copy (`test_pool_live.py`) are left out too.
- v1.3.0's release candidate passed the full suite from fresh clones on that PC by both routes, the build route and
  the no-compiler one (`fetch.sh --host`): 441 passed, 13 skipped, each by design, 1 expected failure (laz-841). The
  no-compiler run shows that no build step runs; that PC still has a compiler installed.
- Windows 11 and AMD and Intel GPUs are untested.
- A GPU driver with Vulkan is required; nothing Vulkan is shipped.
- The only Windows speed figures are the cost of pictures and of the call log, and the time to save and load a state.
  They were measured on this PC (see "New in 1.7.0", `docs/USING.md` section 12u and "New in 1.10.0"). The instance cap
  stays 4.
- Differences from macOS are in `docs/USING.md` section 15a.

## macOS in v1.3.0

macOS uses the same core as v1.0.0, v1.1.0 and v1.2.0. On the release candidate (commit 124dc56) the hosted CI jobs passed: the fast tests on Python 3.10 and 3.14 (356
passed, 9 skipped each, `test.yml` run 44803599115), and the emulator suite (`macos-live.yml` run 44803605270) had 432
passed, 25 skipped and 0 failed, with the state-boot bound only recording its time on that shared runner; the
recipe's run-and-verdict part printed `verdict ok` on our test app. The skips are Windows-only tests, the comparisons
with Azahar's own core (not given to that job), four inputs that job lacks (a release fixture, the test app's ELF, two
older cores), and the two audio tests (CI has no tone test app). That job builds the host with `make`; the macOS host
zip was built and signed in `host-bin.yml`. After publishing, the no-compiler route ran on macOS too: the macOS hosted runner (`macos-live.yml` run 44809085327, dispatched with `host: release`) fetched the published 1.3.0 host zip with `fetch.sh --host` against its pin, ran no `make` (no `build/obj`), and the emulator suite had 432 passed, 25 skipped and 0 failed, the recipe step `verdict ok` (a hosted runner has
Xcode's compiler, so this shows that no build step runs, not that none is installed).
On Windows, the no-compiler route passed the full suite from a fresh clone on the PC (see Windows above).

## macOS in v1.2.0

macOS uses the same core as v1.0.0 and v1.1.0. The v1.2.0 changes were built and tested on the Windows PC. On macOS
they ran in the hosted CI jobs on the release candidate (commit c0d9d82): the fast tests passed on Python 3.10 and
3.14 (354 passed, 9 skipped each, `test.yml` run 44741219449), and the emulator suite (`macos-live.yml` run
44741224096) had 429 passed, 25 skipped and 1 failed in both attempts, `test_state_boot` (3.3 and 3.4 s against its
2.5 s bound on that shared runner, as at v1.1.0). The kqueue parent watch and the `lsof` slot lookup passed there. Its skips are Windows-only tests, the comparisons with Azahar's own core (not given to that job), four inputs that
job lacks (a release fixture, the test app's ELF, two older cores), and the two audio tests: CI has no tone test app
(no release ships it), so CI never ran audio capture on macOS. It was tested by hand on the Mac on 2026-12-22 (core lazpy.4, built tone app, arm64): the two audio live tests and a split-batch test pass (laz-1610), the pitch is within 0.01% and the live `do --audio` samples equal `run(audio=True)`.

## macOS in v1.1.0

macOS uses the same core as v1.0.0. The emulator suite last passed in full on a Mac at v1.0.0. The v1.1.0 release
candidate ran on hosted macOS CI runners: the fast tests passed, and the emulator suite (`macos-live.yml`) had 292
passed, 14 skipped and 1 failed, `test_state_boot` (5.3 s against its 2.5 s bound on that shared runner). Earlier v1.1.0
runs there also failed `test_k_threads`, which now skips on macOS as on Windows, since the release test app ships no
ELF. The v1.1.0 changes that reach macOS are small: the host also accepts a stock core that names itself `219d743` (and
names it when it refuses a core), the version is 1.1.0, `tools/fetch.sh` has the v1.1.0 pins, and three tests changed (a
skip when there is no test-app ELF, a longer boot wait, and the cross-system state check).

## Known limits

- 2026-12-03: history rewritten (one word removed from every commit and tag; `main` and tags v1.1.0-v1.3.0 moved;
  re-clone). Old ids to new: `docs/commit-map-g9.tsv`
- Runs on Azahar's own core do not repeat exactly; exact repeats are gated on our core only.
- Touch rows 63, 125, 126 and 127 reach the guest one pixel off (HID truncates a float, as in Azahar's Qt build);
  `docs/USING.md` section 5 has the table.
- An ABI-3 host loads ABI-2 and ABI-3 states; an older host refuses newer states, and a state may not load across core
  versions.
- The Windows core of v1.2.0 is a new build (the OpenSSL folder fix): a state made with the v1.1.0 Windows core may
  not load with it; make new states. The macOS core is unchanged since v1.0.0.
- A multi-field record read from guest memory can be torn (some fields from the frame before); the watch list too.
- One `azh_open` per process: the Python layer runs each Emulator in its own worker process.
- Local wireless (new in 1.6.0) needs core lazpy.5. A state cannot hold a
  link, the network password is not checked, and a pass says nothing about radio (`docs/USING.md` section 12g).
- The slot cap counts only libazahar's own workers, not other emulators on the machine.
- On macOS, the core, `libazhost.dylib` and `azhost` need macOS 15 or later (the core's OpenSSL is built for 15).
- The guest's HTTPS finds a CA file only at OpenSSL's compiled-in paths: Homebrew's `openssl@3` on macOS. On Windows the
  compiled-in OPENSSLDIR is `C:/Program Files/Common Files/SSL` (since v1.2.0) and nothing is installed there, so it
  finds none unless one is put at `cert.pem` in that folder (not tested). Homebrew tests do not need it.
- v1.6.0 and earlier: `memory.domains()` and the default `memory.search()` miss the linear heap of every `.3dsx` (it sits at
  0x30000000), and `search(domain="heap")` covers only the heap's first run. Reads and writes by address work. Fixed in
  1.7.0 (laz-1901).
- v1.6.0 and earlier: `python -m libazahar doctor` shows `pid unknown` for held slots on Windows. Fixed in 1.7.0.
- New in 1.7.0: a freeze is written per frame, so the app sees its own writes within a frame; on code it
  may do nothing. From 1.8.0 a freeze on code takes effect with core lazpy.4 and later; that is not
  yet run on the real core. A callback that raises loses that run's result. A killed script can leave a recording's temporary
  files. A long animated PNG is big.
- v1.6.0 and earlier: `azhost` has no `--help`. From 1.8.0, `--help` and `-h` print the usage and exit with 0. An unknown
  first argument prints the usage and exits with 2.
- The promise (semantic versioning from 1.0.0): until 2.0, the Python API, the C functions in `host/azhost.h`, the
  `azhost` command line and exit codes, and the input-script and option-profile formats change only in compatible ways.
  `docs/USING.md` lists them.

## Considered and dropped

- A fuller `SET_MEMORY_MAPS` table: Azahar's core builds it once, so we did not patch it; guest memory comes from our
  core's own read and write calls.
- Savestate parsing as a way to read memory: dropped for the same reason.
- An upstream pull request: Guy decided "no need to submit a pull request, we edit the core to our needs". Any
  upstream patch would first have to follow Azahar's `AI-POLICY.md`.
- Building OpenSSL ourselves so the core runs on macOS 11-14: it needs a core rebuild and a new gate; the release says
  macOS 15 or later instead.
- A scripted download of Azahar's own core: removed before the first release. Our core is the default, and comparisons take
  `LAZ_STOCK_CORE`, a file you download yourself.
- Out of scope (PLAN section 5), one line each:
  - Linux releases: no Linux file is released; the core and the host are built from source.
  - Audio playback: not built (capture is, USING section 12b).
  - Any window: the tool is headless.
  - Patching HID's touch truncation: four rows move by one pixel; documented.
  - Azahar's RPC server and gdb stub: not in libretro builds.
  - Commercial 3DS titles: not supported; the tests in this repository use our own test app. The real-scene speed rows are a
    user's homebrew (Gen3D) running a GBA game supplied locally, not distributed.
  - Encrypted files: out. An unencrypted homebrew `.cia` boots from a copy in the workdir; nothing is put on the
    emulated console.
  - PyPI: the route is a clone and an editable install.
  - Gen3D's adapter: Gen3D's own work.

## Next

- CI on GitHub runners: `.github/workflows/test-windows.yml` (Windows, every push) and `test.yml` (macOS, started by
  hand).
- Gen3D's adapter (Gen3D's own work).
