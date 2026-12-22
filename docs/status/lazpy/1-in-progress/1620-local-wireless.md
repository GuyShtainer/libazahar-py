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

## Pointers
- Plan section: none yet (the phase 16 plan comes after the facts)
- Brief: `docs/briefs/p16-facts.md`
- Review: none yet

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 11:03 legal consult (`docs/reviews/p16-ip-report.md`): fine with conditions. Azahar's rooms listen on every network interface by default: bind both ends to 127.0.0.1 and prove it by listing
  sockets. No Download Play, no public room list, generated MAC addresses only.
- 2026-12-22 11:21 plan section: `docs/plans/phase-16-b.md` 3, 4 (patch 0023; saving a state with wireless open is refused unless the caller asks to drop it; group states left out). Not reviewed yet.
