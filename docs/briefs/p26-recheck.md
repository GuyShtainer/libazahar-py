# laz-2600: re-check of the phase 26 fix round (opus, read-only)

Work in `.claude/worktrees/p26` (branch `p26`, merge f32b4e0e). Change nothing there, commit nothing, start no agents.
The finding list is `docs/reviews/p26-asbuilt-review.md`, the fix report `docs/reviews/p26-fix-report.md` (both on
main). The change: `git diff f32b4e0e^1 f32b4e0e`. Ruled out already: the unit tests pass (292), docs_check passes,
and the 14 live rows pass on the Mac's real core. Do not run those again.

Judge, by reading and by small throwaway tests against `tests/python/fakeemu.py` in your scratch folder:

1. B1, the blocker: is there still any way for `live set`, or a freeze carried over a reset, a load or a film, to end
   a session because an address is not mapped? Look at the later frames too: the range may be unmapped after the check.
2. S2, the biggest new code (`_film_failed`, `_end_of_steps`, the `except HostError` in `_run_steps`): are the frame
   counts, held buttons, trailing releases, pending changes, recipe lines and `have_frame`/`stale` right after 0 frames,
   some frames and all frames? With `--rewind`, does a drain after the last part get counted as run frames? Can a
   HostError that is not the film's be taken for one?
3. S1, S3, S4, N1 to N5: one look each. Does the fix do what the finding asked, and does it break a replay?

Report to `/tmp/libazahar-py-p26-recheck-report.md`: a verdict (ship, or ship with changes), then findings by severity
with file:line, a failing input and the smallest fix. Name nothing private and write no home paths. Say what you
could not check. Reply in at most 15 lines.
