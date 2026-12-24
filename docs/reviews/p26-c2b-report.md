# p26 lane C2 part 2 (step 7b) report

## Commit
2a25e83d p26 C2 part 2: live start --rewind and live back (branch p26-c2, not pushed, on d65a8f90)

## Tests (word for word)
- new tests, first run (test_live_recipe + test_p26_live_verbs): "32 passed in 49.24s"
- final run of the seven named files: "116 passed in 110.63s (0:01:50)"
- docs_check: exit 0 (PASS lines, no FAIL); status_check --strict-handoff: "status_check: OK: 148 status files, 786 ledger rows each claimed once, entry file and page current"

## Planted faults (both RED, undone, green)
- back leaves later lines (cut_entries call removed) -> U6c: "E         At index 2 diff: '# do 2 frames 4..11' != '# do 2 frames 4..9'" / "1 failed, 20 deselected in 1.97s"; restored: "1 passed, 20 deselected in 2.26s"
- back leaves the freeze (_freeze_as_at call removed) -> U6c: "E       assert 2 == 1" (count of "write" in calls.json) / "1 failed, 20 deselected in 2.27s"; restored: "1 passed, 20 deselected in 2.20s"

## Scratch checks (run, not committed)
- back to the end of a do whose release was still waiting: held input and the release record came back, the next do sent it.
- old session (session.json protocol set to 8): back -> exit 13 "back needs live protocol 9: restart the session: it runs older code"; start --rewind against a holder reporting 8 -> exit 2 "--rewind needs live protocol 9: ..." (both as the plan says).

## For main to decide / check
- The plan says a new verb on an old session exits 13; set, record and backtrace (part 1) exit 2 (read from the code, _new_op raises ArgumentError). Only back exits 13.

## Choices beyond the plan
- At F = end of a do with a waiting release, held = the value after the release and record F+1 is written again (the brief's "last record up to F" alone would leave held wrong). Same when F falls in a trailing drain.
- cut_entries works on recipe entries, not on text lines.
- A back that ends early (replay stops short) starts a new segment with a "cannot be replayed" caveat. No state file holds that frame.
- The drain caveat now says "a save-state or a rewind point".
- A refused frame is reported relative to the segment; with FRAMES larger than the session it prints a negative frame number.

## Stays unproven
- Real core and real drains (no emulator boot): U6e uses LAZ_FAKE_REWIND_DRAIN="AT:K" in the fake.
- Ended-early path and back at a debug stop: no test.
- Drain lines when a run ends in GuestError or HostTimeout: the trailing drain is not computed.
- After a reset, the rewinder's old points reach earlier frames; back's floor is frame 1 of the segment, and emu.back itself may still refuse frame 1.

## Notes for lane C3 (python/libazahar/)
- _live_holder.py: class _Parts line 216; releases 273, cleared 446; _drained 954; _after_run 973; _finish_recording 1226; _back 1380.
- _Parts and the Rewinder are attached in emu._cutters: stems (only a Freezer may stay attached, per the plan) must handle or detach both.
- _live_recipe.py lines 21 and 27: add "stems drain frames" to _DRAIN and _SPAN.

## Text for the docs
- live start --rewind[=EVERY,KEEP,MB] (use the = form for values): keep rewind points so that back works.
- live back NAME FRAMES / session.back(n): go back FRAMES frames within the current segment; the recipe is cut to match. Reply: frame, segment, frame_total, stale.
- Refused: without --rewind, while a film is being recorded, below the first frame of the segment or the oldest point (the message names it).
- A recipe may hold "# rewind point drain frames A..B not exact".

## For main at merge
- Add this report file to docs/storage/in-use.tsv.
