# Brief: plan 1.9.0 (laz-2800)

You plan; you build nothing. Write `docs/plans/roadmap-3.md` in this checkout and touch no other tracked file. No commit, no push, no make, no emulator, nothing on the PC. Notes and scratch go into `runs/p28/` (append findings to `runs/p28/notes.md` as you go).

## What Guy asked
He was shown five ideas and said "Plan them all. Good ideas":
1. **Log of system calls:** what an app asked the 3DS system for (service calls, and svc calls if cheap) and what it got back, to see what happened before a hang or crash. Users: native game ports.
2. **Lighter states in memory**, so rewind costs less. Today, small test app on the Mac: 0.39 to 0.54 s a point, 697 frames a second with rewind against 2692 without.
3. **List of draw calls** of a frame: which draw step put a wrong picture on the screen.
4. **Faster file saves of large apps on Windows** (laz-1904): 4.8 s against 0.6 s for a raw save in memory. Name the cause from what was measured; if it is not proven, the plan's first step is the measurement.
5. **The 14 live tests that stop in setup** on GitHub's Linux and Windows machines (no source-built test app, no testapp.elf), and the tone row missing in linuxlive.txt and winlive.txt.

## Read first (by the lines you need)
docs/status/README.md; docs/map/README.md; docs/map/rules.md; docs/status/lazpy/4-not-started/2590-core-parts-left-out.md; docs/plans/roadmap-2.md (its form, sections 1, 3 and phases 25 to 27); docs/plans/phase-25.md and docs/reviews/p25*review* for why patches 0033, 0037 and 0039 were cut and what was known of them; docs/research/phase-19-measurements.md; docs/status/lazpy/1-in-progress/1904-*.md; docs/status/lazpy/5-done/2700-*.md (lessons); core/README.md; core/patches/; the code each idea touches. The Azahar source is dl/azahar-src: never open its key headers (anything named for keys, default_keys, or under a keys path), never copy a key.

## The plan must hold
- One short section a phase: goal in plain words, what a user types (an example), what is changed (files, functions, patch numbers), ABI and live protocol numbers, what is refused, risks, what may be dropped and what may not.
- Every fact with file:line, marked measured / read / assumed. An assumption that a step rests on gets a cheap check as that step's first act.
- Order and grouping: every core change goes into ONE core rebuild (lazpy.7), because a rebuild costs a full gate run on two machines. What needs no core goes first. Say whether idea 3 fits in the same rebuild or should be its own later version, and why.
- For the log and the draw list: the cost when switched off (it must be close to nothing, and how that is shown), limits on size, and what a rewind or a state load does to them. No private data of a user in the log by default (typed text, user name).
- Old states: which of lazpy.5's and lazpy.6's states must still load, and how that is tested.
- **Test plan per phase** (Guy's rule): each behaviour on one line, the exact input that exercises it, the tool that checks it and what a pass is; then one paragraph on size: too narrow, overkill, too edge-heavy. One input per code path. The set is minimal; no test twice; the full suite once, on the final joined tree.
- Work split for at most 1 opus and 3 sonnet agents at once, few and big lanes; hours for each phase as low/high, from docs/hours.tsv's figures for like work, not guessed.
- Release: by the route of docs/plans/phase-27.md, with its lessons. A push and a release each need Guy's own word.
- What only Guy can decide, at most three questions, each with your recommendation.
- Privacy: no user name, mail address, /Users/ path, other session's name or commercial game's name in the text.

Plain, short sentences. At most 350 lines.

## Answer
At most 15 lines: the path, the phases with hours, the order, the riskiest bet, the questions for Guy.
