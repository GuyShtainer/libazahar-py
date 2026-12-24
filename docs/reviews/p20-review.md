# Phase 20 plan: adversarial review

Plan: `docs/plans/phase-20.md` rev 1. `P:n` is a line of it. `EMU` = `python/libazahar/emulator.py`. **[C]** read or run, **[I]** inferred.
Read only. No test, build or boot was run. One ffmpeg join on a made-up 30-frame clip was run (B4).

**Verdict: go with changes.** The four blockers are fixed in the text, before S0 freezes the interface.

## BLOCKER

**B1. Phase 21 cannot build its journal: changes made between two parts are invisible, and so is the held state.** (P:64-76)
Roadmap 3.3 (`docs/plans/roadmap-2.md:102-103`): memory writes, camera and tag changes are replayed; registers, microphone, reset and a load start a new window. `Part` holds only `records`, `events` and `exact_inputs`. Nothing tells a Cutter about
a memory write (EMU:656), `set_camera`, `nfc_place`, `set_mic` (EMU:1096), `set_reg` (EMU:1269), `load_state` (EMU:1045), `reset` (EMU:1083), `step` (EMU:1271) or a freeze write. After a `press()` in a callback (EMU:952-966) the next part's records are empty, so the key is lost too.
*Change:* add to `Cutter`: `def changed(self, kind: str, args: tuple) -> None: ...  # after each successful change from outside a part, in order`. Add `held: Held` (the held state at the part's start) to `Part`. S0 lists the kinds and puts one `_split.changed(emu, kind, args)` line at each call site.
Test: a fake-worker script with a write, a `press`, a freeze and a load between parts; a recording Cutter sees them in order.

**B2. There is no way to run without the other cutters.** (P:77-80)
`back()` replays frames through `run`. With this interface the user's `on_frame`, the log and save hooks and the recorder all fire again for frames that already happened, and the freezer writes a second time.
*Change:* freeze a fifth function: `def run_quietly(emu, frames, **run_args) -> RunResult  # the plain unsplit run: no cutter is called`, allowed inside a cutter method. Say that phase 21 replays freeze writes from the journal.

**B3. `at_cut` can run on a guest that refuses a save.** (P:74, P:82)
A debug stop can land with its frame complete (patch 0020), so `frame_open` is 0 and `at_cut` is due. A stopped guest refuses state saves (EMU:1274-1275, `errors.py:230`). Phase 21's `save_raw_state()` in `at_cut` then raises, and the user's `run()` loses its breakpoint result.
*Change:* `at_cut(self, frame: int, stopped: bool)`, where `stopped` is True after a debug stop. P:82: the rewind Cutter skips its save when it is True.

**B4. A recording's sound comes too early, and row 8 locks the fault in.** (P:46-52, P:126, P:166)
The core gives **no samples** while the app's sound is off (`docs/USING.md:741`; asserted in `test_audio_live.py`; the core outputs only while the DSP is on, `hle.cpp:446-455`). The tone app starts at frame 60, so a clip from frame 0 plays its sound about a second early.
Row 8 then demands a WAV with "exactly the samples of the run's own `audio`", which is that fault. A silent app gives an empty WAV: joined with ffmpeg it exits 0 and the mp4 has **no sound stream** [C, run], so row 7 (`testapp` makes no sound, P:159) fails its "one sound stream".
*Change:* the recorder fills gaps with silence. `azh_audio_info` works while the capture is on (`host/audio.c:82-104`), so step 1.1 also gets a worker op `audio_count()`. At each captured frame, when no sample came since the last one, the recorder notes a gap of that many frames at that sample position; the WAV gets silence there.
Row 8's pass: the first sound in the WAV lies at the tone's start frame, within 3 frames, and the WAV is as long as the picture within 3 frames. Row 7 records with silence and still expects one sound stream.

## SHOULD

**S1. Row 1 cannot see a mix-up of absolute and run-relative frames.** (P:89, P:159) Both runs start at frame 0, where the two are equal. `next_cut` and watch rows are absolute; `stop_every`, `watch_every` and `shots` are relative.
*Change:* both runs first do `run(13)`; run B adds its hook after that. Planted fault: count `stop_every` in absolute frames.

**S2. Row 1 passes on a splitter that never cuts.** (P:159) Its `on_frame` is empty.
*Change:* the callback appends its frame number; the test checks that list and that `host.log` has more than one `batch frames=` line for the run.

**S3. Pictures are proven on a still image.** (P:127, P:166) `testapp-tone` draws nothing (its whole main loop is sound and a log), so 120 frames become one PNG frame and "one frame late" stays green. Row 7's limit of 8 on a slowly turning triangle probably lets it pass too [I].
*Change:* split row 8. Pictures: `testapp`, `draw=3d`, 60 frames, frame 30 equals the raw picture of 30 and differs from 29 and 31. Sound: the tone app, as in B4.

**S4. Three more planted faults do not turn their test red.**
- 1.2 (P:118), "close before the samples are taken": on the old path the samples come from a file that survives the close (EMU:778-788), so the old tests stay green [I]. *Change:* a new fake-worker test: a split run with `audio=True` that ends in a guest exit has its samples.
- 4.3 (P:133), "picture after the save": k is 0, so both pictures are equal. *Change:* the fake client checks that the `shot` request comes before `save_state`.
- 6.2 (P:136), base list not retaken: row 5 changes no file between runs. *Change:* row 5 writes a file from the script between two runs; it must not be reported.

**S5. Ctrl-C while a part runs breaks the pipe and hides the interrupt.** (P:87) `finally: audio_stop` sends a request while the run's reply is unread. Replies are not matched to requests (`_client.py:234-286`), so `audio_stop` gets the run's reply.
*Change:* step 5 reads "`audio_stop` only when no request was interrupted; after an interrupted one, send nothing and drop the sound". Test: the fake worker, `KeyboardInterrupt` raised in `_wait`; `run()` raises `KeyboardInterrupt`.

**S6. The loop leaves out steps.** (P:85-87) *Change:* write them in:
- the stop-text search, then the used-up `wall_limit`, come right after the send, before `part_done` and `at_cut`, in the host's order (`host/run.c:365-375`); "last frame" is the run's last requested frame;
- `_drop_domains()` for every part (today once, EMU:730), or memory reads in a callback use an old map;
- `_after_refusal` (EMU:752-763) wraps only the send, or a callback's own `StateError` or `ArgumentError` rewrites the held state.

**S7. Stop-text errors are missing.** (P:99) The host raises "cannot read the SD file" for any stat or open error but "not found", and for something that is not a regular file (`host/match.c:147-152`, `:157-159`). *Change:* add that rule, as `HostError`, and one unit case.

**S8. Several hooks at one cut, and hooks that raise, are not defined.** (P:24-32, P:87) *Change:* add to the table: hooks of one `order` run in the order they were added, over a copy of the list; the first exception skips the later `at_cut` calls, but every `run_ended` and a wanted close still happen, and that first exception is raised;
an `on_stop` exception replaces `GuestError`, which becomes its `__context__`; `stop_run()` in `on_stop` is a `StateError`. One fake-worker test with two hooks.

**S9. `run_ended(None)` means two things.** (P:17, P:75) `on_stop` promises a result before `GuestError`, but a worker that died with one has none (`_client.py:334-335`). *Change:* "`result` is `GuestError.result` where it exists; None when the run raised without one, and `on_stop` is then not called."

**S10. A freeze can block every run after a reset.** (P:37, P:40) It survives `reset`, a heap address is unmapped until the app allocates it, and "the next `run()` raises it". *Change:* skip the write while the address is unmapped and write again once it is mapped; the call itself still refuses a bad address. Test with the fake emulator.

**S11. The watchpoint claim has no test, and frozen code is not mentioned.** (P:38-39, P:164) The text supports the claim [C], the behaviour is [I]. *Change:* row 6 also sets a write watchpoint on the frozen word; 60 frames end with `"frames"`. USING: a freeze on code may have no effect, because our write does not clear translated code (`roadmap-2.md:125-126`).
Memory the GPU has cached is safe: `WriteBlock` drops the cached copy [C].

**S12. The animated PNG's delay overflows.** (P:124) `fcTL` delays are 16 bits. `n*100/5983` overflows at 656 equal frames, 11 seconds of a still screen. *Change:* start a new PNG frame at 655; a unit test with 700 equal frames.

**S13. Finishing a recording has no time limit.** (P:49, P:51) `timeout` covers only "no frame taken". ffmpeg's last flush and the join pass can hang `stop()` and `close()`. *Change:* the same `timeout` for each, counted from the last growth of the output file; then kill, `HostError`, unfinished file removed. Add mode "never exits" to the fake ffmpeg.
Say in USING that a killed script can leave the temporary file, the WAV and the stderr file behind.

**S14. S0 waits for something it does not touch.** (P:152) Phase 19's lane D edits `STATUS.md`, `USING.md`, `_cli.py` and `live.py`. S0, L1, L2, L3, L4 and L6 edit none of them. *Change:* "Only L5 and the docs step wait for lane D"; the same words in `docs/plans/phase-19.md`, section 6.

**S15. Phase 19's timing window and its new M3 rule are missing.** (P:46, P:138-152) Its revision allows no phase 20 build or boot on the Mac during the window (section 4), and M3 now needs **both** scenes on **both** machines above 60; if only the real scene fails, the default stays 1. *Change:* put both in, by pointing at that plan instead of repeating the rule.

**S16. Row 2 cannot judge 3 %.** (P:160) The only record is one pair, 1.069 and 0.955 ms (`docs/research/speed-table-e.md:17`), with no spread. *Change:* the gate is the unit test (one old request, byte for byte). The timing passes when the medians differ by less than 3 % or by less than the spread of 1.6.0's own five runs, and the numbers are reported.

**S17. "It holds every merge rule" is not true.** (P:172) Row 1 has no camera or NFC event, `debug_text`, `wall_limit` or refusal. *Change:* correct the sentence and add fake-worker cases to 1.5: events on both sides of a cut, a refusal `frame N:` in the second part, a `wall_limit` used up at a cut.

## NIT

- **N1.** L1's refusal in `load_state` (EMU:1045) sits two lines below L4's edit of `save_state` (EMU:1034-1043): a likely merge conflict. Put the five `refuse_in_callback` lines in S0.
- **N2.** A split run accepts a watch list whose rows fit per part but not for the whole run (`host/mem.c:252`). Add it to "Known difference" (P:106).
- **N3.** On the worker-died path `vblanks` is the total since boot (`_client.py:332`), so adding parts counts twice. Take the last part's value there.
- **N4.** A recording and `thumbnail=True` take raw shots, so arrays the user still holds from `screens()` change (EMU:976-978). One line in USING.
- **N5.** `"callback"`, `"closed"` and `"interrupt"` belong in the `RunResult` text (`results.py:97-106`), which is in L4's list, not L1's. Give that text to the main session.
- **N6.** The merge table has no `audio_rate`. Add it to the audio row.
- **N7.** The last-frame check is `host/run.c:365`, not `:374` (P:99).

## Checked, no change needed
The other line anchors; the exact-inputs latch at a cut; `debug_text` over a cut; no other `RunResult` field missing from the table; nothing private in the plan or its report.
**Not checked:** Windows behaviour of the Restart Manager, and any guest behaviour marked [I].
