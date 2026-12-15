---
id: laz-1000
title: lazpy
order: 1000
kind: phase
page: Live session: keep one emulator open and drive it step by step from separate calls (asked by a sibling project)
hours: phase-10
---
# Phase 10: live session (an emulator that stays open between calls)

## What it is
A long-lived background holder process per named session, driven by short CLI calls (`python -m libazahar live
start/do/shot/save-state/load-state/copy-sd/stop/list`), each answering with fresh top+bottom PNGs, the frame total
and new log lines. Exact frame inputs, a recipe file written per `do` so a hand-found walk replays with `run`. Up to
4 sessions, idle timeout (default 30 min), dies cleanly on stop or guest fault (with the fault record). PC first
(detached on Windows, survives the ssh call ending), Mac with the same commands.

## Exit gate
Set by docs/plans/phase-10.md after its one opus review.

## Evidence
none yet

## Pointers
- Plan section: `docs/plans/phase-10.md` rev 0 (in review)
- Review: `docs/reviews/phase-10-plan-review.md` (SHIP WITH CHANGES, 9 majors)

## Lessons and notes
Asked 2026-12-15 03:1x by a sibling 3DS project's session, after Guy asked this session to ask it what it needs (full request: runs/p10/request.md, ignored).
Its words: "Tonight a 'walk to two rooms from Guy's save' job took 25 blind runs, about a minute
each, and is still not there. Guy saw it and asked for this." Urgency high: Guy is waiting on those shots.
Their recorded limit: a state saved in one emulator process loads in another, but the game then ignores the control
file (at most 5 loads per rig), so one long-lived process doing the whole walk avoids it.
Transport to the PC: ssh (lane-pc upload route); `live do` must work as one ssh call returning PNGs it can pull,
or write them to a folder lane-pc already syncs. Mac first is fine if it ships sooner.
Started at night (goodnight flag 2026-12-14 23:17) on Guy's own "Work on libazahar-py. Ask the [sibling] session what
feature it needs built".
