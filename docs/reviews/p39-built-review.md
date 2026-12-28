# Phase 39, as-built review (branches p39-hunt and p39-shotfix)

**Verdict: BLOCK**, until blockers 1 and 2 are cured. Both are small. The rest of the hunter does what the plan says,
and the host fix is right; findings 3 to 9 should go into the same round.

How checked: the code of both branches was read; `test_p39_hunt.py` ran (7 passed); findings 1, 2, 4, 5 and 6 were
reproduced with small Python scripts and a stand-in emulator. No real emulator was run for this review. Line numbers
are those of the branches; `hunt.py` is `python/libazahar/hunt.py`.

## BLOCKER

**1. `--out` can delete a folder of the user.** `hunt.py:582-588` and `:622`. `_out_folder` refuses only a folder that
holds `report.md` or `finding-*`. The hunt then plays in `OUT/work` and always removes `OUT/work` at the end.
Input: `hunt LIB.ini --out .` in a project that has its own `work/` folder. Tried: a file in `work/` was gone after a
clean hunt that found nothing.
Cure: refuse `--out` when the folder exists and is not empty (and change the sentence in USING). `--replay` has the same
shape with `FOLDER/replay` (`:633`, `:640`): refuse if it exists, or use a fresh `tempfile.mkdtemp` inside the finding.

**2. One emulator error outside `emu.run` ends the whole hunt and loses every finding.** `hunt.py:363` and `:379`
(`_digest`), `:314-328` (`_start`), `:535-547`, `:617-624`. Only `emu.run` is guarded. These come out as errors:
- `emu.screens()` in a look raises `HostCrashed` or `HostTimeout` (its limit is a flat 30 s, which a very busy machine
  can pass). A real crash there is also a missed finding.
- The picture before it kills the worker: `_picture` hides that, and the next `run` raises `HostError: the emulator is
  closed`, which `_batch` does not catch.
- Opening an emulator fails in session 20 of 24, in the shortening or in the proof (for instance the app is rebuilt
  during a long hunt).

Then the other sessions are cancelled, `work` is removed and no `report.md` is written. Tried with a `HostCrashed` in a
look, and with a `BootError` when the third session opened: the output folder was empty both times. USING says only that
a state that cannot be made, or no free slot, ends the command.
Cure: (a) put the looks and pictures under the same `except` arms as `run`, and treat a closed emulator as
`HostCrashed`; (b) when a session or a shortening raises, keep the finished sessions, write each finding with its uncut
steps as `unconfirmed`, write the report with a line "ended early: ...", then return the error's exit code.
Test: `Stand` in `test_p39_hunt.py` can carry both (raise in `screens()`; raise when the second one is opened).

## SHOULD

**3. Shotfix: a shot after a load now ends a live session.** `_live_holder.py:1518` (`load-state`) and `:1641` (`back`)
set `have_frame = True`, so the holder does not refuse the shot. The host does, with a plain `HostError`, and
`_handle` (`:659`) ends the session on any `HostError`. Inputs: `live load-state N P --no-show`, then `live shot N` or
`live do N "shot; wait 4"`; the same after a `live back` that lands on a saved point. `live save-state` at that moment
is worse when its drain runs 0 frames: the state is written, then its picture (`:1502`) ends the session. Before the fix
this read an old image, or crashed. (Read in the code, not run.)
Cure: in `_take_shot`, turn a `HostError` into `ArgumentError("no frame yet: run a do first")` while the emulator is
open; in `_save_state`, no picture instead of an error. Test: `test_save_and_load_state_verbs` in `test_live_cli.py`
already loads with `--no-show`; add the shot there, with the fake refusing it.

**4. The extra presses are missing from `steps.txt`.** `hunt.py:373-385`. The presses that test a still picture are not
in the session's events. If one of them causes the crash, the finding does not show it. Tried: an app that faults on
START gave the steps `wait 1199`, `press A 8; wait 1`, marked as confirmed. The user follows them by hand and sees
nothing. `--replay` works only because it presses START again itself. After a probe that did change the picture, all
later steps of that session also depend on presses nobody wrote down.
Cure: record the probes that ran in the Outcome and write them as a line in `steps.txt` and `place.txt` ("extra presses
at frame 1200: B, A, START"); say in USING that `--replay` repeats them.

**5. `--replay` can say "nothing fails" when nothing was fixed.** `hunt.py:641-643`. Tried: (a) a finding marked
`unconfirmed` gives exit 0 and never mentions the mark, though it already failed to repeat once; (b) the app closes
itself before the failing frame: also "nothing fails", exit 0.
Cure: add "this finding was never confirmed" in (a); say "the app closed itself at frame N, the failure was not
reached" and exit 1 in (b). In USING, after "run it after your fix": one clean run is a good sign, not a proof, because
a rebuilt app gets a new start state and other timing.

**6. A stripped `.elf` beside the app stops the hunt.** `hunt.py:575-579`. The default file is passed as if the user had
named it, and an explicit `elf=` without symbols raises `NoSymbolTable` (a broken one `ArgumentError`). Checked on a
stripped copy of the probe app. The user never named that file.
Cure: for the default only, try `elf.symbols(beside)` and use None on `ArgumentError`, with one line saying so.

**7. `stop_on_fault = no` of the library is ignored without a word.** `hunt.py:391`. USING (state library) offers that
key for apps with a known harmless bad access. In such an app every session ends at that access, and nothing behind it
is ever tested.
Cure: one sentence in 10c. Honouring the key can wait.

**8. Big folders stay until the end.** `hunt.py:530-531`. Only sessions without a finding are cleared. With 24 sessions
that hit one crash, 24 work folders with their SD cards stay until the hunt is over.
Cure: after each session keep `host.log` and the PNGs and delete the rest.

**9. What `stuck` cannot see is not said.** `hunt.py:366-367`. It takes four equal looks, so `--frames` under 1200 can
never report `stuck`, and a hang in about the last 900 frames of a session is listed as `ok`.
Cure: one sentence in 10c.

## NIT

- `hunt.py:498-501`: a `guest_exited` line has no frame, so a session that ran 40 of 3600 frames looks like a full one.
- `hunt.py:161`, `:409`: two bugs that both die inside one helper (`memcpy`, `strlen`) are one finding. This is the
  plan's choice; say it in 10c.
- `hunt.py:241-243`: when the app fails with no input, the steps are the whole `wait N`, not cut after the failure as
  USING says.
- `hunt.py:613-617`: a first emulator that cannot open leaves an empty `LIB-hunt`, so the next default is `-2`.
- `docs/USING.md`: section 10c stands before 10b.
- Merging both branches gives one conflict, in `docs/storage/in-use.tsv`. USING merges by itself.

## The hunter's 1-frame first piece: keep it

The "before" picture needs a frame after the load, and with the host fix a shot before it is refused, so the picture
would simply be missing. Only the comment at `hunt.py:352` changes: "is refused", not "crashes the worker".

## Checked and found right

- Host fix: all four ways to load are covered. `load_state`, `Emulator(state=)` and `back` go through `restore_core`, the
  raw load through `azh__state_mem_load`; these are the only two `unserialize` calls in `host/`. The library runs frames
  before its picture; `stems` takes none.
- The shotfix live log ends with 13 passed and 1 error: `build/testapp-camnfc.3dsx` is not built in that worktree. That
  is no fault of the fix, but that test (`back` with pictures and a tag) has not passed there yet.
- Plan review findings 1 to 8, 10 and 11 are true in the code; 9 (the comparison) is left out as decided.
- Same command, same sessions: seeds, chords and the order of states do not depend on `--copies` or on who ends first.
  At most 3508 steps were made for `--frames 36000` in 720 tries; the limit is 4096.
- Shortening: compares the key, never runs a list twice, stops at 60 runs, and is proven in a new emulator, else marked.
- `--copies` above the machine's slots waits; one hunt job never holds two slots. Emulators are closed on every way out.
- The user's states and app are only read; each emulator has its own SD card.
- Privacy: no private project name, real email, home path or game content in either diff; commits use the no-reply
  address.

## Not verified

- With a real emulator: `guest_error`, `guest_break`, `HostTimeout`, `HostCrashed`, more than one session, no `.elf`. The
  code for them was read and looks right apart from blocker 2. One cheap proof: give live test H2 `--sessions 2`.
- Windows: nothing was run. No path, lock or process-start problem was seen in the code.

## Re-check (hunter 39f0a284, live session af125504)

**Verdict: OK.** Both blockers are cured and findings 3 to 9 are done. Four small things are open; none holds the merge.

How: the changed code was read, and my stand-in scripts ran again on the new code. `test_live_cli.py`,
`test_live_recipe.py`, `test_p21_rewind.py` and `test_p39_hunt.py` ran on the shotfix branch, which has the hunter
merged in: 60 passed. No real emulator was run; the two live tests are the builder's result.

- **1 cured.** The user's `work`, `replay`, `work-abc` and `s00` folders in `--out` were untouched after a hunt.
- **2 cured.** A crash or a timeout in a look, and a picture that kills the emulator, are findings. An emulator that
  cannot open (third session, or in the shortening) leaves a report with the finished sessions and their findings.
  No emulator stayed open.
- **3 cured.** After `load-state --no-show` a shot is refused (exit 2) and the session lives; `save-state` then has no
  picture. The builder's note on `back` is right: a `back` that works drops the points at its target, so `at_point` is
  false and a shot is allowed; only a replay that ends before its first frame is refused.
- **4 to 9 cured.** Exercised once and right: Ctrl-C (raised inside Python), the `--replay` answers, the note on an
  unusable `.elf` (junk, empty, cut off, unreadable), the extra-press lines, and the trimmed folder (log and pictures).

**A non-empty `--out` that is not refused: fine.** The hunt writes `report.md` and `finding-*`, and refuses at the start
when either is there. Its work folder comes from `mkdtemp`, and only that is removed. Nothing of the user's is overwritten
or deleted.

Open:

- SHOULD, `hunt.py`, `write_finding` and `replay`: a finding kept because the hunt ended early is marked "the short list
  did not fail in a new emulator", and `--replay` says "it did not fail again in a new emulator". Neither was tried. The
  user may put a real crash aside. Cure: for these write "not tried again: the hunt ended early", and let `--replay`
  print the text of that line.
- SHOULD, `_hunt_cli.py:52-58`: when a hunt ends early, the place of the report is never printed, and the default folder
  may be `LIB-hunt-3`. Cure: `say` the report's path in the `finally` of `_hunt_in`.
- NIT, `_hunt_cli.py:56-58`: Ctrl-C during `--replay`, or while an old state is made again, also prints "the report holds
  what was finished", but there is none. The cure above lets this line be just "interrupted".
- NIT, `hunt.py`, `_symbols_file`: the note puts the full path of the `.elf` into `report.md`, which otherwise has names
  only. Cure: replace the path by the file's name.

Not verified: Ctrl-C in a real terminal with running emulators; Windows.
