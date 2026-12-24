# laz-1800: the one adversarial review of the roadmap (read-only)

Standing rules: `docs/map/rules.md` (read first). Under review: `docs/plans/roadmap-2.md` with `docs/research/feature-gap-2.md`. The ask, in Guy's
words, and the list of gaps: `docs/status/lazpy/1-in-progress/1800-roadmap-remaining-gaps.md`. Background for you only: `runs/p18/private.md`; nothing
in it may be quoted or paraphrased in a tracked file.
Change no file but your report. Build nothing, start no emulator, start no agents, do not commit.

## Try to break it
1. **Coverage.** Is every gap in the item's notes in a phase, with an exit gate that would catch it being missing? Sample at least 12 "closed" rows
   and 8 "open" rows of the recount against the code. Is any row left out with a weak reason?
2. **Facts.** Check the file:line claims that carry a decision: callbacks between batches, rewind's costs and its restart rules, the unwind tables, the GDB server over
   patch 0020, the mods folder, the voice mask, the texture hook, the POWER and lid messages, the four "not possible" rows. Wrong anchor, wrong
   conclusion, or an inference written as a fact: name it.
3. **Order.** Would another order find trouble sooner or rebuild the core less? Is phase 25 too big for one stack, and what happens if half of it fails?
   Does anything in 20 to 23 quietly need the core? Is phase 19 the smallest set of measurements that can change a decision?
4. **Compatibility.** The 1.x promise (`docs/USING.md`, first section), old states, repeatable runs, the frozen live protocol.
5. **Law and privacy.** Rules 1 and 3, `docs/reviews/release-ip-legal.md` and its conditions: do `.cia` boot, game patches, texture dumps and
   the wording of roadmap section 7 stay inside them? Say which phase needs a legal consult before its build.
6. **Size and tests.** Are the hour bases fair? Is a test idea too narrow, or overkill?

## Hand-back
Full report to `docs/reviews/roadmap-2-review.md`: verdict (GO / GO AFTER FIXES / NO GO), findings numbered by severity (blocker, should fix, small), each
with file:line, why it matters and the smallest fix. Reply in about 15 lines: the verdict, blockers and should-fixes one line each, what you could
not check.
