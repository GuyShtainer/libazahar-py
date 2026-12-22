---
id: laz-1630
title: lazpy
order: 1630
kind: step
parent: laz-1600
page: Camera input from a picture file
hours: -
---
# Camera from a picture

## What it is
The guest's camera shows a picture (or a list of pictures) the script chose.

## Exit gate
Set by the plan.

## Evidence
none yet

## Pointers
- Plan section: `docs/plans/phase-16-a.md` 2.1, 4.1
- Brief: `docs/briefs/p16-facts.md`
- Review: none yet
- Facts: `docs/reviews/p16-cam-report.md`

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 facts lane (source read, nothing run): no camera factory is registered in a libretro build, so the guest gets a blank picture. It needs a core patch of about
  60 lines (a factory, the settings, a host call that sets the picture, modelled on the microphone patch 0018). Frames arrive at a fixed guest-time
  delay, so equal pictures should give equal runs. Swap the picture only between `retro_run` calls.
- Risk to test early: loading a state while a capture is running may schedule a second completion event.
- 2026-12-22 11:16 plan part A written, not reviewed. Its open facts F1 (state load during a capture) and F2 (one app opens both services) are being measured by lane p16-a, brief `docs/briefs/p16-a.md`.
