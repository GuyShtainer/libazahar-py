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
none yet

## Pointers
- Plan section: none yet (the phase 16 plan comes after the facts)
- Brief: `docs/briefs/p16-facts.md`
- Review: none yet

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 11:03 legal consult (`docs/reviews/p16-ip-report.md`): fine with conditions. Azahar's rooms listen on every network interface by default: bind both ends to 127.0.0.1 and prove it by listing
  sockets. No Download Play, no public room list, generated MAC addresses only.
