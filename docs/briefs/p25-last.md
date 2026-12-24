# laz-2500: the last lanes of phase 25 (live rows, docs, host and Python review)
Standing rules: `docs/map/rules.md`. Plan: `docs/plans/phase-25.md`. Earlier briefs: `docs/briefs/p25-lanes.md` (its "All lanes" part holds here too).
All worktrees come from `p25` 13061689: the four core parts, the core review's fixes, the host (ABI 12), `emulator.py` (P2) and rewind of the controls (P3) are in. `vendor` and `dl` are linked; never commit those links.
MAIN is the main checkout, read-only except the folder your part names.

## I: live rows (worktree `.claude/worktrees/p25-i`, branch `p25-i`)
Follow `docs/briefs/p25-lanes.md` "## I: live rows", with these additions.
1. **Two parts.** Part one: write both test files, prove that they import and collect (`--collect-only`) and that they are skipped without a core. Boot nothing. Commit and hand back. The main session wakes you for part two when the new core is built; only then you run them.
2. Test apps: `MAIN/runs/p25/H/` (`testapp` and `testapp-tone`, `.3dsx` and `.elf`). Keys of the sleep and cube modes: `docs/reviews/p25-h-report.md`. Python names: `python/libazahar/_controls.py`, read them there and not from the plan.
3. The old core is `MAIN/runs/p25/core-lazpy5/` (lazpy.5). The new core is named in the wake-up message.
4. Add no row for rewind of the controls to the plan's six, but let L1 take one rewind point before the battery, slider and steps are set, and check once after `back()` that the values from before are there again. No new boot for it. If it does not fit L1's order, say so and leave it out.
5. Known limits that a test must not trip over: `back()` past the first `set_battery` leaves the three battery fields as the caller set them; a control changed inside an open frame breaks the journal; a state saved after the lid opens and before the app reads the wake-up loses a waiting POWER press.
Report: `/tmp/libazahar-py-p25-i-report.md`.

## docs: the user guide of the new controls (worktree `.claude/worktrees/p25-docs`, branch `p25-docs`)
1. Write what plan section 6 "Docs" lists: `docs/USING.md` (new parts "System controls" and "Voices, textures, GPU memory"; changes in 11, 12a, 12d, 14a, 16, 17, 20, and 12n for rewind), `STATUS.md`, `README.md`, `core/README.md`, `docs/map/runners.md`, `docs/research/option-and-texture-facts.md`. Leave the release notes of 1.7.0 alone: these controls come with 1.8.0.
2. Names, arguments, defaults, limits and error texts come from the code (`python/libazahar/_controls.py`, `emulator.py`, `_rewind.py`, `host/`), not from the plan. Where the two differ, the code is described and the difference goes into your report.
3. Say what is true today. Nothing here has run on the new core yet: every claim that needs a run gets the marker `<!-- p25 live: L1 -->` (or L2 to L6) on its own line, so that the main session finds it. Say "what the app is told": only a real console proves what a closed lid or POWER does.
4. Must be said: frames go on while the app sleeps; a state saved asleep and loaded on lazpy.5 cannot be woken; code writes work at once, and only code that the app loads itself needs a breakpoint added and removed; steps per hour 0 to 65535; `gpu.watch()` must be switched on; the three limits of part I, step 5.
5. Every example is run against the fake host if it can be, else compiled. Plain, short sentences, in the voice of the file around it.
Gate: `python3 -I tools/docs_check.py`, `python3 -m pytest -q tests/python/test_api.py` and the tests that read the docs. Report: `/tmp/libazahar-py-p25-docs-report.md`.

## review: the host and Python side, as built (opus, read-only, on `.claude/worktrees/p25`)
The core patches had their review (`docs/reviews/p25-core-review.md`) and its fixes are in. This one covers the rest: `git diff main...p25` for `host/`, `python/`, `tests/python/`, `tests/hostfake/`, `testapp/` and `testapp-tone/`, against plan sections 1, 2 and 5.
Look for what a user would hit: a control that is lost, repeated or applied at the wrong frame over load, reset, boot from a state, rewind and `close()`; a value that is refused in one place and accepted in another; a crash or a hang at the ABI edge (an old core with the new host, a full buffer, a stopped core); a test that stays green when its code is broken. Known limits in part I, step 5 are not findings unless you see one do more harm than it says.
Try to disprove each finding before you write it. No emulator, no build in the tree: a read or a run of the fake-host tests from a copy in `MAIN/runs/p25/review/` is enough. Do not propose more tests than a finding needs.
Report: `/tmp/libazahar-py-p25-asbuilt-review.md`: SHIP / SHIP WITH CHANGES / BLOCK, findings with severity, file:line, the failing input and the smallest fix.
