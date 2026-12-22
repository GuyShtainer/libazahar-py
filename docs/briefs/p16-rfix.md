# Brief: fix round of the phase 16 as-built review (laz-1600)

Read first: `docs/map/rules.md`, `~/.claude/python-golden-rules.md`, findings S1, S2, N1-N4, N8, N9 in `docs/reviews/p16-r-report.md`.
You work only in your worktree `.claude/worktrees/p16-rfix` (branch `p16-rfix`). Python, tests and docs only: no core, no host C, no PC, no emulator
(the fake emulators of the fast tests are enough). No push. Commit there with exact paths, identity `Guy Shtainer <293649481+GuyShtainer@users.noreply.github.com>`.

## Build
1. **S1, `python/libazahar/wireless.py`** (`close()` at 457, the cleanup of `open()` at 278).
   - One helper closes every copy even when one `close()` raises (KeyboardInterrupt included), then raises the first error.
   - `close()`: the thread pool's shutdown sits inside the `try`; `_closed` becomes true only when all is done, so a second `close()` finishes an interrupted one. A second `close()` after a finished one stays a no-op. After an interrupted close, `run` must still refuse with a clear error.
   - `open()`: after an interrupted cleanup no copy stays open and no slot stays taken.
   - Keep the present rule: an error of switching wireless off is raised only when the link does not own the copies.
2. **S2, `python/libazahar/_cli.py`** (`_save_tag` 246, `command_run` 462).
   - Before the boot: `--nfc-out` naming a folder, or an existing file that cannot be written, is a UsageError like the parent-folder check beside it. Do not create or change the file in that check.
   - A write error after the run: the `--save` state is still written and the result still printed (JSON too); the error is told on stderr, and in the JSON where the other failures put theirs; the exit code is the one the table gives an OSError.
3. **N1**: a picture path with a NUL character gives the library's own error, not a raw ValueError (`_picture_in.py:128`).
4. **Docs, one sentence each, plain words** (`docs/USING.md`): N2, N3, N4 (`LAZ_ANY_CORE` names the present core), N8 ("up to about 15 seconds on our Mac"), N9 beside the tag limits.
Not yours: N5 (next core build), N6 and N7 (release list), S3 (the main loop).

## Tests (fast tier, beside the existing ones for each module)
| Behaviour | Input | Pass |
|---|---|---|
| Ctrl-C while copy 0 closes | fake copy 0 raises KeyboardInterrupt from `close` | KeyboardInterrupt comes out; copy 1 is closed; a second `close()` finishes; slots free |
| Ctrl-C inside the pool's shutdown | shutdown raises once | the same |
| `open()` fails, one cleanup close is interrupted | the second boot fails, the first close raises | no copy open, all slots free |
| `--nfc-out` is a folder; is a read-only file | fake emulator | usage exit code, nothing booted |
| the write fails after the run | the check passes, the write raises OSError | state saved, result printed, code of the table |
| NUL in a picture path | `load_picture` | the library's error |
Each new test must be red on the old code: show it once per row (stash the product change). Skip the read-only row where the file mode is not honoured (root, Windows).

## Gate, once, on the last commit
The touched test files while you work. At the end `nice -n 10 /usr/local/bin/python3 -m pytest -q -m "not slow"` in three slices of test files side by side, or two when the 1-minute load is over 30: 0 failed; `python3 -I tools/docs_check.py`: no FAIL. Launch it in the background and wait for its end; never sleep-poll.

## Hand-back
Report to `/tmp/libazahar-py-p16-rfix-report.md` (no home path, no hardware address): commits, a red and a green line per row, skips. Reply in about 12 lines. Stop after about 80 calls.
