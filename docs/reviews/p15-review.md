# Review of the phase 15 plan (laz-1500 combined hold, laz-1510 end path)

Reviewed: `docs/plans/phase-15.md` (uncommitted) against HEAD 0ae3935 plus the uncommitted test edits.
Method: desk reading only. No test, build, emulator or PC run, so "would fail" below is read from the code, not seen.
Paths are relative to `~/VSCodeProjects/3ds-toolkit/projects/libazahar-py`. `H` = `python/libazahar/_live_holder.py`.

## Verdict: GO AFTER FIXES

L1 (`combo15`) is sound; it needs a longer pin list and one more live check. L2 (`end15`) has one blocker: the fix misses
the line that really raises. It also has gaps in "the caller always gets a reason". All fixes are text changes to the
plan; none changes its shape.

## Blocker

**F1. The recipe guard is on the wrong line (D6 row 783, D7 bullet 4, test 12).**
`_after_run` (H:770-783) calls `self.recipe.comment(...)` at H:774 first, and `comment` flushes itself (H:136-138). An
unwritable recipe therefore raises at 138, inside `_run_steps`' `finally` (H:605-606), before 783 is reached. D7 says
"138 and 382 still raise", so:
- the guest error is still replaced (exit 13, not 11), and test 12 fails with the fix built as written;
- H:775-782 is skipped, so that `do`'s records are never appended. "`flush` rewrites the whole file, so the next one
  repairs it" is false here: the later recipe replays without those inputs.
- H:899 (the save-state comment) has the same problem: one failed write ends a healthy session.

Plan change:
- D7: "`comment` only appends. One guarded, logged flush helper is used after 774-782, at 899 and in `_end`. Only 382
  (a new segment) still raises."
- Test 12: also remove the folder, make the recipe flush again, and check that the file has the failed `do`'s comment and
  records. As the guest error ends that session, do this part on a session whose `do` succeeded (or through `_end`'s flush).

## High

**F2. A planted fault that does not go RED ("the traceback printed after `_end`" against test 8).**
Test 8 checks that holder.log contains the traceback. With the rest of the fix in, `_end` completes, so a traceback
printed after it is in holder.log too, and the test passes.
Plan change: test 8 asserts that `end.holder_log_tail`, in both the reply and `end.json`, contains `RuntimeError: boom`.
Check that `tail_lines`' line count is long enough to hold the traceback's last line.

**F3. When the reply also fails, the caller gets no reason (D7 bullets 1 and 3).**
This is the memory case the item is about. `_send` (H:537-543) closes the connection in its `finally` even on
MemoryError. The client (`live.py:551-569`) sees EOF, waits 0.2 s and calls `_gone`, which looks for `end.json`. D7 writes the
second `end.json` only after `emu.close()`, which may take up to 60 s (`emulator.py:1006`). The caller has long gone with a
bare "holder died".
Plan change:
- `_send` returns whether it sent; if the full reply cannot be built or sent, it sends a short one before closing
  (`ok`, `exit_code`, `error`, `end.reason`; no tails or shot lists).
- Add a test: the snippet makes the first `json.dumps` of the reply raise MemoryError; the caller still gets the right exit
  code and `end.reason`. This replaces the sizing note that MemoryError is "not injected": the reply is not "the same
  `_quietly` as 8" from the caller's side.

**F4. Boot failures are not covered (exit gate 1, "always tells the caller why").**
A failed boot has no open connection: `start` learns the reason only from `end.json`. With `end.json` unwritable:
- `_wait_ready` (`live.py:414-443`) reports `crashed: the holder died`, exit 13, whatever the real reason was (2, 3, 12, 13);
- its own `end.json` writes at `live.py:433` and `:439` can raise a raw OSError at the caller, on the same bad disk;
- if the holder took and freed its lock between two 50 ms polls, `start` never saw it held and waits the full limit
  (slot wait + boot timeout + 10 s, 370 s by default).

Plan change: L2 guards `live.py:433` and `:439` so the client still raises its own typed error, and puts holder.log's tail
in that text (D7 already prints the boot traceback there). Add one test: `LAZ_FAKE_BOOT_FAIL=1` with a folder named
`end.json.tmp`. State the 370 s case as a known limit, or narrow the exit gate to "a running session".

## Medium

**F5. A swallowed `last.json` failure leaves an old answer that looks current (H:529, H:980-984, `live.py:749`).**
After test 10's first `do`, `live last` returns the reply of an earlier `do` with no mark. The comment at H:541 ("last.json
has the reply") also stops being true. A recipe that never got repaired is replayed just as silently.
Plan change: on failure try to remove the stale `last.json`, and add a note to the reply (`last_json_failed`,
`recipe_failed`). Test 10 calls `last` between the two `do`s and must not get an older reply unmarked.

**F6. The list of tests that pin protocol 6 is incomplete (L1 step 3).**
Missing: `tests/python/test_p11_live2a.py:125-126`; `tests/python/test_p11_live_steps.py:199` (the plan stops at 198);
`tests/p13_e2e_checks.py:555`, which is not a pytest file, so the fast suite will not show it. `test_p13_live_live.py:43` has
moved to :34 in the uncommitted edit. Those edits must be committed before the lanes branch, or L1 conflicts with them.
Plan change: add the three places; give the lane `grep -rnE 'protocol.{0,12}== ?6' tests` as the finishing check.

**F7. The asker's main use has no live test: a `do` that ends with the combo.**
Test 7 has `wait 5` after the combo, so the release is an ordinary item. When the combo is last, the four releases go
through `comp.trailing` to `emu.set_input` (H:624-627), a different path; the fake emulator's `set_input` does nothing, so no
fake test proves it either. D1's claim about two `do` calls in a row is also unproven.
Plan change: in the same live session as test 7 add `do "combo ... 10"` then `do "wait 3"`: 10 held frames, then neutral.

**F8. A breakpoint or watchpoint inside a combo leaves everything held (H:620-621).**
The releases are dropped and `continue` runs on with touch, both sticks and the keys held. `up all` clears keys only. This
exists today for `touch` and `cstick`; combo makes it likelier.
Plan change: one USING.md line at the combo row saying so and how to let go. No code needed in this phase.

**F9. An unguarded print is missing from D6 (H:651).**
On a full disk, the message "no shot at the fault" raises and turns a `fault` end (11) into `crashed` (13).
Plan change: all holder prints (H:415, 477, 651, 1069) go through `_log`; add 651 to the table.

**F10. `run` wrapping `_loop` is the wrong place for the last catch (D7 last bullet).**
There, `serve_lock` is already released and `conn` is unknown. The watchdog can enter `_end` at the same moment (the
`self.ended` test and set at H:1037-1039 are not atomic), and the caller waiting on `conn` gets no reply. Example: MemoryError
at H:500, which the `except` at 504 does not catch.
Plan change: catch inside `with self.serve_lock:` around `self._handle(conn)` (H:404-407) and call
`_end("crashed", conn=conn, reply=...)`. Keep the `run` wrap only for errors outside a call.

**F11. The commit threshold refuses too much, and its number is not a commit number (D8).**
- `ullAvailPageFile` is what is left after the running sessions' commit is taken out. Multiplying by (live + 1) counts them
  twice: with 3 sessions up, the check wants 4.4 GB where 2.6 GB is the real need. The RAM rule has the same flaw; copying it
  doubles the wrong refusals.
- 0.6 GB is a resident-memory figure. Graphics allocations also count towards commit.
- L3 measures only after L2 is built, and on the test app. `docs/map/rules.md` puts a real scene at 0.5-0.8 GB.
- The text "the page file is nearly full" is a guess about the cause.
- `check_ram` guards `live start` only; batch copies are not checked. The plan should not suggest otherwise.

Plan change: commit need = 2 GB + one session's measured commit (no multiplier); 0.6 GB is a placeholder until L3
measures it on the heaviest scene available, not only the test app. Text: `commit headroom 1.2 GB, need 2.6 GB (free RAM 6.7
GB): close programs that use much virtual memory`. Test 13's second value (3.3) still passes. If the owner's side prefers
the same formula as RAM, that is safe but should be written down as a choice.

## Low

- **F12.** Test 7 must mask the keys: `hid_keys & 0xFFF` and `ir_keys & 0xC000`, as `tests/python/p9_probe.py` does. The raw
  value also carries direction bits from the circle pad. Say so, and reuse that file's extractors.
- **F13.** L2 step 3: compare RAM first, commit second. Otherwise the Windows test at `test_live_spawn_win.py:208` (RAM seam
  1 GB) may see the commit text instead.
- **F14.** Tests 9 and 11 can share one session (stop, no `end.json`, `sys/` gone, next call exit 14). Nothing else is overkill.
- **F15.** Privacy: `docs/map/rules.md` rule 1 forbids other private projects' names in files. The texts of items 1500 and 1510
  name the asking side. Run the push check on them before their next commit; I did not have its private list.

## The two late facts

**(a) `_live_sd.py` `_place` :97-99: yes, in L2, as one small step.**
Read `info = src.stat()` before `os.link` and record those values. A write between the two is then reported as a change by
`guard` (:176-187); today it is missed. A false alarm needs a real write at that moment, which is worth reporting anyway.
Test: monkeypatch `os.link` to change the source right after linking; `guard` must list it (RED on today's code). No clash
with L1. The one-second sleep just added in `test_live_exits.py` may then be unnecessary; check before removing it.

**(b) BAR1 (256 MiB shared by the graphics card): neither admission nor a new error text.**
One event, no measured use per copy, and the live check does not see batch copies, so a check would be a guess.
Change: one line in `docs/map/runners.md` beside the existing two-copies rule: the live session counts as a copy, and
`Failed to allocate Stream buffer` in the logs probably means the card's shared memory is full, so stop a copy. L3 may
record BAR1 use for one session if it is cheap.

## Checked and found right

- D3: the input record already carries every field (`host/input.c:143`), no ABI change. D4: recipe and replay need none.
- D5 both ways: an old client passes the text through to a new holder; a new client on an old holder gets the restart text
  from session.json. The "highest number" table is right for `home` with `combo`.
- Grammar: `combo` clashes with no step, recipe line or replay word. HOME is refused. Back-to-back combos fold to the later item.
- Frame arithmetic of tests 1-3. Test 7's circle value (113, -75): the core scales by 0x9A and both sign flips cancel.
- Test 9's `end.json.tmp` folder gives a real OSError; the fake emulator's seams exist; exit 14 after the lock goes is right.
- Admission anchors (`live.py:267-276`), the trap at `test_live_spawn_win.py:151`.
- Lanes: they share only USING.md; with F4, also `live.py` (L1 :626-638, L2 :433-439, far apart). L2 grows to about 9 tests
  and is near the 100-call limit but fits. If it runs long, split off D8 with tests 13-14.
