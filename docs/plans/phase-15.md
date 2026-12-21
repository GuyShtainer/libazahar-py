# Phase 15 plan: one live step that holds touch, sticks and keys together, and a live end that survives a failed write

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-21 | opus planner (laz-1500) | First draft from docs/briefs/p15-plan.md and a desk read of main 0ae3935. Nothing built or run. |

Items: laz-1500 (combined hold), laz-1510 (end bug; the commit check rides with it). Anchors are main 0ae3935.
Nothing here merges, and no lane starts, before v1.5.0 is published.

## 1. Goal and exit gate

A live caller can hold a touch, the C-stick, the circle pad and keys on the same frames with one step, and a session
that ends on an error always tells the caller why, frees its slot and lock, and leaves the first error in holder.log.

Exit gate (each line recorded in the item's Evidence):
1. The probe app reads touch, circle, C-stick, A and ZR together on exactly N frames in a row, at all three read
   times, and all neutral on the frame before and the frame after. Mac and PC.
2. A protocol 6 session answers `combo` with the restart message, exit 2.
3. With `end.json` unwritable: the caller gets its reply with `end`, slot and lock are free, holder.log names the step
   and holds the first error's traceback. With `last.json` unwritable: the reply goes out and the next `do` works.
   Mac and PC.
4. A Windows start with low commit headroom is refused with exit 13 and a text that names commit, not free RAM.
5. Fast suite green on the Mac, the touched tests green on the PC, `docs_check`, `map_check`, `status_check` 0.
6. The asking peer session has the JSON shape and the install sha.

## 2. Decisions (each says how to flip it)

**D1. The step is `combo`.** Tagged parts in any order, each at most once, at least one, the frame count last:

    combo [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N
    {"op": "do", "args": {"steps": "combo touch 160 120 cstick 0 32767 keys A+ZR 30"}}

- It uses N frames, like `hold`, `circle` and `cstick`. Every part goes down on frame f. On f + N the touch lifts, the
  sticks centre and the key mask goes back to what it was before the step.
- A part left out is not touched: `down B; combo touch 160 120 30` keeps B held. "None" is written by leaving it out.
- `KEYS` are names joined with `+`, as in `hold` (no raw mask: names are what every other step takes). HOME is refused
  as an unknown key; it stays with the `home` step.
- Two combos back to back keep the finger down: the lift and the next touch land on the same frame and the later one
  wins (`fold`, inputs.py). This lets a caller move a held touch or stick. A lift the guest can see needs `wait 1` between.
- The same is true across two `do` calls: the release is the batch's `trailing` change, so no frame shows it if
  the next `do` presses again on its first frame. The step table in USING says both.
- Limits are the existing ones: N 1..36000, touch 0..319 and 0..239, sticks -32767..32767.
- Flip: another name is one word in four places. `hold` is not extended: an old holder would answer `hold takes KEYS N`.

**D2. The circle pad is in, motion is out.** The circle pad takes the same path and costs one table row. Motion needs a
session started with `--motion` and six values, and nobody asked. Flip: one more tag.

**D3. No host ABI change (stays 10), no core change, no new binaries.** The per-frame record already has 15 numbers:
frame, buttons, touch x, y, down, circle x, y, C-stick x, y, accel, gyro (`azh__held_from_record`, host/input.c:143).
`fold` merges changes that fall on one frame into one record. Only the step language could not say it.

**D4. Recipes, replay and states need no change.** `_after_run` (_live_holder.py:770) records folded frames, not steps,
so a combo becomes nine-field records and `live recipe` replays them with today's `run`. The `# do` comment carries the
text. Movies and the state library see held input only.

**D5. Live protocol 7.** The new client refuses `combo` on a session older than 7 with the existing text "step combo
needs live protocol 7: restart the session: it runs older code" (exit 2). An old client passes the text through and a
new holder runs it. An old client with an old holder gets "unknown step 'combo'". Cost: one number, one docstring line
and the tests that pin 6 (list in L1). Flip: stay at 6; then the only sign of an old session is "unknown step".
`_do_reply` (live.py:626) checks `home` before the others today; it becomes a word-to-number table that asks for the
highest number among the words, so `combo` with `home` asks for 7.

**D6. A failed write never skips the rest of an end.** Unguarded points found, all in `_live_holder.py`:

| Line | What can raise | What is lost today |
|---|---|---|
| 1052 | `end.json` write | reply, emulator close, slot, lock: the bug in laz-1510 |
| 1045-1051 | building the record (`newest_shots` and `tail_lines` catch OSError only) | the same, on MemoryError |
| 1055 | `_send`: `json.dumps` with no memory (it catches connection errors and OSError) | everything after the reply |
| 1062 | `lock.release()` | the process exits, which frees the lock; only the log line is lost |
| 1065 | `print` inside `_quietly`'s own handler (full disk) | the remaining end steps |
| 1081 | `_slim` rereads `end.json` to learn "stopped" | a missing file counts as "not stopped": the SD card stays though the record says it went |
| 529 | `last.json` write | the reply, and the holder dies with no `_end` at all |
| 409 | `_touch_idle` catches OSError only, and prints | runs in `_loop`'s `finally`, so it can end a healthy session |
| 783 | `recipe.flush()` inside `_run_steps`' `finally` (606) | replaces the guest error: exit 13 instead of 11 or 12 |
| 389, 489 | anything else out of `_loop` or `_handle` (MemoryError in `json.loads`) | the holder dies with no `_end` |

**D7. The fix.**
- `_log(text)`: a print that never raises. `_quietly(step, action) -> bool` logs `holder: end step <step> failed:
  <class>: <text>` through it. Every `_end` step goes through `_quietly`: `end.json`, `reply`, `emulator`, `listener`,
  `slot`, `sd`, `lock`. D9's order stays.
- The record is built inside a guard; on failure a short one (reason, exit code, session, error) is used.
- If `end.json` failed, it is written once more after the emulator has closed (that should free memory; not measured)
  and before the lock goes. If that fails too, `list` shows `dead` and the next call gets exit 14 `holder-died`, as now.
- `_slim(reason)` takes the reason from `_end`, not from the file.
- Failures of `last.json`, `activity.json` and `recipe.flush()` at 783 are logged and the session goes on. `flush`
  rewrites the whole file, so the next one repairs it; `_end` flushes again if the last failed. 138 and 382 still raise.
- In `_handle`, an error that ends the session prints its traceback to holder.log before `_end` runs; `run` does the
  same for a boot failure. Later failures cannot cut it, and `holder_log_tail` in the end record then shows it.
- `run` wraps `_loop`: an exception that gets out is logged with its traceback and ends the session as `crashed`.

**D8. Commit check: yes, in `check_ram`, Windows only.** Admission is `live.start` (live.py:267-276) calling
`_live_win.check_ram`, which reads free physical RAM only. `GlobalMemoryStatusEx` already returns the commit headroom
(`ullAvailPageFile`) in the same call, so this is about ten lines.
- Threshold: the same 2 GB + 0.6 GB x (live sessions + 1). A copy commits at least the private memory it uses, and 2 GB
  is the reserve. The PC lane measures one session's real commit (holder + worker); if it is above 0.6 GB, the commit
  constant takes the measured number, rounded up.
- Text: `commit headroom 1.2 GB, need 3.2 GB (free RAM 6.7 GB): the page file is nearly full`.
- What it does not do: it would not have saved the sessions of 2026-12-21, which were already running when the other
  program grew. D7 is the answer to that. The check stops new starts from joining a machine in that state.
- A page file that Windows sizes itself can still grow, so a refusal can come early; the caller may try again.
- macOS: nothing. It has no fixed commit limit (swap grows with the disk), and `check_ram` is not called there. Flip:
  drop the second comparison; D7 stands alone.

## 3. Tests

Input that proves it: `testapp` does not read the C-stick, so the live proof uses `testapp-probe`. Its ring
`g_probe_ring` stores, per frame, three reads (0, 8 and 15 ms) of `hid_keys`, `circle_x/y`, `touch_x/y`, `ir_keys`
(ZL, ZR) and `cstick_x/y`. Reader: `tests/python/probe_ring.py`. `peek` gives 4096 bytes a call, so the 65,600-byte ring
is 17 peeks between two `do` calls (the guest does not run in between).

| # | Behaviour | Input | Tool and pass |
|---|---|---|---|
| 1 | All parts start at f and release at f + N; the step uses N frames | `wait 2; combo touch 160 120 circle 24000 -16000 cstick -20000 9000 keys A+ZR 5; wait 1` | test_live_steps: items at 3 and 8, `frames` 8 |
| 2 | Keys go back to the earlier mask | `down B; combo keys A 3; wait 1` | same: mask A+B, then B |
| 3 | Back-to-back combos never lift | `combo touch 10 10 2; combo touch 20 20 2` | same, through `fold`: touch down on frames 1-4 |
| 4 | Bad text names its step | no part; `touch` twice; `touch 320 0`; no N; `keys HOME`; `keys` last | same, error table |
| 5 | An old session says "restart" | session.json set to 6; `combo ...`, and `home 2; combo ...` | test_p13_live pattern: `restart_message("step combo", 7)` both times |
| 6 | The recipe replays it | fake session, one combo with a C-stick | test_live_recipe:121 pattern: nine-field records at f and f + N |
| 7 | The guest sees all of it together | live session on testapp-probe: `wait 60; combo touch 160 120 circle 24000 -16000 cstick -20000 9000 keys A+ZR 30; wait 5` | new `test_p15_combo_live.py`: exactly 30 frames in a row where all 3 reads show touch (160, 120), circle (113, -75), the A and ZR bits and one steady C-stick value with x < 0 < y; the frames either side neutral |
| 8 | `end.json` fails once | fake holder, `LAZ_FAKE_STOP=raise:boom`, snippet whose `_write_json` raises OSError(22) on the first `end.json` | new `test_p15_end.py`: reply has `end.reason` crashed; slot and lock free; `end.json` exists; holder.log has `end step end.json failed` and `RuntimeError: boom` with its traceback |
| 9 | `end.json` never works | a folder named `end.json.tmp` in the session folder (a real OSError on both systems) | same, but no `end.json`; the next call is exit 14 `holder-died` |
| 10 | `last.json` fails | a folder named `last.json.tmp`; `do "wait 1"` twice, the folder removed in between | both replies ok; `last.json` holds the second |
| 11 | A plain stop with no `end.json` still removes the SD card | as 9, then `stop` | `sys/` is gone |
| 12 | A guest error keeps its exit code when the recipe cannot be written | `LAZ_FAKE_STOP=guest_error`, a folder named `recipe-1.txt.tmp` | exit 11, not 13 |
| 13 | Low commit is refused, enough passes | RAM seam 6.7 with commit seam 1.2, then 3.3 | test_live_spawn_win: the text of D8; no error |
| 14 | The real reading works | none | same file, Windows only: 0 < commit headroom < 1024 |

Planted faults that must go RED: release at f + N + 1 (1 and 7), `end.json` outside `_quietly` (8 and 9), the traceback
printed after `_end` (8), the commit comparison removed (13).

Sizing. Too narrow? The step has one compile path and one real path to the guest, and 1 and 7 cover them; replay on the
real core is not repeated because the record format is unchanged and already proven for the C-stick. MemoryError in the
record or the reply is not injected; it goes through the same `_quietly` as 8. Overkill? There is no live test per part
and none on the 20 ms IR period (test_exact_inputs_live has both). Too edge-heavy? The end tests are all failures, but
that is the item; 9, 11 and 12 stay because each runs a different branch. No screenshots: none would prove anything new.

## 4. Steps and lanes

Sonnet lanes from docs/briefs/TEMPLATE.md, about 100 calls each. L1 and L2 share only
USING.md (far apart: :129 and :940) and run side by side.

| Step | What | Where | Hours | Gate |
|---|---|---|---|---|
| 0 | Opus review of this plan, one revision | read-only | 0.25 | allowed before the release |
| 1 | v1.5.0 published, main pushed | laz-1400 | - | nothing below starts before it |
| 2 | L1 `combo15` | Mac worktree | 0.4 | tests 1-6 pass, faults RED |
| 2 | L2 `end15` | Mac worktree | 0.6 | tests 8-13 pass, faults RED |
| 3 | Merge both, fast suite, test 7 under the Mac lock | main loop | 0.3 | fast suite 0 failed, test 7 passes |
| 4 | L3 `pc15`: touched tests, test 7, test 14, the commit measurement | PC, under the PC lock | 0.6 | all pass; the number recorded |
| 5 | Opus as-built review of the merged diff, fixes | read-only, then main | 0.3 | no open blocker |
| 6 | PC shared install, answer to the asking session, records | main loop | 0.4 | install fingerprint equal on Mac and PC |

About 2.9 agent and main-loop hours, about 2.3 on the clock. Basis: hours.tsv, where the C-stick step took 0.12 h, live
protocol lanes 0.2-0.6, PC lanes 0.2-0.9, the last PC redeploy 0.22.

**L1 `combo15`** (laz-1500)
1. `_live_steps.py`: a `combo` branch in `_step` after `cstick` (:213-220), its parser in a helper of its own; key mask
   through `build.mask`, the rest through `build.touch`. Table row in the docstring (:15), verb in the error list (:236).
   Texts: `combo takes [touch X Y] [circle X Y] [cstick X Y] [keys KEYS] N`; `combo: touch given twice`; range, key
   and frame-count errors are the existing ones.
2. `_live_proto.py`: number 7 (:21) and its docstring line. `live.py:626-638`: the word-to-number table of D5.
3. Tests that pin 6: test_p13_live.py:24-25 and :148, test_p13_live_live.py:43, test_p12_live_live.py:47,
   test_p11_live2b_live.py:61, test_p11_live_steps.py:197-198. Use `LIVE_PROTOCOL` in all but the first.
4. Docs: USING.md step table (after `cstick`, :129) and the 2b protocol paragraph, which still says "5 now".
5. Tests 1-6; test 7 is written here and run in steps 3 and 4.

**L2 `end15`** (laz-1510)
1. `_live_holder.py`: D7, at the lines of D6's table; `_end_from_watchdog` (:472) keeps its own guard.
2. `_live_win.py:82-100`: `free_commit_gb()` beside `free_gb()`, seam `LAZ_LIVE_FREE_COMMIT_GB` (only with
   `LAZ_LIVE_TESTING=1`), the second comparison in `check_ram`.
3. Trap: `test_free_ram_need_is_two_gb_plus_point_six_per_copy` (test_live_spawn_win.py:151) also runs on the Mac with
   only the RAM seam set. It must set both, or it calls `ctypes.windll`. Check :208 (Windows) for the same.
4. Docs: USING.md:940 (memory check row), runners.md:122 (the PC rule gains commit headroom).
5. New `tests/python/test_p15_end.py` (8-12); 13 and 14 in test_live_spawn_win.py.

**L3 `pc15`**: ships the merged commit as a bundle under D:\lazpy\p15, runs the tests above, then reads the private
bytes of one live session's holder and worker after `wait 300` on the test app. It checks RAM and commit first and cleans
its folder at the end. If the number changes the constant, the main loop edits it and reruns test 13.

## 5. What ships it

- **Recommended: the PC shared install only** (`deploy_win.py` and `deploy_py.py`, as in phase 14 step 14), from the
  merged commit. It is all Python, the asker uses that install, and a release was priced at 8-10 h. Running sessions
  keep their old code until they are restarted.
- Option: v1.5.1 for outside users, only on the owner's word; otherwise this goes into the next release's notes.
- The owner's approval of the PC switch was given for v1.5.0. If it does not extend to this install, step 6 waits for a
  word. Pushing main needs one in either case.

## 6. Open decisions (recommendation first)

- O1 step name: `combo`. O2 protocol: 7, so an old session says "restart" (the other choice is to stay at 6).
- O3 commit check: in, at the RAM formula, corrected by the PC measurement. O4 ship: PC install only, no v1.5.1.

## 7. Risks

- The release changes these files late (a CI fix in the live tests, for example): each lane starts from the published
  main and re-checks its anchors; the template's stop rule applies.
- The probe app or the lazpy.3+ core is missing on a machine: test 7 skips, and a skip does not close exit gate 1.
