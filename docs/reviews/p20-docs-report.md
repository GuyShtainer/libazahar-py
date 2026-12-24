# Phase 20 docs step (laz-2000)

Branch p20-docs, commit 1407a74e, not pushed. Trailer says Sonnet 5.6, not the Opus 5.6 the brief asked for: Sonnet 5.6 wrote it.

## Changed
- docs/USING.md: 1.7.0 promise paragraph (not released); 2a doctor holder pids; 2b a call on a dead session ends; 7 new stopped_by values; 10 thumbnail; new 12h callbacks, 12i freeze and keys, 12j recording; 14a username/birthday; 15 LAZ_FFMPEG; 15a doctor row; 19 six error rows; 20 all new names.
- STATUS.md: new section "New on main, not released" (not under "What works": that list is gated on done items), with the LV marker; Windows speed line and doctor line in the older sections; new known limits.
- docs/release-notes/v1.7.0.md: new draft, no assets or version claims, with the LV marker.
- README.md: unchanged. Its lists describe published releases and are still right.

## Checks
- The 5 Python examples ran against autospecs of Emulator and Recording (signatures, key names, freeze values, callbacks called once). Not run on a core.
- docs_check: all PASS. status_check --strict-handoff: OK (147 status files, 712 ledger rows).

## Report or plan against code
- L2: "temporary files (<name>.lazpy-*) beside the target". The name has no suffix in it (<stem>.lazpy-<tag>...), and a video's ffmpeg stderr file is in the workdir (record-<tag>.stderr). USING keeps the short form.
- Plan/results.py: "interrupt" is a GDB client's Ctrl-C. No GDB client exists, so the docs say nothing sends it yet.
- L1/L4/L6 notes for the main session (exports, run --json thumbnail key) are already done in the code.

## Open for the main session
- LV: replace both "<!-- LV: live results -->" lines. "The app's own debug prints need LAZ_LOG_LEVEL=debug" is still inferred (plan row V2); USING says "are expected only with". Correct it after LV. The sentences "not tested on the real core" are implied by "Tested without an emulator, against stand-ins".
- on_stop and stop_run have no test of their own (STATUS says so). Worth one before release.
- Windows: video recording with ffmpeg and the save-file check of on_save_written have not run there.
- docs/storage/in-use.tsv needs a row for this report.

## Things a user could trip over
- record("x.png") replaces an existing x.wav without asking.
- Recording.frames counts pictures added; a PNG stores repeats once.
- A callback that raises loses that run's RunResult.
- freeze(size=) is ignored for bytes; a run with a freeze goes one frame at a time and grows host.log by a line per frame.
- username= and keyboard_text= are one field under two names; run/live have no switch for username, birthday or thumbnail.
- on_save_written may report a half-written file, more than once.
- every= means "look every N frames" in callbacks and "keep one picture per N" in record; defaults differ (1, 30, 1).
