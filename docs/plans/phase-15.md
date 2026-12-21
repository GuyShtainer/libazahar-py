# Phase 15 plan: one live step that holds touch, sticks and keys together, and a live end that survives a failed write

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-21 | opus planner (laz-1500) | First draft from docs/briefs/p15-plan.md and a desk read of main 0ae3935. |
| 1 | 2026-12-21 | opus planner (laz-1500) | After docs/reviews/p15-review.md: F1-F15 and two late facts, answered in section 7. L2 split in two. |

Items: laz-1500 (combined hold), laz-1510 (end bug; the commit check rides with it). Anchors are main 7bbcadf, whose
`python/` is the same as at 0ae3935. Desk reading only: nothing built or run. `H` = `python/libazahar/_live_holder.py`.
Nothing here merges, and no lane starts, before v1.5.0 is published.

## 1. Goal and exit gate
A live caller can hold a touch, the C-stick, the circle pad and keys on the same frames with one step, and a session
that ends on an error tells the caller why, frees its slot and lock, and leaves the first error in holder.log.
Exit gate (each line recorded in the item's Evidence):
1. The probe app reads touch, circle, C-stick, A and ZR together on exactly N frames in a row, at all three read times,
   and all neutral on the frame before and after; also when the combo is the last step of its `do`. Mac and PC.
2. A protocol 6 session answers `combo` with the restart message, exit 2.
3. A running session, with `end.json` unwritable or its full reply impossible to build: the caller still gets the exit
   code and `end.reason`, slot and lock are free, and holder.log names the step and holds the first error's traceback.
   With `last.json` or the recipe unwritable: the reply goes out marked and the next `do` works. Mac and PC.
4. A boot that fails with `end.json` unwritable: `start` raises a typed error whose text shows the boot error.
   Known limits: the exit code is then 13, not the real one; if the holder came and went between two 50 ms polls, `start`
   waits its full limit (370 s by default), as today.
5. A Windows start with low commit headroom is refused with exit 13 and a text that names commit, not free RAM.
6. Fast suite green on the Mac, the touched tests green on the PC, `docs_check`, `map_check`, `status_check` 0; the
   asking peer session has the JSON shape and the install sha.

## 2. Decisions (each says how to flip it)
**D1. The step is `combo`.** Tagged parts in any order, each at most once, at least one, the frame count last:

    combo [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N
    {"op": "do", "args": {"steps": "combo touch 160 120 cstick 0 32767 keys A+ZR 30"}}

- It uses N frames, like `hold`, `circle` and `cstick`. Every part goes down on frame f. On f + N the touch lifts, the
  sticks centre and the key mask goes back to what it was before the step.
- A part left out is not touched: `down B; combo touch 160 120 30` keeps B held. "None" is written by leaving it out.
- `KEYS` are names joined with `+`, as in `hold`. HOME is refused as an unknown key; it stays with the `home` step.
- Two combos back to back keep the finger down: lift and next touch land on one frame and the later one wins (`fold`),
  so a caller can move a held touch or stick. A lift the guest can see needs `wait 1` between. The same holds across two
  `do` calls: the release is the batch's `trailing` change, and no frame shows it if the next `do` presses at once.
- A breakpoint or watchpoint stop inside a combo drops the releases (H:620-621, today's rule for `touch` and `cstick`
  too): everything stays held. To let go: `up all` for keys, and a 1-frame `combo` with the same touch and centred sticks.
- Limits are the existing ones (N 1..36000, touch 0..319 and 0..239, sticks -32767..32767). Flip: another name is one
  word in four places. `hold` is not extended: an old holder would answer `hold takes KEYS N`.

- **D2. The circle pad is in, motion is out** (it needs `--motion` and six values, and nobody asked). Flip: one more tag.
- **D3. No host ABI change (stays 10), no core change, no new binaries.** The per-frame record already has every field
(`azh__held_from_record`, host/input.c:143) and `fold` merges changes on one frame.
- **D4. Recipes, replay and states need no change for combo.** `_after_run` (H:770) records folded frames, not steps, so a
combo becomes nine-field records that today's `run` replays. The `# do` comment carries the text.

**D5. Live protocol 7.** The new client refuses `combo` on a session older than 7 with the existing text "step combo
needs live protocol 7: restart the session: it runs older code" (exit 2). An old client passes the text through and a
new holder runs it. Flip: stay at 6; then the only sign of an old session is "unknown step". `_do_reply` (live.py:626)
checks `home` before the others today; it becomes a word-to-number table that asks for the highest number needed.

**D6. A failed write never skips the rest of an end.** Unguarded points found in `_live_holder.py`:

| Line | What can raise | What is lost today |
|---|---|---|
| 1052, 1045-1051 | `end.json` write; building the record, on MemoryError | reply, emulator close, slot, lock: the bug in laz-1510 |
| 1055, 537 | `_send`: `json.dumps` with no memory; `finally` closes the connection | the reason, and everything after the reply |
| 1062, 1065 | `lock.release()`; `print` in `_quietly`'s own handler | the log line; the remaining end steps |
| 1081 | `_slim` rereads `end.json` to learn "stopped" | the SD card stays though the record says it went |
| 529 | `last.json` write | the reply, and the holder dies with no `_end` |
| 409-415 | `_touch_idle` catches OSError only, and prints | a healthy session, from `_loop`'s `finally` |
| 138 (from 774, 899), 783 | `Recipe.comment` flushes by itself; then `recipe.flush()` in the same `finally` | 774: exit 13 instead of 11 or 12, and that `do`'s records (775-782); 899: a healthy session |
| 651 | print "no shot at the fault" | a `fault` end (11) becomes `crashed` (13) |
| 389-407, 500 | anything else out of `_handle` (MemoryError in `json.loads`) | the holder dies with no `_end` |

**D7. The fix.**
- `_log(text)`: a print that never raises, used for every holder print (415, 477, 651, 1069) and for tracebacks.
  `_quietly(step, action) -> bool` logs `holder: end step <step> failed: <class>: <text>`. Every `_end` step goes
  through it: `end.json`, `reply`, `emulator`, `listener`, `slot`, `sd`, `lock`. The fixed order stays.
- The record is built inside a guard; on failure a short one (reason, exit code, session, error) is used. If `end.json`
  failed, it is written once more after the emulator has closed (that should free memory; not measured) and before the
  lock goes. If that fails too, `list` shows `dead` and the next call gets exit 14 `holder-died`, as now.
- `_send` returns whether it sent. It encodes first, through a small `_encode(reply)`. If encoding fails, a short reply
  goes out before the close: `ok` false, the same `exit_code`, `error`, and for an end `end` with reason and exit code.
  It always has `error`, so `LiveSession.do` raises it instead of a KeyError on `frames`. If the failure comes while bytes
  are going out, nothing more is sent: a second message could land inside the first.
- `_slim(reason)` takes the reason from `_end`, not from the file.
- `Recipe.comment` only appends. One helper, guarded and logged, flushes after 774-782, at 899 and in `_end`; a failure
  keeps the entries, so the next flush writes them. Only 382 (a new segment) still raises. Boot writes no comments.
- A failed `last.json` write is logged, the stale file is removed if possible (`live last` then says "no reply yet") and
  the reply carries `last_json_failed: true`. A failed recipe flush gives `recipe_failed: true` until one works.
- In `_handle`, an exception that ends the session logs its traceback before `_end` runs, and `run` does so for a boot
  failure. `holder_log_tail` (last 20 lines) then shows the error's own line.
- The last catch sits inside `with self.serve_lock:` around `self._handle(conn)` (H:404-407): log the traceback, then
  `_end("crashed", conn=conn, reply=...)`, so the watchdog cannot enter at the same time and the caller is answered.
  `run` keeps a wrap only for errors outside a call.
- Client, `_wait_ready`: the `end.json` writes at live.py:433 and :439 are guarded. At :433 it raises from the record in
  memory with `_raise_for_end` instead of `continue` (which would loop until the limit); :439 still raises HostTimeout,
  now with holder.log's tail in the text.

**D8. Commit check: yes, in `check_ram` (_live_win.py:95), Windows only.** `GlobalMemoryStatusEx` already returns the
commit headroom (`ullAvailPageFile`) in the call that reads free RAM, so this is about ten lines.
- Need: 2 GB + one session's commit, with no multiplier: the running sessions' commit is already out of that number.
  The RAM rule and its text stay as they are, and RAM is compared first.
- One session is 0.6 GB as a placeholder (`COMMIT_PER_SESSION_GB`). L3 measures it on the heaviest scene it may use. If
  only test apps are available, it becomes the larger of that number and 0.8 GB (rules.md: a real scene takes 0.5-0.8).
- Text: `commit headroom 1.2 GB, need 2.6 GB (free RAM 6.7 GB): close programs that use much virtual memory`.
- It guards `live start` only, not batch copies, and it would not have saved the sessions of 2026-12-21, which were
  already running; D7 is the answer to that. Windows can still grow a page file, so a refusal can come early.
- macOS: nothing (no fixed commit limit). Flip: drop the second comparison; D7 stands alone.

**D9. Two small facts from the PC night.** (a) `_live_sd._place` (:97-99) reads `src.stat()` before `os.link`, so a
write between the two is reported by `guard`; today it is missed. (b) No check and no new error text for the graphics
card's 256 MiB shared memory: there was one event and no measured use per copy. One line in runners.md instead.

## 3. Tests
Input that proves it: `testapp` does not read the C-stick, so the live proof uses `testapp-probe`. Its ring
`g_probe_ring` stores three reads (0, 8 and 15 ms) per frame. Reader `tests/python/probe_ring.py`, 17 peeks between two
`do` calls. Fields are masked with the extractors of `tests/python/p9_probe.py` (:43-61: `hid_keys & 0xFFF`,
`ir_keys & 0xC000`), because the raw value also has direction bits from the circle pad.

| # | Behaviour | Input | Tool and pass |
|---|---|---|---|
| 1 | All parts start at f and release at f + N | `wait 2; combo touch 160 120 circle 24000 -16000 cstick -20000 9000 keys A+ZR 5; wait 1` | test_live_steps: items at 3 and 8, `frames` 8 |
| 2 | Keys go back to the earlier mask | `down B; combo keys A 3; wait 1` | same: mask A+B, then B |
| 3 | Back-to-back combos never lift | `combo touch 10 10 2; combo touch 20 20 2` | same, through `fold`: touch down on frames 1-4 |
| 4 | Bad text names its step | no part; `touch` twice; `touch 320 0`; no N; `keys HOME`; `keys` last | same, error table |
| 5 | An old session says "restart" | session.json set to 6; `combo ...`, and `home 2; combo ...` | test_p13_live pattern: `restart_message("step combo", 7)` both times |
| 6 | The recipe replays it | fake session, one combo with a C-stick | test_live_recipe:121 pattern: nine-field records at f and f + N |
| 7a | The guest sees all of it together | live session on testapp-probe: `wait 60;`, the combo of test 1 for 30 frames, `wait 5` | new `test_p15_combo_live.py`: exactly 30 frames in a row where all 3 reads show touch (160, 120), circle (113, -75), A and ZR and one steady C-stick with x < 0 < y; frames either side neutral |
| 7b | A combo that ends its `do` lets go (the `trailing` path, H:624-627) | same session: that combo for 10, then a second `do "wait 3"` | exactly 10 held frames, then neutral |
| 8 | `end.json` fails once | fake holder, `LAZ_FAKE_STOP=raise:boom`, snippet whose `_write_json` raises OSError(22) on the first `end.json` | new `test_p15_end.py`: exit 13, reason crashed; slot and lock free; holder.log has `end step end.json failed`; `end.holder_log_tail` in the reply and in `end.json` has `RuntimeError: boom` |
| 9 | `end.json` never works | a folder `end.json.tmp` in the session folder (a real OSError on both systems), then `stop` | same file: reply says stopped, no `end.json`, `sys/` gone, slot and lock free, next call exit 14 `holder-died` |
| 10 | `last.json` fails | three `do "wait 1"`, a folder `last.json.tmp` only during the second | all ok; the second is marked `last_json_failed`; `last` after it is "no reply yet", never the first reply; at the end it is the third |
| 11 | The full reply cannot be built | `LAZ_FAKE_STOP=guest_error`, snippet whose first `_encode` raises MemoryError | exit 11, `error` and `end.reason` guest-error in the reply; slot and lock free |
| 12a | A guest error keeps its code when the recipe cannot be written | `LAZ_FAKE_STOP=guest_error`, a folder `recipe-1.txt.tmp` made after the boot | exit 11, not 13 |
| 12b | The next flush repairs the recipe | a healthy session: that folder, `do "hold A 2"`, folder removed, `do "wait 1"` | first reply ok with `recipe_failed`; then the file has both comments and the A records |
| 13 | Low commit is refused, enough passes | RAM seam 6.7 with commit seam 1.2, then 3.3 | test_live_spawn_win: the text of D8; no error |
| 14 | The real reading works | none | same file, Windows only: 0 < commit headroom < 1024 |
| 15 | A boot failure is told without `end.json` | `LAZ_FAKE_BOOT_FAIL=1`, `LAZ_FAKE_BOOT_S=1`, snippet makes the folder `end.json.tmp` before `main` | test_p15_end: HostError (13) whose text has `BootError`, well before the limit |
| 16 | A source changed right after its link is seen | `os.link` patched to link, then change the source | test_live_sd: `guard` lists it; RED on today's code |

Planted faults that must go RED: release at f + N + 1 (1, 7a); `trailing` items skipped (7b); `end.json` outside
`_quietly` (8, 9); the traceback logged after `_end` (8); the short reply left out (11); `comment` flushing again (12a);
`continue` kept at live.py:433 (15); the commit comparison removed (13).

Sizing. Too narrow? The step has one compile path and two ways to release, and 1, 7a and 7b cover them; replay on the
real core is not repeated, as the record format is unchanged. Not injected: MemoryError while building the record and in
`json.loads`, and the write at live.py:439; they share the guards of 8, 11 and 15. Overkill? No live test per part; the
old tests 9 and 11 are one session now. Too edge-heavy? The end tests are all failures, but that is the item, and each
runs a different branch. No screenshots: none would prove anything new.

## 4. Steps and lanes
Sonnet lanes from docs/briefs/TEMPLATE.md, side by side. All share USING.md (rows far apart); L1 and L2a share live.py
(:626-638 against :433-439). L2 is split because it had grown to about 100 calls.

| Step | What | Where | Hours | Gate |
|---|---|---|---|---|
| 1 | v1.5.0 published, main pushed | laz-1400 | - | nothing below starts before it |
| 2 | L1 `combo15` | Mac worktree | 0.45 | tests 1-6 pass, faults RED |
| 2 | L2a `end15` | Mac worktree | 0.6 | tests 8-12 and 15 pass, faults RED |
| 2 | L2b `admit15` | Mac worktree | 0.2 | tests 13 and 16 pass, fault RED |
| 3 | Merge the three, fast suite, test 7 under the Mac lock | main loop | 0.3 | fast suite 0 failed, test 7 passes |
| 4 | L3 `pc15`: touched tests, test 7, test 14, the commit measurement | PC, under the PC lock | 0.6 | all pass; the number recorded |
| 5 | Opus as-built review of the merged diff, fixes | read-only, then main | 0.3 | no open blocker |
| 6 | PC shared install, answer to the asking session, records | main loop | 0.4 | install fingerprint equal on Mac and PC |

About 2.85 agent and main-loop hours, about 2.2 on the clock. Basis: hours.tsv, where the C-stick step took 0.12 h,
live protocol lanes 0.2-0.6, PC lanes 0.2-0.9, the last PC redeploy 0.22.

**L1 `combo15`** (laz-1500)
1. `_live_steps.py`: a `combo` branch in `_step` after `cstick` (:213-220), its parser in a helper; key mask through
   `build.mask`, the rest through `build.touch`. Docstring table row (:15), verb in the error list (:236). New texts:
   `combo takes [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N`; `combo: touch given twice`.
2. `_live_proto.py`: number 7 (:21) and its docstring line. `live.py:626-638`: the table of D5.
3. Tests that pin 6: test_p13_live.py:25 and :148, test_p13_live_live.py:34, test_p12_live_live.py:47,
   test_p11_live2b_live.py:61, test_p11_live2a.py:125-126, test_p11_live_steps.py:197-199, tests/p13_e2e_checks.py:555
   (a script, not in the fast suite). Use `LIVE_PROTOCOL` in all but the first. Finish with
   `grep -rnE 'protocol.{0,12}== ?6' -i tests`: no line may be left.
4. Docs: USING.md step table (after `cstick`, :129) with the back-to-back and breakpoint notes of D1, and the 2b
   protocol paragraph (:158), which still says "5 now".
5. Tests 1-6; test 7 is written here and run in steps 3 and 4.

**L2a `end15`** (laz-1510)
1. `_live_holder.py`: D7, at the lines of D6's table. `_end_from_watchdog` (:472) keeps its own guard.
2. `live.py:433` and `:439`. New `tests/python/test_p15_end.py` (8-12, 15). Docs: USING.md 2b, the folder
   paragraph (:246): `last_json_failed`, `recipe_failed`, the short reply.

**L2b `admit15`** (laz-1510)
1. `_live_win.py:82-100`: `free_commit_gb()` beside `free_gb()`, seam `LAZ_LIVE_FREE_COMMIT_GB` (only with
   `LAZ_LIVE_TESTING=1`), the comparison of D8 after the RAM one.
2. Trap: test_live_spawn_win.py:151 also runs on the Mac with only the RAM seam set. Its passing case must set both, or
   it calls `ctypes.windll`. The Windows test at :207 keeps the RAM text.
3. `_live_sd.py:97-99` and test 16. Then see whether the `time.sleep(1)` at test_live_exits.py:200 can go: only if
   nothing between the link and `guard` still needs it; otherwise leave it.
4. Docs: USING.md:940; runners.md:122 gains commit headroom and one line: a live session counts as a copy, and
   `Failed to allocate Stream buffer` in the logs probably means the card's shared memory (BAR1) is full, so stop a copy.

**L3 `pc15`**: ships the merged commit as a bundle under D:\lazpy\p15 and runs the tests above. It then reads the private
bytes of one live session's holder and worker after `wait 300`, and BAR1 use if one command gives it. It checks RAM and
commit first and cleans its folder at the end. The main loop puts the number into D8's constant and reruns test 13.

## 5. What ships it
- **Recommended: the PC shared install only** (`deploy_win.py` and `deploy_py.py`, as in phase 14 step 14), from the
  merged commit. It is all Python, the asker uses it, and a release was priced at 8-10 h. Running sessions keep old code.
- Option: v1.5.1 for outside users, only on the owner's word. The owner's approval of the PC switch was given for v1.5.0:
  if it does not extend to this install, step 6 waits for a word. Pushing main needs one in either case.
- Before the v1.5.0 push the main loop runs the push check: items 1500 and 1510 name the asking side and are already in
  unpushed commits (58ef871, 7bbcadf). The check reads every commit's added lines, so a later edit does not clear a hit.

## 6. Open decisions (recommendation first) and risks
- O1 step name: `combo`. O2 protocol: 7, so an old session says "restart" (the other choice is to stay at 6).
- O3 commit check: in, at 2 GB + one session, corrected by the PC measurement (the other choice is the RAM formula:
  safe, but it refuses more). O4 ship: PC install only, no v1.5.1.
- Risk: the release changes these files late: each lane starts from the published main and re-checks its anchors.
- Risk: the probe app or the lazpy.3+ core is missing on a machine: test 7 skips, and a skip does not close exit gate 1.

## 7. Answers to the review

| Finding | Answer | Where |
|---|---|---|
| F1 recipe guard on the wrong line | taken; checked: `comment` flushes at H:138 | D6, D7, tests 12a, 12b |
| F2 planted fault not RED | taken; 20 tail lines end with the error's own line | test 8 |
| F3 no reason when the reply fails | taken, one limit: a short reply only if encoding failed, not once bytes go out | D7, test 11 |
| F4 boot failures | taken; the 370 s wait and exit 13 stated as limits | D7, gate 4, test 15 |
| F5 stale `last.json`, silent recipe | taken | D7, tests 10, 12b |
| F6 pins of protocol 6; F7 combo as the last step | both taken | L1 step 3; test 7b |
| F8 breakpoint inside a combo | taken, docs only | D1, L1 step 4 |
| F9 print at H:651; F10 place of the last catch | both taken | D6, D7 |
| F11 commit threshold and text | taken; floor of 0.8 GB added if only test apps can be measured | D8, O3, L3 |
| F12 key masks; F13 RAM first; F14 merge tests 9 and 11 | all taken | section 3; D8, L2b step 2; test 9 |
| F15 push check on the items | taken, as a main-loop step | section 5 |
| Late (a) stat before link; (b) BAR1 | both taken, (b) as one docs line | D9, L2b steps 3 and 4, test 16 |
