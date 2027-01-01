---
id: laz-6200
title: lazpy
order: 6200
kind: phase
page: Stop or warn when an app uses a 64-bit atomic at an address a real console refuses
hours: phase-64
---
# A fault for atomics at a badly aligned address

## What it is
A real ARM11 stops an app that runs `ldrexd` or `strexd` on an address that does not divide by 8. The emulator lets it
pass, so a build with no fault here can stop a console in its first second. Wanted: a switch for each session that raises
the guest's data abort with pc and address, and a count in the session's report; at the least a log line.

## Exit gate
A static 64-bit variable forced to an address ending in 4 and read with `__atomic_load_n`: with the switch on, the run ends
as a data abort whose pc is the `ldrexd` and whose address is the variable; with it off, the run is as before and the
report counts it. Plain `ldrd`/`strd` on a 4-byte address raise nothing. The speed with the switch off is unchanged.
The plan (phase 64) is written and being reviewed: runs/p64/phase-64.md.

## Evidence
none yet

## Pointers
- Plan section: none yet
- Review: none yet

## Lessons and notes
- 2027-01-01 01:07 Asked for by one of our 3DS ports. Seen once on a real Old 3DS (Luma v13.4) as they report it, not measured by us: a 64-bit atomic at 02750554, a data abort with fault status 1 (alignment), pc on the `ldrexd`; the same build ran here with no fault on the New and the Old model.
- The architecture asks the same of `ldrex`/`strex` (4 bytes) and `ldrexh`/`strexh` (2 bytes); nobody has seen those fail on a console yet. Plain `ldrd`/`strd` on 4-byte addresses do work there and must stay allowed.
- Not urgent for the asker, whose build now checks these addresses in the ELF. It needs a core change, so it cannot be in 1.20.0, which carries the unchanged core lazpy.15.
- To decide in the plan: off by default or on; whether the count alone is always on (its cost in speed); the other two sizes, which could be tried on a console together with laz-5600.
- 2027-01-01 02:56 Planning starts beside phase 63 (brief runs/p64/briefs/P.md), covered by the yes Guy gave in advance to the next features (laz-6300).
- 2027-01-01 03:05 Plan written from code only (runs/p64/phase-64.md, 163 lines): the count always on, the stop a boot option and off by default, a stop before a chosen call, a small lcov file as the first thing to drop; core lazpy.16, ABI 19, live protocol 21. Three lanes, 10 tests. Its review runs (brief runs/p64/briefs/R.md).
- 2027-01-01 03:13 Review of the plan (opus): ACCEPT WITH CHANGES, 0 blockers, 7 majors, 14 minors, runs/p64/review-64.md. The gravest: with the stop off, a paired 64-bit atomic at an address % 16 = 12 should crash the emulator itself on the Mac (the host instruction was run and faults; the way through the emulator is only read). The revision cures it in the core.
- 2027-01-01 03:32 Plan revised, all 21 findings taken: docs/plans/phase-64.md; briefs K, L, W in runs/p64/briefs. Found beyond the review: the host swap is in four places, and two more tests pin the old numbers. Lanes K and L start.
- 2027-01-01 03:34 Lane L is done on 64-l (64ce7752, c888df2d): the list of call stops, the record of bad atomics, the lcov text; 2 tests passed, both red proofs seen. Not tried on a real ELF or core; not joined before the release of phase 63.
