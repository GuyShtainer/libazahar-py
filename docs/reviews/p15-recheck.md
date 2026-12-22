# Phase 15 re-check: the fixes after the as-built review

Range: `git diff 437b365 f7017ad -- python tests docs/USING.md`. HEAD was 983d8b9; those paths are identical there.
H = `<repo>/python/libazahar/_live_holder.py`.

**Verdict: SHIP WITH CHANGES.** Two changes, then two small ones. The first-frame rule is right.

How each point was checked:
- "Run" = four throwaway tests on the fake-emulator holder, with the failure planted, outside the repo
  (`<scratch>/p15recheck/test_recheck.py`, output in `out.log` beside it).
  They print the replies; "4 passed" only means the scripts ran.
- "Read" = from the code only.
- Not done: the repo's own test suite, the real core, Windows. The lane's gate line was not repeated.

## Changes, high to low

### 1. A disk that is still bad at load-state or reset ends the session (finding 4 only half closed). Run.
H:386-387 guards the flush of the old recipe, but H:413 flushes the new one with a bare `self.recipe.flush()`. That
raise leaves `_load_state` / `_reset` after the guest was already loaded or reset, and `_handle` ends the session.

Sequence: start; save-state; block `recipe-1.txt.tmp` and `recipe-2.txt.tmp` (a full disk blocks both);
`do "hold A 2"` -> ok, `recipe_failed`; `load-state` -> exit 13, `end.reason` "crashed", IsADirectoryError. The same
with `reset`. So "every later reply carries recipe_incomplete" is never reached; only the ending reply and record do.
`test_4_a_failed_flush...` (`<repo>/tests/python/test_p15_fix15.py`) misses it because it blocks only `recipe-1`.
The bare flush is older than this diff, but it defeats the fix.

Fix: at H:413 use `self._flush_recipe()` when not `first` (a boot may still fail hard). The later flushes retry, and
`recipe_failed` already tells the caller. Test: the sequence above, expecting exit 0 and both keys.

### 2. A dropped connection tells the client the holder died, while it lives. Run. New with this diff.
H:466-474 drops the connection when the authentication thread cannot start, and the holder lives on. The client gets
EOF in `_exchange` (`<repo>/python/libazahar/live.py:562-580`) and raises `_gone()` (:528-534), which finds no
`end.json` and makes one up.

Sequence: `do` while the thread cannot start -> exit 14, SessionEnded, "live session rd is not running (ended:
holder-died)". The next `do` on the same session -> exit 0. A caller that believes the first answer gives up a live
session (its emulator and slot stay taken until the idle limit), and a `start` under that name should say "already
running" (read). `test_3b` asserts only a non-zero exit, so it passes.

Fix: in `_gone()`, when there is no `end.json` and `_alive(self.folder)` is true, raise a HostError such as "the holder
dropped the connection; the session is still running". The text should not promise that the call did not run: the same
path serves a connection lost after the request was sent. Test: 3b also asserts the class and the text.

### 3. The marker write catches only OSError (H:598-601). Run. Low, new with this diff.
If `last.json` fails with MemoryError and the marker's `write_text` does too, the error leaves `_write_last` and the
loop's catch ends the session as "crashed" (exit 13) after a call that ran. Out of memory is the case this phase is
about. Fix: `except Exception` there.

### 4. Two lines of text. Read. Low.
- USING.md, stop in a later frame ("let go with `down KEYS; wait 1; up all`"): `do` is refused while the session is
  stopped, so say "after `continue`".
- The refusal text of `last` implies a later call will write it. After an ended session none will.

## The five questions

**Q1. Are the 8 findings closed?**
| Finding | State |
|---|---|
| 1 | closed for a stop at 0 frames in all three places: the emulator's held input, the holder's, the recipe |
| 2 | closed for frame 1; a stop in a later open frame is documented only, by design (change 4) |
| 3 | closed in the holder; the client's answer is wrong (change 2) |
| 4 | closed if the disk recovers first, or if only the old file is blocked; else open (change 1) |
| 5, 6, 7, 8 | closed (7 adds change 3) |

**Q2. First-frame rule: right, by reading the host and the core patches.** `frames == 0` with a debug stop always means
that batch frame 1 is open (`<repo>/host/run.c:416-457`).
- Stop, continue, stop again at 0 frames: the second call has no records, held input stays, and start+1 is still the
  same open frame.
- `continue` with no records: nothing is added, held input is unchanged.
- Watchpoint stop: the same path as a breakpoint.
- `step`: changes neither the held input nor the waiting releases; those go in at the next `continue`.
- The recipe puts the same record on the same frame. One limit, older than the diff: after a stop, `continue` latches
  the open frame's input at once (`<repo>/host/mem.c:94-109`), so the guest may see it up to one frame earlier than in
  a replay. USING.md already says that a run that hit a breakpoint is never equal to one without.
- Not settled: a frame that completes during `step` is not added to the frame count (`<repo>/host/dbg.c:204-232`,
  older than the diff).

**Q3. The marker.** Restart under the same name: the whole old folder moves to `_ended/`, so it cannot stay. Reset: a
successful write removes it. Ended session: it can stay for good, but then `last.json` is stale or gone, so nothing
good is refused. One path does refuse a good file: `last.json` is written but the marker's unlink fails (H:591-594,
OSError swallowed), until the next successful write. Rare; no change asked. Read.

**Q4. Entries lost between the last flush and the end record: none found.** Entries are added only in `_after_run`,
`_new_segment` and `_save_state`, all before `_end` or under `serve_lock`. The earlier flush catches every Exception,
so it cannot stop `end.json`, the reply or the close. Read.

**Q5. Guard in `run`, dropped connection.** No double end (`self.ended`), no leaked lock or slot found, no client that
hangs: the dropped client gets EOF at once, with the wrong message (change 2). One narrow race: if the main loop raises
while the watchdog is inside `_end`, the guard's `_end` returns at once and the process may exit before the watchdog has
finished its clean-up. The process exit frees the lock and slot; slimming may be skipped. No change asked. Read.

## Seen on the way, older than the diff, not proven
A `do` with its automatic shot that stops at 0 frames before any frame was delivered (the first `do` after a start or a
reset) calls `_take_shot` (H:729-730). The host answers "no frame has been delivered yet" (`<repo>/host/run.c:184`),
which would end the session as "crashed". The real-core test uses `--no-shot`, so it does not cover this. Worth one
real-core check: start, `break add` on a function in the first frame, `do "wait 30"` with the default shot.
