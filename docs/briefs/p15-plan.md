# laz-1500: plan phase 15 (planner, read-only in the repo; no worktree)

Standing rules: `docs/map/rules.md` (read first: privacy, what never leaves the repo, identity). Commands:
`docs/map/runners.md`. Items: `docs/status/lazpy/1-in-progress/1500-live-combined-hold.md` and
`docs/status/lazpy/4-not-started/1510-live-end-survives-a-failed-write.md`. Shape and depth to match:
`docs/plans/phase-14.md` (its head and one section only).
Base: main as it is now. v1.5.0 is being released from it; phase 15 merges only after that release, so nothing here
may ask for a change before it. No builds, no emulator, no PC, no git writes, no edits in the repo: read code only.

## Decide and write
1. **Combined hold (laz-1500).** One live step holding {touch x,y | none, cstick dx,dy | none, keys mask, frames}
   together each frame, then releasing. Anchors: `python/libazahar/_live_steps.py` `touch` (~:174) and `cstick` (~:213),
   the `build.touch` path below them, and the host call that takes pad, circle, C-stick and touch per frame. Find out
   first whether the host ABI already carries all of them in one frame (then no ABI or protocol bump), whether the
   circle pad belongs in the step too, and how recorded input / movies and the state library see such a step.
   Fix the step's JSON and text shape, its limits and error texts, its docs, and the protocol number decision (6 or 7:
   what an old client or holder does with the new step).
2. **A live end that survives a failed write (laz-1510).** `Holder._end`, `_handle` and `_touch_idle` in
   `python/libazahar/_live_holder.py`. The caller gets its reason, cleanup runs, holder.log names the failed step.
   List every other unguarded write on those paths. Also keep the first error's traceback even when `_end` fails.
3. **Admission by commit headroom.** On 2026-12-21 the PC had 6.7 GB RAM free but no commit left (another program held
   50 GB of virtual memory), and sessions died. The live admission check looks at free RAM: say where, whether a
   commit check on Windows belongs there, its threshold with the reason, and what macOS does (nothing, if so say it).
   Leave it out if it does not earn its cost, with the reason.
4. **Test plan** (the owner's rule): each behaviour to prove in one line, the exact input that exercises it (use
   what `testapp` already reads back; name the field), the tool that checks it and what a pass looks like; one input
   per distinct code path; then one short paragraph on too narrow / overkill / too edge-heavy.
5. **Lanes**: sonnet-sized build briefs (about 100 calls each) with exact files and lines, order, gates, hours priced;
   what ships it (a v1.5.1, or only the PC install), as an option with a recommendation. Publishing needs the owner's word.

## Hand-back
Write the plan to `/tmp/libazahar-py-phase-15.md` (under 200 lines, no private project names: say "a peer session").
Reply in about 15 lines: the step's shape, the ABI/protocol decision, the lanes with hours, open decisions with a
recommendation each, the file path.
