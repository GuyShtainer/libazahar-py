# Phase 15 as-built review (laz-1500, laz-1510, commit 562cf8e)

Reviewed: `git diff d9fd2c4 37ef250 -- python tests docs/USING.md` in
<repo>. Files below are relative to that folder;
H = python/libazahar/_live_holder.py. No checkout was edited. No emulator, PC or pytest run was made by this review.

## Verdict: SHIP WITH CHANGES

Fix 1 and 3 before release. 1 is a regression of 562cf8e with a one-line fix. 3 is a planned guard that was not built.
2 needs either a code fix or a docs correction, because the new `combo` text promises something that does not hold.

"Proven" means a scratch script in <scratch>/p15review/ showed it. The scripts
for 1 and 2 use the real Holder, `fold` and `held_after` over a MODEL of the host: it applies the records of the frame
a breakpoint leaves open and reports one frame fewer, as host/run.c:430-434 does by reading. Neither was run on a core.

## Findings

### 1. HIGH. A release waiting for frame 1 is forgotten when a breakpoint stops in frame 1 (H:667, with emulator.py:587)
Proven on the host model (f12.py); the control with the old `set_input` behaviour is clean, so it is a regression.
- Input: `do "hold A 10"`; `break add SYM` (code that runs every frame); `do "wait 30"` stops in frame 1, `frames` 0;
  `continue 5`; `do "touch 10 10 4"`.
- Result: the host applied the release, but `held_after(records, 0, prev)` leaves `Emulator._held` at "A down", and the
  holder drops `pending` as delivered. The touch then folds from "A down": the guest sees A pressed again and it stays
  down. `up all` does not release it, since the holder thinks nothing is held. The recipe has no A.
- Smallest fix: clear `pending` only `if ran > 0`, as the except branch already does. Frame 1 is still open, so sending
  the release again there changes nothing for the guest. Checked with a patched copy in memory (f1fix.py): A stays up.

### 2. MEDIUM. Inputs of the very frame a breakpoint stops in are down in the guest but unknown everywhere else (H:689, H:850, emulator.py:587; docs/USING.md:130)
Proven on the host model (f12.py). Older than phase 15, but the new `combo` docs rely on it.
- Input: `do "combo touch 160 120 keys A 30"` with a breakpoint in the input handler, stopping in frame 1.
- Result: the guest holds touch and A. `Emulator._held`, `Holder.held` and the recipe say nothing is held. USING says
  "everything stays held; let go with `up all`": that compiles to no item, so A stays down (shown). The recipe lacks
  the press during `continue`, so a replay differs.
- Fix: count the open frame in all three places. `frames == 0` with a stop always means frame 1 is open, so that case
  needs no new data. For a later frame the host knows (`azh__dbg_midframe`) but the result does not carry it; do not
  add 1 blindly, because a stop can also land on a finished frame. Floor if not fixed now: correct USING:130 and name
  `down A; wait 1; up all` as the way out.

### 3. MEDIUM. An error outside a call still kills the holder with no reason (H:245-246, H:451)
Proven (f3.py: `Thread.start` raising). docs/plans/phase-15.md:92 says "`run` keeps a wrap only for errors outside a
call"; there is none.
- Input: low commit, the case laz-1510 is about. `_authenticate` starts a thread per connection;
  `RuntimeError: can't start new thread` or a MemoryError leaves `_loop` and `run`.
- Result: `run` raises, `ended` stays False, no end.json, the emulator is not closed by `_end`. The caller sees a dead
  holder without a reason. The same holds for the watchdog thread's start at H:245.
- Smallest fix: in `run`, wrap the watchdog start and `_loop()`; on an exception log the traceback and call
  `_end("crashed", error=...)`. Better also: a failed `worker.start()` drops that one connection.

### 4. MEDIUM. load-state or reset after a failed recipe write loses the old segment's entries, and the flag clears (H:396)
Proven (f4.py).
- Input: the write of recipe-1.txt fails during `do "hold A 2"` (`recipe_failed` true); the disk recovers; `load-state`;
  `do "wait 2"`.
- Result: recipe-1.txt has no trace of the first `do`, and `recipe_failed` is gone from the replies. USING:250 says
  "the next successful flush writes everything". `live recipe --segment 1` replays an incomplete file silently.
- Smallest fix: call `_flush_recipe()` on the old recipe at the top of `_new_segment`; if it fails, keep a lasting
  flag naming that segment.

### 5. MEDIUM on the stock core, older than phase 15. A guest exit raises NameError instead of "exited" (emulator.py:577)
Proven for the function (fexit.py: `_run_reply` with an "exited" answer raises `NameError: name 'audio' is not defined`).
- `audio` is a parameter of `run`, not of `_run_reply`. The branch is reached when the worker process itself ends with
  the guest-exited code during a run (`_client.py:322-324`). Our core normally answers with a result instead.
- Result, read only: `_handle` turns it into `crashed`, exit 13, where USING promises `exited`, exit 10. This is
  exactly a hidden reason, so it belongs with laz-1500 even though the line dates from November.
- Smallest fix: `if audio_file is not None` in place of `if audio`. Add a unit test with a fake client.

### 6. LOW. A reply that cannot be built turns a call that worked into exit 13 (H:580; USING:250)
Proven for the function (f4.py, last line). An ok reply (`exit_code` 0) becomes `ok` false, 13; for `stop`, `end.exit_code`
is 0 beside it. USING says "the same `exit_code`". After a `do`, a caller may retry and send the inputs twice.
Fix: say in the message and in USING that the call did run and must not be repeated.

### 7. LOW. A stale last.json can survive (H:570)
Read only. If both the replace and the unlink fail (another program has the file open on Windows), `last` shows the older
reply unmarked, against USING:250. The `do` reply itself does carry `last_json_failed`. Fix: remember the failure in
the holder and refuse `last` until a write works; the client's own read of an ended session stays exposed.

### 8. LOW. The end record does not say the last recipe write failed (H:1155)
Read only. The final flush runs after end.json and the reply; its failure reaches only holder.log, so a later
`live recipe` of the ended session is incomplete without a warning. Fix: flush before the record is built.

## Tests that pass with the feature broken
- Commit check on the real machine, tests/python/test_live_spawn_win.py:178: `0 < x < 1024`. Plant `ullTotalPageFile` or
  `ullAvailPhys` in place of `ullAvailPageFile`: still passes. Compare with an independent reading.
- The last catch in `_loop` (H:423, "anything else out of a call"): no test. Plant: delete that `except`; nothing fails.
  The missing wrap of finding 3 has no test either.
- Pending release meeting a breakpoint in frame 1: no test. The fake cannot show it: tests/python/fakeemu.py reports the
  stop frame as run and keeps no held state. Plant: finding 1 itself.
- A pending release across save-state: no test checks the recipe record. Plant: drop the trailing record in `_after_run`.

These come from reading the tests; the plants were not run.

## Small notes
- save-state, load-state and reset send the waiting release at once with `set_input`, not on a frame edge. USING:136
  ("applied exactly at the start of the next frame run") does not mention it.
- `COMMIT_PER_SESSION_GB` = 0.6 is still a placeholder until the PC lane measures it.
- Two starts at the same moment can both pass the commit check. The RAM check has the same race.

## Checked by reading and found sound
- Held-back releases: order (waiting items first, a later item on frame 1 wins), several zero-frame `do`s, `wait 0`
  refused, a refused run keeps them, `--no-exact` sets at once, the new segment's first record after load-state and reset,
  `stop`/idle/alone with one waiting, peek/poke and `step` not touching them.
- Endings: order in `_end`, each step guarded, traceback logged before `_end`, second try of end.json after the emulator
  closes, slot and lock released, the client guards in `_wait_ready`.
- `combo`: parsing, limits, key masks, HOME refused, a held key kept, back-to-back steps, protocol 7 refusal text.
- Commit check: struct order, bytes to GB, `ullAvailPageFile` is the right field, RAM compared first, stat before link with
  the copy fallback unchanged.

## Not checked
No live core run, no Windows run, no full suite. The project's records give "1113 passed, 19 skipped" on the merged tree
and test 7 passing on the Mac core; I did not repeat them.
