# laz-2100: adversarial review of the phase 21 plan (rewind), rev 1

2026-12-24 21:40, reviewer (opus), read-only: no build, no emulator, no test was run. Plan = `docs/plans/phase-21.md`. Code = branch `p20`, read mostly at 012fbb3c (fix lanes F1 and F2 merged); its tip has since moved to 0b2f8fb8 (`emulator.py` +21 lines, docs, two test files).
EMU = `python/libazahar/emulator.py`, SPLIT = `_split.py`, HOOKS = `_hooks.py`. **[C]** read in the source, **[I]** inferred.

## Verdict: GO WITH CHANGES
The design is right: file states with the SD folder, a journal, a cutter on the phase 20 loop, no host change. Four things in the text fail as written (B1 to B4); each is a change of a few lines in the plan. Lane J can start once B1 is in the text.

## BLOCKER
**B1. `recorded_inputs()` starts one frame too early, so row V1b cannot run.** Plan :22, :23, :153. The oldest reachable frame O is the oldest point + 1, and `back` lands where O has *ended*. The list's frame 1 is O itself, so it must be run from the end of O - 1: that is the point's own frame, which `back` refuses. V1b ("go back to the frame before its first") gets a `StateError`; a user who goes back to O and runs the list is one frame off without a word.
*Change :23:* "It covers the frames after the oldest one `back()` reaches in the newest unbroken stretch. Go back to that frame, run the list, and you are where you were. Frame 1 of the list is the frame after it, with all that was held there." *:153:* "go back to the oldest frame and run the list".

**B2. After `back()` the next run makes a false break.** Plan :86, :92, :96-98. `run_started` compares the SD folder with the scan of the last `run_ended`. `back` replaces the folder and the replay writes to it again, and `run_quietly` (SPLIT:119) calls no cutter, so the stored scan is that of the forgotten future. Every app that wrote to its SD card since the point (the test app does each frame) gets a break at the first run after each `back()`. "Back, go on, back again" is then refused up to the next point: the main use of the feature. V1a goes back three times with no run between, so it stays green.
*Change :98:* "Last: store a new scan of the SD folder and set the end of the last part to F." *Tests:* see B3's order, step 4; U4 gets "back, then `run_started`: no break". Fault: leave out the new scan.

**B3. V1a can pass with a journal that repeats nothing.** Plan :152. With `every=60`, a landing just after a point and one at the oldest each replay one frame. Only the landing between points replays a stretch, and the plan does not say that the touch, pad, write, freeze and breakpoint stop lie in it. If they lie elsewhere, a journal that drops pokes passes.
*Change :152, give the frames,* for example: points about 60, 120, 180; a button pressed at 110 and held to 130 (across the point); touch 125-135, pad 130-140, the write after 140, the freeze over 141-145, the breakpoint stop in frame 148; notes at 121, 160 and 200. Going back to 160 replays all of it. The planner checks the numbers against the first point's frame after a boot.

**B4. V1a, V1b and V1d do not fit into one boot in the order given.** Plan :152-155. (a) V1b wants the end "equal to the first end", but the list has no pokes (:23) and that stretch has a write and a freeze: unequal by design. (b) After V1a's landings "newest first" the emulator stands at the oldest frame and the rest is forgotten, so there is nothing left to list. (c) V1d compares with "V1a's note", whose frame is gone by then.
*Change: write the order into the row.* 1. V1a's run and its landings, 160 then 121 (and the oldest). 2. From there about 80 frames with inputs only; note the end and `recorded_inputs()`. 3. Back to the oldest, run the list, compare with that end (V1b). 4. Back once more by about 10 frames: must work and `rewind_range`'s oldest must not have moved (B2). 5. Note, `reset`, 5 frames, back to the note (V1d).

## SHOULD
**S1. A full disk ends the user's run.** Plan :60, :113, :143. A failed write or SD copy is `AZH_E_IO` (`host/state.c:383`), which becomes `HostError`, not `StateError` (`errors.py` `from_code`; USING section 10 says so too) [C]. The plan catches "the save's `StateError`". *Change:* catch `StateError` and `HostError` while the client is open; `HostTimeout` and `HostCrashed` go out. U3's fake must refuse with `AZH_E_IO`.

**S2. A dead load looks like a refused one.** Plan :61, :98, :144. After a failure behind the SD replacement the host sets phase DEAD (`host/state.c:590`), but the worker process lives, sends a plain "err" and `_client.closed` stays False [C]. "If the emulator lives" cannot be answered, and U4's "a load that kills the client" is not what happens. *Change:* after any failed load, `back` sends one cheap request that needs a booted host; if that fails too, it closes the emulator and raises the "closed, here is the point" text. U4: the fake answers "err" to the load *and* to all that follows.

**S3. The points promised after a dead load are then deleted.** Plan :61 against :62 and :93. `close()` always calls `emulator_closing` (EMU `_close`), also at the end of a `with`, and the next emulator with `rewind=` in that workdir deletes what is left. *Change:* `emulator_closing` keeps the files when a load has failed; the message says to copy the point out before the next boot with `rewind=`. U4 ends with `close()` and checks that the files are there.

**S4. A stop on a finished frame leads to a refused save.** Plan :87. `is_open` is False when the frame was finished in the slice of the stop (`frame_done`, `core/patches/0020`), but the host refuses any save while stopped (`host/state.c:368`) [C]. The table then saves in `before_part`, gets a refusal, and gives a false warning and a break. *Change :87:* "and `emu._stop is None`" in place of "no frame is open"; U2b: a stop with `frame_open=0`.

**S5. A guest crash has no rule in the journal.** Plan :59. After a `GuestError` the emulator may run on, but a replay over that frame ends early each time. `Part` has no stop reason; `run_ended(result)` has it. *Change:* `run_ended` with `stopped_by == "guest_error"` is a break. One line in U2b.

**S6. `on_log` would report each point to the user.** Plan :56, :120. The host writes "[info] state save k=... bytes=..." for each save (`host/state.c:391`); `_HOST_LINES` (HOOKS:25) leaves out only the batch and audio lines, and `LogHook` (order 40) reads after the point is saved (order 20) [C]. *Change W2:* add `b"[info] state save k="`; U6 gets such a line. Then a script's own `save_state` line is left out as well: say it in 12h.

**S7. A refused load is treated as a load.** Plan :96, :98. `_stop = None` comes before the request, and `changed("load")` and `_reapply_debug()` follow "also after an error". When the load was refused, the host is still stopped, the core still has its breakpoints (they would be added twice), the recorder re-bases and `on_log` skips real lines. *Change:* `_stop = None`, `changed` and `_reapply_debug` only once the load has worked, then also if the replay fails. EMU `load_state` and `load_raw_state` have the same early `_stop = None` today: fix both in W.

**S8. The user's SD files can be lost.** Plan :61. `replace_sd` (`host/state.c:462`) empties the live SD folder and then copies the point's; a disk that is full, or on Windows a file another program holds open, leaves it half empty [C]. Older points survive, but what was written since the newest one is gone. *Change:* before the load, `back` compares the free space with the point's SD bytes and refuses with nothing changed. The S2 text says that the SD folder is incomplete. USING says that `back()` also takes away files the script itself put on the card since that point.

**S9. Pictures given at boot are missing from the first points.** Plan :77, :82, :97. `camera=` is sent in `_place_boot_devices`, before the cutter is attached, so no `changed` is seen. The point says "never set", and `back` sends black or leaves the later picture. *Change :82:* the picture table starts from `emu._camera_boot`. V2's picture 1 must come from `camera=`. Fault: start with an empty table.

**S10. Different guests without a word that the plan does not name.** Plan :54, :55. (a) NAND files are in no state (USING section 10): system saves and shared data keep the later content. (b) On Windows a file with more than one hard link is linked into the copy (`host/plat/win_sdcopy.c:96`), so a write to it also changes the point. *Change:* one line each in "Odd cases" and USING. Cheats, random bytes and files changed in a callback are named already.

**S11. The limits contradict each other.** Plan :80, :95. "A journal over `max_mb / keep` asks for a point at the next frame" against "at least `every // 10` frames after the newest". A `set_camera` in each frame is a journal of pictures and meets this within a few dozen frames. While a point is being saved the disk also holds one more than `max_mb`, and a single point may be larger than `max_mb`. *Change:* the `every // 10` rule wins; one picture for three lenses counts once; the points' own pictures count; :80 says "up to one point more while saving; the newest stays even if it is larger alone".

**S12. The deciding measurement comes last but can be first.** Plan :123, :169. Whether all guest memory is equal after load and replay decides V1a's pass rule (:152 asks for all blocks) and `check`, not `check` alone. It needs no new code: `save_state`, run, load, run, `memory_blocks` (`tools/save_effect.py:88`). Phase 19 did not compare memory or sound there. *Change:* step 0, before R, in one boot, with and without a breakpoint stop in the stretch (also settles risk 2). R's brief gets the answer.

**S13. Leave `check=True` out of this phase.** Plan :16, :64-66, :115, :154. It is not in the roadmap. It costs a second load, a full replay and an API to keep, and shows only that *one* replay met the present: the landing on F is another replay, which it does not check. If random bytes are in play it says so once and helps no further. V1a makes the comparison where it belongs, in the test. *Change:* cut R4, V1c, choice text and the `present=True` branch of J3; USING says how to compare by hand. If it stays: V1c's plant is sound (it goes past the journal).

**S14. V3 passes when no point was saved.** Plan :157. A refused save only warns, and the row checks only the sound. *Change:* also assert that `rewind_range[0]` is under 75 and that no `RuntimeWarning` came. The row then no longer shows phase 20 without rewind on a tone; accept that in words, or run the 75 frames twice in the same boot.

**S15. Temporary files are left behind.** Plan :78, :113. A save cut short leaves `<path>.tmp`, `.sd.tmp`, `.sd.old` and `.meta.tmp` (`host/state.c:168, 254`, `statemeta.c:273`) [C]; the pattern lists only the point, `.sd/` and `.meta`. *Change :78:* add the four; U3's "no partial file" checks them.

## NIT
- N1. Moved lines: `refuse_in_callback` SPLIT:100, `run_quietly` SPLIT:119, `Recorder.changed` `_record.py:435`. Names are right everywhere.
- N2. :49 names only `save_state`; `save_raw_state` drains the guest too, and neither calls `changed`. Compare `frame_total` in `before_part` (already there) and name both.
- N3. :23 should say that the list does not carry `exact_inputs`; exact gyro needs the user to pass it again.
- N4. The emulator holds the `Rewinder` and it holds the emulator: an emulator dropped without `close()` is reaped later. Hold it weakly, or pass it in.
- N5. :120 the offset may land inside a half-written line; drop everything up to the next line end.
- N6. :158 the 1800 column is arithmetic from 600: cut it.

## The brief's questions
1. **Base.** Host citations are right; three Python lines moved (N1). F1 and F2 change nothing the plan stands on; `run_ended` only after `run_started` is in, as :100 expects.
2. **Not in a state or the journal:** NAND, hard-linked files (S10), boot pictures (S9), random bytes, cheats, callback file changes (named). `set_reg`, `step`, reset, own load and an open frame are handled. Freeze order is right: `Freezer` (30) writes after the point (20).
3. **SD:** B2, S1, S8, S15. A crash inside a load can cost the live SD folder; the points survive a killed script until the next `rewind=` boot.
4. **Cost:** the defaults fit. 58.6 MB a point gives 17 in 1024 MB; 0.6 s against 0.31 s for 600 light frames is "three times as long"; the large scene about a quarter. The bound: S11.
5. **Other features:** recording, freeze, `on_frame`, `stop_run`, sound: right. Wireless is refused by `_join`. `on_log`: S6. GDB: put the refusal in `GdbServer.__init__` beside `_refuse_in_group` as well as in `serve`, so it comes before a port is opened. Live waits for phase 26.
6. **`check`:** S13.
7. **Pass rules:** B3, B4, S14 can pass or fail wrongly. Planted faults that stay green as written: "let the save's `StateError` out" says nothing on `HostError` (S1); "do not send the pictures" stays green in V2 if picture 1 is not from the boot or is still set (S9). The others turn their row red [I].
8. **Size.** Cut: V1c with `check`, V4's 1800 column. Keep the rest: one boot for V1, one for V2, none for V3. Missing, all without a new boot: back-run-back (B2), a save failing with `HostError` (S1), files kept after a dead load and `close()` (S3), a stop with no open frame (S4), a crash as a break (S5), and two plain runs that make no break on Windows, where file times may be written late [I] (step 2 of B4 shows it on the PC).
9. **Lanes.** J, R, L never hold a file at the same time (L edits `_rewind.py` after R). W shares `emulator.py` with the wiring of 22 and 23, as the plan says. At once: J and the memory measurement (S12). R waits for both.

## Not checked
Nothing was run. Open: whether memory is equal after a replay (S12), whether a stop shifts the threads (risk 2), late file times on Windows, and whether the drain of a save can hit an armed breakpoint.
