# laz-1500 and laz-1510: as-built review of phase 15 (read-only, one opus)

Read `docs/map/rules.md` first, then `docs/plans/phase-15.md` (decisions D1 to D8, tests 1 to 16) and
`docs/reviews/p15-review.md`. What was built: `git diff d9fd2c4 37ef250 -- python tests docs/USING.md` in the main checkout
(merges 331c89c, 18a858b, 37ef250). Lane reports: `docs/reviews/p15-{admit15,combo15,end15}-report.md`.
One thing is outside the plan: commit 562cf8e. In exact mode a release that falls after the last frame of a `do` is
held back and given to the next batch as a frame 1 input (before, the guest saw it inside the last held frame).

Read-only: no edit in any checkout, no commit, no emulator, no PC. Small Python scripts against the fakes are fine, run from
your scratch folder. The Mac is loaded: no full suite.

Look for real faults, in this order:
1. Held-back releases: every path between two batches (state save and load, reset, `stop`, watchdog and idle endings, a
   breakpoint inside a batch, a failed or timed-out batch, recipe record and replay, `--no-exact`, `step`, `wait 0`,
   peek or poke between batches). Can a release be lost, applied twice, applied in the wrong order against a new press, or
   be missing from a saved state or a recipe? Does the reply or the docs say something that is no longer true?
2. Endings: can any failure in `_end`, the replies, the recipe or the logs still hide the reason, skip closing the emulator,
   or leave the slot or the lock taken? Can a guard hide an error that must be seen?
3. The `combo` step: parsing, clamps, key masks, breakpoint and back-to-back behaviour, protocol 7 against older clients.
4. The Windows commit check: wrong units, a wrong field, a refusal on a healthy machine, the race when a file is linked.
5. Tests that would pass with the feature broken. Name the fault you would plant.

## Hand-back
Full report to `/tmp/libazahar-py-p15-asbuilt-report.md`: verdict SHIP / SHIP WITH CHANGES / BLOCK, then each finding with
severity, file:line, the concrete input that goes wrong, and the smallest fix. Mark each as proven (how) or read only.
Say what you checked and found sound. Reply in about 15 lines.
