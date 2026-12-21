# laz-1500: adversarial review of the phase 15 plan (read-only, no worktree)

Read `docs/map/rules.md`, then `docs/plans/phase-15.md`, then the code it names (python/libazahar/_live_steps.py,
_live_holder.py, _live_slots.py or wherever admission lives, live.py, the input build and record code, testapp-probe).
Items: `docs/status/lazpy/1-in-progress/1500-live-combined-hold.md`, `docs/status/lazpy/4-not-started/1510-*.md`.
No edits in the repo, no builds, no emulator, no PC, no git writes, no agents, no questions to the owner.

Try to break the plan: a claim about the code that is false; a behaviour with no test or a test that passes without the
fix; an end path where the caller still gets no reason or cleanup is skipped; a write inside the fix that can itself
fail or hang; a wrong protocol decision (old client with new holder, new client with old holder, both ways); a step
grammar that clashes with an existing step, recipe or replay; the commit threshold and what it refuses by mistake; a
lane too big for about 100 calls or whose files clash with the other lane; tests that are overkill.
Two late facts to fold in: `_live_sd.py` `_place` (:97-99) reads the source's size and mtime AFTER `os.link`, so a write
between the two goes unseen: decide whether reading them before the link belongs in a lane. The PC's graphics card
shares only 256 MiB (BAR1) with programs; on 2026-12-21 a third batch copy beside a live session died in the core at
"Failed to allocate Stream buffer" (exit 1): decide whether admission or an error text should know that, or neither.

## Hand-back
Write `/tmp/libazahar-py-p15-review.md`: verdict (GO / GO AFTER FIXES / NO-GO), findings with severity, file:line and
the exact plan change each asks for. Reply in about 15 lines: verdict, findings one line each, the path.
