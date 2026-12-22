---
id: laz-1620
title: lazpy
order: 1620
kind: step
parent: laz-1600
page: Local wireless between emulator copies
hours: -
---
# Local wireless between copies

## What it is
Two or more copies on one machine see each other over the 3DS's local wireless (UDS), so link play can be tested by script.

## Exit gate
Set by the plan.

## Evidence
- 2026-12-22 11:09 design (Opus, source read only, `docs/reviews/p16-wl-report.md`): feasible by our own transport. A core patch puts UDS packets in an outbox,
  the host carries them, a Python group steps every copy N frames and hands packets over at the frame edge. No socket, no port. Azahar's room
  server was set aside: its network threads change guest state at host time, so runs cannot repeat. Known gaps: a state saved with UDS open is
  broken today; clients never learn of an eject. Riskiest unknown: whether scan and connect work that way at all. Spike started, brief `docs/briefs/p16-wl-spike.md`.
- 2026-12-22 11:46 the plan is approved and lane W1 is building from b95c58c (brief `docs/briefs/p16-w1.md`).

## Pointers
- Plan section: none yet (the phase 16 plan comes after the facts)
- Brief: `docs/briefs/p16-facts.md`
- Review: none yet

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 11:03 legal consult (`docs/reviews/p16-ip-report.md`): fine with conditions. Azahar's rooms listen on every network interface by default: bind both ends to 127.0.0.1 and prove it by listing
  sockets. No Download Play, no public room list, generated MAC addresses only.
- 2026-12-22 11:21 plan section: `docs/plans/phase-16-b.md` 3, 4 (patch 0023; saving a state with wireless open is refused unless the caller asks to drop it; group states left out). Not reviewed yet.
- 2026-12-22 11:30 spike done, PASS (report `docs/reviews/p16-ws-report.md`, branch p16-ws, throwaway): two copies scan, connect and exchange data with packets handed over
  between two `retro_run` calls, at step 1 and step 4; two runs each give equal packet logs, screens, app state and SD logs; with wireless off nothing connects.
  What it changes: the console id is random per fresh folder and reaches the beacon, so equal runs need each copy to start from its own saved nand/;
  mac.txt counts at `<sys>/Azahar/sysdata/mac.txt`; an app must pull until empty (the event fires once per signal); one worker round trip per step.
  Not covered: three copies, Download Play gate, Windows export, eject, a dying worker, loading a state saved while connected.
  Its core is kept as `runs/p16/ws/core-spike.dylib`; its patch is out of `runs/p9/devcore-mac` again (source = patches 0000-0020; `build.inputs` there is stale).
