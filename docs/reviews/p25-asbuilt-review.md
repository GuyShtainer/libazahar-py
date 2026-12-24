# p25, the host and Python side: as-built review

**Verdict: SHIP WITH CHANGES.** No blocker and no wrong behaviour of a control was found. One small message bug (F1),
two gaps where tests stay green on broken code (F2, F3), one nit (F4).

Reviewed: `git diff main...p25` for `host/`, `python/`, `tests/python/`, `tests/hostfake/`, `testapp/`, `testapp-tone/`
at `13061689`. The branch is now at `f3499138`; between the two only `core/README.md` changed among the code folders, so
the line numbers below fit the tip. Nothing here ran on a real core.

## Findings

### F1. MINOR: the host's own sentence for an encrypted app switches off Python's better one
`host/controlsev.c:216-234`, `python/libazahar/emulator.py:59-61` and `:724`, `tests/python/test_p23_wiring.py:20`

- `azh__boot_text` now replaces the core's sentence with "`<base name>` is encrypted. libazahar runs unencrypted homebrew
  only." Python looks for the core's two old sentences (`CORE_ENCRYPTED`), which the new host never passes on. The
  `except BootError` branch that raises `encrypted_error(self._app)` is therefore dead with this host.
- Failing input: an encrypted app of a kind that only the core opens (a compressed `.zcxi` / `.zcci`). Plain `.cxi`,
  `.cci` and `.cia` files are caught earlier by `check_plain` and are fine.
- What the user gets: the base name instead of their path, plus the evidence tail that a plain refusal should not have.
  With `patch=` or `mods=` the name is that of the boot copy, not of their file.
- Shown with the fake worker: it raised the new host's text for `app.zcxi`; the error began `app.zcxi is encrypted.` and
  not `<full path>/app.zcxi is encrypted.`
- The test stays green because it feeds only the two old core sentences.
- Smallest fix: add "is encrypted. libazahar runs unencrypted homebrew only" to `CORE_ENCRYPTED` (keep the old two for an
  older host) and the host's full sentence to `CORE_TEXTS` in the test.

### F2. MINOR, test gap: four of the six re-sent controls can be deleted and the host test stays green
`tests/hostfake/test_controls.c:87-96` (code: `host/controls.c:450-478`)

- `test_reapply` sets only the battery and the slider. Each of these edits to a copy, rebuilt each time, left
  `test-controls` green: no re-send of the steps; of the voice mask; of the cheat switches; of the texture watch; a wrong
  cheat value (`kept.cheat[i]` without `- 1`). Deleting the slider's re-send turned it red, so the method works.
- The code is right as written. Planned live row L1 covers the steps; no live row clearly covers the mask, the cheat
  switches or the watch after a load.
- Smallest fix: set all six in `test_reapply` and extend the expected string. The fake core already records them, so no
  new test is needed.
- Two more edits stayed green but have a planned live row: no `tex_frame()` (L5), no clearing of translated code (L1).

### F3. MINOR, test gap: rewind of the battery, cheats, mutes and POWER is unproven by the committed tests
`tests/python/test_p25_controls.py:136` (code: `python/libazahar/_rewind.py`, `_CONTROLS`, `_read_controls`,
`_copy_controls`, `_replay`)

- P3 uses the lid, slider, steps and texture watch only. Six edits stayed green in `test_p25_controls.py` and
  `test_p21_rewind.py`: battery never read; cheats never read; all cheats under one key; battery fields not merged;
  `muted` not copied; POWER not repeated. Two others went red (controls not sent after the load; lid not repeated).
- The code is right in a model: 600 random runs (all controls, callbacks, `reset()`, runs, `back()`), each compared frame
  by frame with a straight run, all passed. Broken versions of the code failed between 1 and 343 of them.
- Smallest fix: in the existing P3 test add one battery change in two parts, two cheat switches, one mute and one POWER
  press. No new test.

### F4. NIT: a held `voices`, `gpu` or `cheats` object gets round the Wireless refusal
`python/libazahar/emulator.py:1453-1529`

- `emu.voices` raises `StateError` in a Wireless link, as USING says. An object fetched before the link opened does not
  check again: `v = emu.voices`, then link, then `v.mute(3)` still sends. By reading only; the probe's output was not seen.
- Smallest fix: call `_refuse_in_group()` in the request path these objects use, not only in the properties.

## Tried and disproved

- Lost, repeated or late controls over load, raw load, reset, boot from a state, `back()` and `close()`: the kept values
  are set only after the core took them, sent again after each load and reset, and forgotten on bind and close. The lid
  and POWER are not kept, as `azhost.h` says.
- A pool job seeing the last job's controls: each job gets a fresh `Emulator`.
- Old host with new Python: a clear `HostError`. Old core with the new host: all, none and half of the exports are handled.
- Load while stopped at a breakpoint: refused before this change too; only the text is better.
- Steps above 65535 at the C edge: the core refuses them, the same class of error as in Python.
- Cheats past the 4095 the host keeps: documented in `azhost.h`.
- "decrypted" matching a file name by accident: the core's messages carry no path.
- `testapp/` and `testapp-tone/`: without the new keys nothing changes (by reading).

## What was run (from a copy, since deleted)

- `test-host`: 309681 checks, 0 failed. `test-controls`: 13 checks, 0 failed.
- `test_p25_controls.py` and `test_p23_wiring.py`: 11 passed. `test_p21_rewind.py` passed as the base of F3.
- The edits and the model named above.
- **A slip:** one last command also started a wider `tests/python` run (everything without "live" in its name) from the
  copy. It ran for a few minutes and was stopped unfinished; it gives no result. It could not boot an emulator: the copy
  had no host library, no test app and no patched core, and no variable named one. No process of it is left. The machine
  lock was not taken.

## Not checked

- Anything on a real core or emulator, so also the live rows L1 to L6, which are not written on this branch.
- Windows and Linux builds. One open point there: how the host opens a path with non-ASCII letters on Windows.
- Behaviour of a real console.
