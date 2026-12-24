# Phase 21 (rewind) as built: review

Reviewed: `p21` at 9d2b2d69 against its base. Read only: no build, no emulator, no PC, no whole suite.
Labels: **reproduced** = run here with the fake host of `test_p21_rewind.py`; **read** = seen in the code or docs;
**concluded** = follows from the code, not run. Line numbers are p21's unless `main` is named.

## Verdict: merge with fixes

No blocker. For the inputs it is meant for, the engine lands on the right frame with the right requests. One path gives a
**silently wrong past** (S1). Two are merge work (S2, S3). The host tests are thinner than they look (S4).

## BLOCKER

None.

## SHOULD

**S1. A `back()` that is left by an exception keeps the forgotten future. Reproduced.** `_rewind.py:369-395`.
The clean-up after the replay (cut the ring, `_end`, `_last`, `_wanted`) is skipped when `_replay` is left by something that
is not a `LibAzaharError` (Ctrl-C between two of its requests), or when `_split.changed` or `_reapply_debug` raises in the
`finally` (`_hooks.py:131`: the `on_log` hook cannot read `host.log`). The emulator stays open and usable, on the lower frame.
- Seen: points 1, 100, 200, 300 at frame 350; `back(100)` with a cutter whose `changed` raises `HostError`; the guest is at
  250 and point 300 is still listed. 60 frames later with X held, `back(5)` returned 305 from the **old** point 300 with
  no key held. No error, no warning.
- Seen with an interrupt too: afterwards no point was saved for 100 frames, and the old points stayed on the list.
- The trigger is narrow (Ctrl-C mostly lands inside a request, after which only `close()` is useful), the result is not.
- Change: start with `failure = "it was interrupted"`; move everything from `if failure is None:` to `self._seen = ...` into
  `_settle(point, target, failure)`; call it in the `finally`, under the condition that is there, **before**
  `_split.changed` and `_reapply_debug`. Raise the `StateError` after the `finally`. Tried in a copy: both cases then land
  on the new past, and the 10 host tests pass.

**S2. The GDB refusal does not exist yet, and `main` has GDB now. Read.** Plan 21 (`phase-21.md:57`) promises it. Place, on
`main`, `python/libazahar/_gdb.py`:
- `GdbServer.__init__`, right after `emu._refuse_in_group()` at **:651**, so before the breakpoint request at :654 and
  `_listen` at :657;
- `GdbServer.serve`, right after `emu._refuse_in_group()` at **:670**, before `_accept` at :677. `rewind=` is fixed at boot,
  so this one only guards against `_rewind.attach` on an open emulator (`tools/rewind_cost.py` does that); it may be left out.
- Both: `if emu._rewind is not None: raise emu._client.annotate(StateError("gdb_server() does not go with rewind=: boot
  without rewind="))`. One host row for the text, with no port opened. Add GDB to "Refused" in the rewind section and to the
  GDB section.

**S3. The merge has six conflicts and one that git does not name. Reproduced (`git merge-tree`).** Conflicts: `STATUS.md`,
`docs/USING.md`, `docs/release-notes/v1.7.0.md`, `python/libazahar/__init__.py`, `emulator.py`, `tests/python/test_api.py`. All
three Python ones are "keep both". Not named: `main` uses section **12k** for disassembly (12l GDB, 12m patches), so rewind
becomes **12n**. Then change "12k" for rewind in `emulator.py:363`, `STATUS.md:27`, `README.md:18`, `v1.7.0.md:25`,
`USING.md:24`, `:679`, `:1172`, `:1612`.

**S4. The host tests miss more than half of the planted faults. Reproduced.** 61 one-line faults in `_rewind.py` and
`_journal.py`, in a copy outside the repo, against the three host files: **27 red, 34 survived**. Of the 34, 4 change nothing
that matters, and about 5 would go red in the live rows V1 (concluded; not run). About 25 are caught by nothing. The ones
that would give a wrong past without a word:
- `raw_load` keeps the points; no break after `reset`, or after `step`; no break for a write or an input while a frame is open;
- `nfc_place()` and `nfc_remove()` between runs not journalled (V2 only uses `run(nfc=...)`);
- `exact_inputs` not repeated, or not cut on `back` (no row, live or host, replays an exact stretch);
- no break when a save drained frames, whether a point's own save or the script's;
- an event or input in the frame a stop left open: no break, or missing from the picture table;
- hooks not told of the load (`on_log` would then report the replay's lines).
- Change: one parametrised host row, about 45 lines, 1 s: `(kind, args, frame open?, want)` with want = poke, break, gone or
  none, sent through `_split.changed`; and one row that runs 30 exact frames and 30 plain ones, goes back, and checks
  `exact_inputs` of the two batches, the points left, the call to a spy cutter and an empty folder after `close()`. Tried in
  the copy: green as built, and 12 more faults go red (39 of 61). Add a save with `k=2` to it for the drained frames.

**S5. A caller cannot tell "refused, nothing changed" from "moved to another frame". Read.** `_rewind.py:324, 354, 394`: all are
`StateError`, and so is "the emulator is closed" (:350). After "the replay ended early" the guest is on a third frame.
- Change: say in the docstring and in USING: after an error of `back()`, look at `closed` and `frame_total`; when
  `frame_total` moved, that is where you are. Put the frame in the text too: `... ended early (...); now at frame N`.
- Phase 26 needs it, see below.

**S6. USING says more than holds. Read.**
- "What is repeated: ... motion": gyro without `exact_inputs=True` is scaled by the host's frame time (section 6b), so a replay
  gives other values. Move it to "What may differ".
- "or the point is refused (both leave the emulator as it was)", and the text at `_rewind.py:355`: not for a load that timed
  out while it drained. The host has then run frames and dropped its event list. The code does break the journal, so
  only the words are wrong: "the point was not loaded".
- "After ... Ctrl-C in a run ... older points stay" against section 12h "only `close()` is useful after it". Take Ctrl-C out.
- `rewind_range` and `recorded_inputs()` do not tell which frame the list starts at: after a break it is not
  `rewind_range[0]` (reproduced: range `(2, 150)`, the list's frame 1 is frame 52). Say so; the caller cannot use the list otherwise. A
  property with that frame would be better.

**S7. The cost is still not measured. Read.** Plan 21's exit gate wants the figures in USING. The docs say "not measured"
honestly, but the defaults (`every=600, keep=20`) rest on nothing. Run `tools/rewind_cost.py` before the release, or say in the
release notes that the defaults are a guess. Its "300 x run(1)" column can include a point save, and those points are
added to the "points" column: read the points before the last loop.

## NIT

- N1 `_rewind.py:322`: `disk_usage(emu.sd)` gives a bare `FileNotFoundError` when the script removed the SD folder
  (reproduced). Use `emu.workdir`. The check also ignores what emptying the live SD folder frees, so it can refuse needlessly.
- N2 `_rewind.py:280-285`: under `-W error` the warning is raised before `_delete(path)`: the run is lost and the failed
  point's files stay (reproduced), also after `close()` (concluded). Move the `warnings.warn` last in both places. Every
  failed try warns again; on a full disk that is one line per `every // 10` frames.
- N3 An empty folder or a link that the script adds to or removes from the SD card between runs is no break (reproduced), and
  a replay runs without it. One line in USING, "files" is not enough.
- N4 `keep=1` reaches nothing right after each point (reproduced: range `(100, 100)`). Say so, or start `keep` at 2.
- N5 `recorded_inputs()` after `close()` or a guest exit gives `[]` with no error (reproduced). Add `emu._live()`.
- N6 After a save of the script's own that drained frames, the text contradicts itself: "frame 22 cannot be reached: back()
  reaches 2 to 22; nearest: 20" (reproduced). `Ring.range` gives `now` as its end; use "reaches from 2".
- N7 `Wireless.open(rewind=...)` boots every copy, then `_join` refuses (read, `wireless.py`). Refuse beside the `mic=` check:
  `_group is not None and rewind is not None`.
- N8 A freeze made after the wanted frame goes on after `back()`; USING does not say it (read).
- N9 `ENTRY_BYTES`, `POKE_BYTES` count about two thirds of the real memory: 10,000 frames with a new key and a 4-byte poke each
  counted 3.0 MB, took 4.7 MB (reproduced). Harmless at 1 GB; 100,000 such frames are about 47 MB.
- N10 The docstring of `back` leaves out `HostTimeout` and `HostCrashed` (read).

## Rows that can go

- **V1d's own compare** (`test_p21_live.py`, `at_131 = note(emu)` and `same(emu, at_131, "V1d")`): it never saw a fault, and V1b
  compares the same thing. Keep `reset()`, `run(5)`, `back(5) == 131`. Saves two reads of all memory. It also does not prove
  the break at a reset (concluded: without that break it still passes); the table of S4 does.
- V3 as strengthened is right: `rewind_range == (51, ...)` needs the points on the way.
- No other row is double. U2b is long, but each part of it went red for a fault of its own.

## Phase 26, `back` to frame F: what it builds on

Holds: `back` always replays at least one whole frame and runs none extra; the held input afterwards is that of F; freezes are
not undone, only their writes, so the holder must do step 4; straight after a load nothing is reachable. After a **reset**
older points stay reachable, so the holder's own limit (step 1) is needed. Drained frames are a hole that `back` refuses.

Does not hold, or is missing:
- **No rule for a `back` that fails after it moved** (S5). Steps 2 to 4 must run after `emu.back` returned, never before. On an
  error with `frame_total` changed, cut to the frame really reached; on `closed`, end the session.
- **A change made in a `before_part` between rewind's order (20) and the part is lost for `"camera"`** (reproduced with a cutter
  of order 25: the picture reaches the guest, `back` replays without it). `_rewind.py:241-245` returns early while `_pending`.
  No public call does this today. Phase 25's step P3 adds kinds and phase 26's `--set` works at such a place: new kinds
  must not copy that early return. A `write` there is journalled right.
- S1 applies to the holder: it catches exceptions and lives on.

## Checked and found right

Read, and where it says so run with the fake host.

- Landing: across a point's edge, on a point's own frame, twice in a row, `back(0)`, frame 0 refused with the nearest frames,
  after a refused batch, a lost batch, a guest error, a register change, a stop in an open frame (reproduced; the last five are the phase's own rows, run green here).
- Pokes on the target frame are undone, pokes on the point's frame are sent before any run; pictures of the point are sent first.
- Kinds: write, camera, tag on and off, input, register, step, reset and both loads; write and input also
  in an open frame (reproduced).
- A refused load keeps points, stop and breakpoints; a dead host closes the emulator and keeps the points. A load of the
  user's own deletes them. SD files changed between runs break; the load's own writes do not.
- Limits: `keep` and `max_mb` drop the oldest, the newest stays; a failed save leaves none of its seven names; left-overs of a
  killed script go, other files in the folder stay.
- `mic=` and a wrong type are refused before any folder is made; `back` in a callback and in a link is refused.
- Not checked: anything on the real core (the lanes' figures are theirs), the cost, `back` with a larger app, two emulators
  in one workdir (nothing in the code prevents it; the second with `rewind=` would delete the first one's points; read).
