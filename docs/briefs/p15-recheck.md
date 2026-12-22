# laz-1500 and laz-1510: re-check of the review fixes (opus, read-only, one pass)

Tree: main at f7017ad. Diff to read: `git diff 437b365 f7017ad -- python tests docs/USING.md`. The review it answers: `docs/reviews/p15-asbuilt.md`
(finding 1 was a high regression). The fix design: `docs/briefs/p15-fix15.md`. The lane's report: `docs/reviews/p15-fix15-report.md`.
Read-only for the repo: no edit, commit, emulator or PC. Pytest without the emulator is fine (/usr/local/bin/python3, nice; the Mac is loaded).

Answer, with file:line and a concrete failing sequence for each problem:
1. Is each of the 8 findings closed by the code, not only by its test? Does any fix make something new worse?
2. The first-frame rule (`_open_frame`, `Emulator.run`, `_after_run`): follow host/run.c and host/dbg.c. Is it right when the call
   starts INSIDE a frame an earlier stop left open (stop, continue, stop again at 0 frames), for `step`, for a watchpoint stop, and for
   `continue` with no records? Does the recipe replay to the same guest input in those cases?
3. The `last.json.failed` marker: can it stay behind and refuse a good last.json (a restart under the same name, a reset, an ended session)?
4. `_end` now flushes the recipe before the end record and never after: can any entry be added between, and be lost?
5. The new guard in `run` and the dropped connection in `_authenticate`: any path to a double end, a leaked slot or lock, or a client that hangs?

Verdict: SHIP, SHIP WITH CHANGES (list them, high to low) or DO NOT SHIP. No nits. Write the full report to
`/tmp/libazahar-py-p15-recheck.md` (paths as <repo>/...), reply in about 12 lines.
