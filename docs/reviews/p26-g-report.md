# p26 lane G: guide texts

Verdict: done, gate green. Commit 00d2644f on p26-g (README.md, STATUS.md, docs/USING.md). Not pushed.

Trailer: the commit says "Claude Sonnet 5.6", not "Opus 5.6" as the launch message asked: Sonnet wrote it, and
docs/map/rules.md asks for the model. Amend if main wants otherwise.

## Gate
`python3 -I tools/docs_check.py` (exit=0):
PASS numbers / PASS forbidden / PASS gated / PASS quickstart / PASS steps / PASS links / PASS first-paragraph / PASS images
`python3 -m pytest -q -p no:cacheprovider tests/python/test_api.py`:
sssssss.....                                                             [100%]
5 passed, 7 skipped in 0.45s

## Written
- USING 2a: run flags (--set keys, --record, --username, --birthday, --patch, --mods), save_dir in --json.
- USING 2b: verb list, start flags, protocol 9, new block for set/record/backtrace/back/textures/depth/stems/status/--rewind.
- USING 10a: set-at, what load and reset keep, the lid, drain lines.
- USING new 12q Texture viewer, 12r Depth image, 12s Voices and stems, 12t Azahar's dump and custom textures; pointer in 12p.
- USING 20: Gpu and Voices methods, Picture, Sheet, DepthImage, Stems, live.start arguments, LiveSession methods, run flags, save_dir.
- STATUS.md: five lines under "New on main", each ending "(p26: core run pending)".
- README.md: one line under Status.
- testapp/README.md: unchanged (view=1 is already there).

## Code finding (not fixed, words only)
After `live reset`, `_live_holder._new_segment` writes a kept `lid=closed` into the new recipe segment
(`kept_values(..., lid=reset_sd is not None)`), but the session's lid is open after a reset
(host `azh__controls_reapply` does not resend the lid; USING 12o, tested on the real core). The replay of that segment
closes a lid the live session had open. USING 10a says so and gives the workaround. No test checks the lid after reset
(the replay test in test_live_recipe.py covers load). Either drop the lid from the reset segment or resend it in the session,
then fix the paragraph in 10a.

## Report or plan against code (code documented)
- p26-c2b report: an old session's back exits 13. Code and test_u8: exit 2, like every new verb.
- p26-c3 report (and the lane S report): stems does not refuse breakpoints/watchpoints. Stale: _stems._check refuses them.
- Plan section 1 does not list breakpoints/watchpoints among the stems refusals.

## Claims with no committed test
- run --record; save_dir in run --json.
- "the message lists the pairs already applied" (a pair refused at its frame).
- live: the drain line of a failing stems pass; stems refused with a running recording; a freeze staying during stems;
  back ending early; back at a debug stop; textures with an empty list exit 13.
- Python stems: the refusals other than armed breakpoints/watchpoints (callback, mic=, attached cutter, frames/voice range,
  mix.wav present, open frame, wireless); HostError on a file that cannot be written.
- Viewers: labels and shrinking, cube face mark, alpha=True, DepthImage.save greys, Picture.save, the refused target kind.
  (Grep of test names only; not every assert was read.)
- 12t in whole: dump, custom textures, folders, file name, pack.json keys (read from the plan's citations of Azahar's code).
- Nothing of the phase has run on a real core. When lane V lands: the STATUS lines marked "(p26: core run pending)", and
  also the "not run on a real core" sentences in USING 2a, 2b, 10a, 12q, 12r, 12s, 12t and the README line.

## For main
- docs/storage: add a row for /tmp/libazahar-py-p26-g-report.md.
