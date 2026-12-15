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
Section 1 of `docs/plans/phase-10.md` rev 1.

## Evidence
- 2026-12-15 03:54 plan rev 0 86f3ba7 (opus); review 4788c04 SHIP WITH CHANGES, 9 majors; rev 1 answers every finding (section 12).
- 2026-12-15 18:29 M4 (end-to-end proof, plan-10 section 6) launched on Mac and PC from main 1d86197: one sonnet (afdbda7d48923b707), brief docs/briefs/p10-m4.md, output runs/p10/e2e-<mac|pc>.txt.
- 2026-12-15 18:39 M4 PASS on Mac and PC (agent afdbda7d48923b707, main 1d86197, PC install 77c560abb8 protocol 3): start, do (2 shots, sd lines), save/load-state, copy-sd, recipe EQUAL (top 1dfe4077.., log fabb1eb1..; PC hashes identical to the Mac's), stop + no pid, fault exit 11 then 14, idle ended:idle, PC linked seed (20 MB, link 1, copied [], bytes_shared 20971520). Files runs/p10/e2e-mac.txt, runs/p10/e2e-pc.txt; report /tmp/libazahar-py-p10-m4-report.md. Unproven: the recipe compare covers segment 2 only (the script saves and loads). Last gate before close: the PC 35-min survive rerun after m2 (tests/live_ssh_check.py, running).
- 2026-12-15 19:14 PC 35-min survive rerun after m2 (tests/live_ssh_check.py, install 77c560abb8, 18:38-19:13): route a start, do, route b start + do + alive at 5 min + stop, route a alive at 35 min, do at 35 min ok, stop ok; then the check printed `ssh-check: FAIL processes left of [6428, 6884, 21668, 16008]`: its gone() runs tasklist the instant stop returns, but stop's reply comes from the holder before it exits (p10chk-a end.json 19:13:31.853, activity.json still written 19:13:33.045). A CIM query at 19:13 found all four pids gone; M4 (18:29-18:38) found no pid left after stop on both machines. The no-process-left gate holds; the check's instant look is a test bug (lane F: poll gone up to ~10 s; also check that start NAME right after stop NAME works on Windows). The idle part did not run here (M4 proved idle on the PC). Log runs/p10/m4/ssh35/ssh-check.log.
- 2026-12-15 19:14 DONE: section 1's exit gate holds on Mac and PC (M4 both PASS; 35-min survive after m2; Mac live gate 18:26; phase 10 R/F in laz-1006). v1.5.0 only on Guy's word.

## Pointers
- Plan section: `docs/plans/phase-10.md` rev 1 (revised after the review; the green light)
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
Decision 2026-12-15 03:54 (night), kept by Guy at good morning (relayed by the good-morning session, 2026-12-15 08:41): live sessions count against the requester's own RAM check; our two-copies-on-the-PC rule
binds our lanes only (planner's proposal; flip with LAZ_LIVE_MAX=1 in live.cmd).
Requester's answers to the rev 0 questions: runs/p10/answers.md (ignored).
