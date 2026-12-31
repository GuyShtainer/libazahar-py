# Examples

Run each from the repository folder, with the Python layer installed (`.venv/bin/pip install -e .`; on Windows the
venv's programs are in `.venv/Scripts/`, so `.venv/Scripts/python examples/quickstart.py`) and
`build/testapp.3dsx` in place (see the README's Install). Each uses only the standard library and the package (except
`gym_env.py`, below), prints `<name> ok` as its last line, and exits non-zero with one plain line when a check fails.
Each reads the core from `LAZ_CORE`, else the library's default.

- `quickstart.py`: boots the test app, holds A, takes a shot, checks the frame count, both screen sizes and A in the
  app's log. Either core. `.venv/bin/python examples/quickstart.py`
- `steps_and_states.py`: drives the test app with `Emulator.do`, links a made-up game file onto the SD card, saves a
  state without it (`leave_links_out=True`), loads it and checks the file is back. Either core.
  `.venv/bin/python examples/steps_and_states.py`
- `pool_shots.py`: five instances through a `Pool`, one shot each, in separate folders. Either core. It warns that
  `Pool(5)` is above the default cap of 4, so the fifth job waits for a slot; that is the cap working.
  `.venv/bin/python examples/pool_shots.py`
- `memory_watch.py`: reads the test app's 32-byte record with the watch list and `emu.memory`. Our core only; on
  Azahar's own core it prints `needs our core: see README, Two cores` and exits 3.
  `.venv/bin/python examples/memory_watch.py`
- `debug_break.py`: stops the test app on a breakpoint at `bp_target` (prints the reason, pc and r0), steps one
  instruction, then stops on a write watch on `watch_word` (address, value, size, `pc_exact`) and runs on. Our core only;
  on Azahar's own core it prints `needs our core: see README, Two cores` and exits 3.
  `.venv/bin/python examples/debug_break.py`
- `past.py`: the test app stores a bad address, copies it to a pointer and crashes reading through it;
  `emu.past.fault()` finds that read and `emu.past.changed()` names the frame and function of each write. Our core only;
  needs `build/testapp.elf` too. `.venv/bin/python examples/past.py`
- `verdict.py`: runs the test app with `run_until` on a line it writes (`booted f=`) and exits by the table in USING
  section 3: 0 pass, 1 the test failed, 2 bad argument, 3 boot failure, 10 the guest exited, 11 a guest error, 12 timed
  out, 13 the worker or host crashed (or could not run). The test app writes no PASS or FAIL
  line, so the example waits for that log line; point `RESULT_FILE` and `PASS_TEXT` at your own app's result file.
  `.venv/bin/python examples/verdict.py`
- `ci/macos.yml`: a GitHub Actions workflow that fetches the prebuilt host and core and runs your app through your copy of
  `verdict.py` on a hosted macOS runner. Not run from here; the walkthrough is `docs/CI.md`.
- `gym_env.py`: a gymnasium-style environment over the test app (top screen as observation, reward read with
  `emu.memory`, `reset` loads a state and releases every input). Outside the promise; needs `pip install gymnasium`
  and our core. `.venv/bin/python examples/gym_env.py`

Run `nice -n 10` on a shared machine. Each example makes its folder under `runs/`, which git ignores.
