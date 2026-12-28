---
id: laz-3900
title: lazpy
order: 3900
kind: phase
page: The crash hunter: one command plays an app at random and reports what breaks, with the steps that repeat it
hours: phase-39
---
# Ideas for the next version (1.13.0)

## What it is
Four ideas of 2026-12-28, in the recommended order. Guy: "Remeber these." That keeps them; it is not yet a go to build.
1. **Crash hunter (recommended first).** Starts from saved states, presses buttons and touches the screen in many ways, watches for crashes and freezes. Each find comes with the shortest list of presses that repeats it, a screenshot and the place in the code. Repeatable runs, states, crash records and the pool are there; it should need no new core. Possible users: Gen3D, 3DPlatinum, the BW2 port, for example overnight on the PC.
2. **What changed between two builds.** The same steps on the old and the new app; the first frame that differs, both pictures side by side, and the change in speed. Rests on the same repeatable runs.
3. **Easier install.** A plain `pip install`. It means publishing on PyPI under Guy's name: his word first, then the legal audit.
4. **Finish Linux.** Builds, 105 emulator tests pass on GitHub's machine, 14 need a test app it does not have; never run on a real graphics card.

Left alone, nobody asked: infrared between copies, raw graphics registers, repeatable random bytes (`docs/plans/roadmap-5.md` section 7).

## Exit gate
Guy picks. For the crash hunter the first step is a small trial on one of his games: does it find anything real? Only then the plan, its test plan, one review.

## Evidence
- 2026-12-28 20:46 Guy, asked which idea to start: "Doesnt matter. Just plan it right and dont overdo the test". Started with idea 1's trial.
- 2026-12-28 20:58 trial done (`docs/research/hunt-trial.md`): 38 seeds on two apps, nothing found, both planted faults caught, a seed repeats exactly. Two builds
  stay in step on one seed, with short false alarms.
- 2026-12-28 the plan, Rev 0: `docs/plans/phase-39.md` (idea 1, with idea 2 behind a gate). Ideas 3 and 4 stay kept, not started.
- 2026-12-28 21:04 opus review of the plan: GO WITH CHANGES, 2 blockers (`docs/reviews/p39-review.md`). 21:06 Rev 1 takes all of it; brief `docs/briefs/p39-B.md`.
  M1, wild moves: 4 of 6 seeds walk apart between builds, so the comparison is out unless the last try (gentle, `exact_inputs`) gives 0 of 12.
- 2026-12-28 21:14 M1's last try: 1 of 12, so G2 failed and the comparison (idea 2) is out of 1.13.0; it stays kept as an idea, with two ways to try next
  (`docs/research/hunt-trial.md`, last section).
- 2026-12-28 21:27 Guy: "i get python errors, fix them". Six "Python quit" popups, 21:15 to 21:16, from the build lane's first tries: a shot right after `load_state`,
  before a frame has run, reads the image the core freed in the load and kills the worker (signal 11, `azh_vk_readback`). In every release up to 1.12.0; `reset` already
  cleared it. Fix on branch p39-shotfix: both loads forget the image, the shot is a `HostError`, one test. Checks in runs/p39/shotfix.
- 2026-12-28 21:29 step B built: branch p39-hunt, 2ce43d8f, 6 commits; "1921 passed, 22 skipped", live "2 passed", 4 planted faults RED (/tmp/libazahar-py-p39-hunt-report.md).
  Unproven live: guest_error, guest_break, HostTimeout, HostCrashed, more than 1 session, a hunt without an .elf. The as-built review covers both branches.
  The fix: the app that crashed gets the refusal 3 of 3 times (branch p39-shotfix, b2f746c9).
- 2026-12-28 21:34 the fix is merged and main's host rebuilt: reset, raw state, state and go-back tests 14 of 14; `load_state` and `Emulator(state=)` refuse the shot
  and work one frame later on the test app and the probe app, `load_raw_state` on the test app. No Python crash report since 21:16. Not run on Windows yet: the push's test-windows and the release check do that.
- 2026-12-28 21:37 opus as-built review: BLOCK, 2 blockers in the hunter (`--out` could delete a `work` folder of the user; an emulator error outside `run` lost the report)
  and a hole of the crash fix: `live load-state --no-show`, then a shot, ended the live session.
- 2026-12-28 21:43 the fix round: hunter 39f0a284 (all findings; "8 passed", live "2 passed", both blockers' planted faults RED), live session af125504 (the shot is refused
  with exit 2 and the session goes on; 100 tests in 6 files pass; one real session went back 14 single frames, each shot worked; after `load-state --no-show` its shot was refused with exit 2, and one frame later a shot worked). Both lanes joined as 1911feb3.
- 2026-12-28 21:46 opus re-check: OK, both blockers cured, 2 should-fix and 2 small ones, all wording, fixed in dd01c2f1 ("8 passed").
- 2026-12-28 21:49 fast suite on the joined tree 1911feb3, in four parts: 338 + 612 + 263 + 709 = 1922 passed, 22 skipped, 0 failed (runs/p39/joined). Merged: b7084f4e, 67a49125.
- 2026-12-28 21:48 by hand on the port: 12 sessions of 3,600 frames in 286 s with its state made first, nothing found (runs/p39/hand/port-hunt). The first app runs at 21:50.
- 2026-12-28 21:51 by hand on the first app: 12 sessions of 3,600 frames in 164 s with its state made first, start picture checked, nothing found (runs/p39/hand). Done.
  Ideas 2, 3 and 4 are kept in laz-4100.

## Pointers
- Earlier list and what starts each item: `docs/plans/roadmap-5.md` sections 1 and 7; core parts left out: `docs/status/lazpy/4-not-started/2590-core-parts-left-out.md`

## Lessons and notes
- `until FILE TEXT N` takes TEXT as it stands: quote marks count as part of it, and it is refused when the text is in the file already.
- `ring.find` takes a point before the target, so a `back` that works always runs a frame; a shot after it is fine.
- 2026-12-28 checked by search: no crash hunter, build comparison or pip package exists here. The 3DS-MCP project has a tool named `n3ds_explore_emu`; read what it does before planning idea 1.
