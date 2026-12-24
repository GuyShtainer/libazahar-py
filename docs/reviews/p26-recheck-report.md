# Phase 26 fix round, re-check (laz-2600)

**Verdict: ship with changes.** B1 is fixed. No blocker is left. S2 needs one more small pass: one path still ends the
session (SHOULD 1), and the new branch counts wrong or takes too much in three others (SHOULD 2 and 3, MINOR 4).

Judged: `git diff f32b4e0e^1 f32b4e0e`. The worktree stands on 1a1e3337 by now; that adds release notes only, no code.
How: read the code, and ran throwaway tests with the real holder over a subclass of `tests/python/fakeemu.py`, whose
film raises after a chosen frame. Marks: **[ran]** seen in such a test, **[read]** from the code only.
The fixes proposed for SHOULD 1 to 3 were applied to a copy of the holder in memory and ran right in the same tests.
Line numbers are those of `python/libazahar/_live_holder.py` unless another file is named.

## Findings

### SHOULD 1. A film that fails in the one frame of `load-state` or `reset --shot` still ends the session [ran]
- Where: `_show_one_frame` (1469-1473) reads `shots`, `stopped_by`, `fault`, `log` and `log_more`; the reply of
  `_film_failed` (866-883) has none of them.
- Failing input: `live start x APP`; `do x "wait 3"`; `save-state x S`; `record x a.png`; then the film cannot be
  written; `load-state x S` (default show), or `reset x --shot`.
- Result: exit 13, `KeyError: 'shots'`, end reason `crashed`; the next call is exit 14. The film's own message is lost.
  With `--no-show`, and `reset` without `--shot`, no frame runs and the session lives.
- The session also ended here before the fix round (then with the HostError): this is the part of S2 that was not reached.
- Smallest fix: give the `_film_failed` reply the usual keys (`shots: []`, `stopped_by`, `fault: None`, `log`,
  `log_more`), and let `_show_one_frame` also copy `error` when it is there. A row for each verb.

### SHOULD 2. `--rewind`: a drain after the last part is lost or counted as run frames when the film fails at the end [ran]
- Where: 790-797 and `drains = self._drained(start_s, result)` in the `finally`. With `result` None, `_drained` leaves
  out the gap after the last part. A rewind point is saved at the last cut, then the sound file fails in `run_ended`
  (`_record.py`, `Recorder.run_ended`). A picture failure is not affected: it comes before that point is saved.
- The brief's question "is a drain after the last part counted as run frames?": **yes, when the run ended early.**
- Input A, the run ended early: 3 frames, then `hold A 3; hold B 3; until log.txt HIT 10`, text found at frame 2, drain 2,
  the sound fails.
  - Got: `frames` 4, a record `7 2 ...` (B pressed, which the guest never saw), held input B, no drain line.
  - Right (the same run with no failure): `frames` 2, no B record, `rewind point drain frames 6..7 not exact`.
- Input B, all frames ran: 3 frames, then `hold A 5`, drain 4, the sound fails.
  - Got: `frames` 5 (right), but `do 2 frames 4..8`, the release at frame 9, no drain line and no drain caveat.
  - Right: `do 2 frames 4..12`, the release at 13, the drain line `9..12` and the caveat. The next `do` starts at 13 in both.
- Effect: `live recipe` replays another input than the guest had, and does not say so. Needs `--rewind`, a film with
  sound, a point at the last cut that drains, and a failed sound write, so it is rare.
- Smallest fix: with `self.parts`, `ran = sum(count for _, count in self.parts.seen)` (else as now), and let `_drained`
  include the last gap for a film error as it does for a result. `_Parts.part_done` has run for every part by the time
  the recorder can raise, so the sum is exact.

### SHOULD 3. Any HostError is taken for the film's while a film is on [ran]
- Where: 790-793, the test is only "a film is on and the emulator is open".
- Failing input: `record x a.png`, then a `do` that raises another HostError. In the test: `cannot read the SD file
  log.txt`, which `_split.py` raises for an `until` file that is there but cannot be read.
- Result: exit 13, the session lives, and the healthy film is stopped without a word; `record x --stop` then says
  "no film is being recorded". The same error without a film ends the session as `crashed`.
- Others that can come this way [read]: a shot PNG that cannot be written, `audio_start` or `audio_stop` refused, a
  freeze write with HostError. For the unreadable `until` file the count is wrong too under `--rewind`: that error
  comes before `part_done`, so the last part would count as a drain.
- Smallest fix: take it as the film's only when `exc is self.recording._recorder.error` (`_fail` keeps that same
  object), better behind a small property of `Recording`; otherwise `raise`. `FakeRecording` needs the same property.

### MINOR 4. A film error at the end of a run hides how the run ended
- `_split.py`, `run`: an error of `run_ended` is raised in place of the result. Only the sound write can do this.
- At a breakpoint [ran, with the fake raising in place of its result]: `do "hold A 5"` stopping inside frame 1 replies
  `frames` 0 and no `stop`. The session forgets the stop, so the next `do` is not refused and runs on from the open
  frame. The A record, already in the guest, is in neither the recipe nor the held input.
- After a fault, exit 13 in place of 11 and the session lives; after a guest exit, end reason `crashed` in place of
  `exited`; a guest error shows only at the next `do` [read].
- Smallest fix: hang the finished result on the hook error (`hook_error.result = result`) and have the holder use it for
  the stop, the open frame and the count. That would also give SHOULD 2 its count. Two failures at once: may wait.

### NIT 5. A stems folder that cannot be made is recorded as "stems ran" [ran]
- `_stems`, the `finally`: the HostError of the `mkdir` comes before the state save and the first pass, yet the recipe
  gets `# stems ran at frame 3, no drain frames` and the SD card caveat. Harmless, but not true.
- The other way round: a StateError in the middle of a pass counts as `refused`, so with no drain frames the recipe
  says nothing although a pass ran. Whether the core ever does this is not known.
- Smallest fix: make the folder inside the refusals of `_stems.py`, as ArgumentError or StateError. For the second,
  a "passes began" mark; may wait.

### NIT 6. `write_whole` replaces the target [read]
- A target that is a symlink becomes a plain file, and a writable file in a folder that is not writable can no longer be
  written. One sentence in USING is enough.

## The questions of the brief

**1. B1: fixed.**
- `live set` on an unmapped range: exit 2, nothing applied, the session lives (their row; read).
- Mapped at the check, unmapped at the write: exit 2, names what was already applied (`battery=1`), and only that is in
  the recipe; the session lives [ran].
- Unmapped later: `Freezer.before_part` skips the write and tries again before the next frame [ran on the class].
  A `do` and `reset --shot` with the range unmapped, a film on, ran on and lived [ran]. `load-state` and `back` use the
  same code [read].
- Left over: "no current process" is a HostError, not a GuestMemoryError. It is not caught, and would end the session
  (with a film on it falls under SHOULD 3) [ran with a planted error]. In the core's source a reset loads the app again
  and sets the process before it returns, so I found no way to reach it [read].

**2. S2, without a drain after the last part: right** [ran, with and without `--rewind`], 3 frames and then `hold A 5`:

| failed after | frames | recipe | next run gets | the start input |
|---|---|---|---|---|
| 0 of 5 | 0 | no record | no item | kept [read] |
| 2 of 5 | 2 | press at 4 | no item, A stays held | used |
| 5 of 5 | 5 | press at 4, release at 9 | the release on its frame 1 | used |

`have_frame` and `stale` change only when a frame ran [read]. Drains between parts are counted right [read].
A dead worker and a time-out still end the session [read].

**3. The rest.**
- S1: does what was asked: the caveat is there after a reset; the replay command is unchanged.
- S3: does what was asked for a stems call that ran; see NIT 5. The new comment lines do not disturb the frame count.
- S4: right: a failed write leaves the old file; see NIT 6.
- N1: right, `--username=-a...` stays one word [ran]. N2: right, a name with U+2028 is whole in the command and the
  trimmed input file parses [ran]. N3: the sentence is there. N4: one request, `mute=none` sends mask 0 [ran].
  N5: right, `(0, 3)` becomes `0,3` [ran].
- None of them breaks a replay.

## Not checked
- Nothing ran on a real core. Not seen there: a real full disk, a real drain at the last cut, the breakpoint case, and
  the memory call right after a reset.
- The recorder and the part loop were read, not run: the fake raises where the code says they raise.
- As told, I did not run the unit tests, docs_check or the live rows again.
