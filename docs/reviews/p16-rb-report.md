# Lane rb: part B revised, wave 1 briefs written (22 Dec 2026)

Files: docs/plans/phase-16-b.md, docs/briefs/p16-sd2.md, p16-w1.md, p16-l1.md. Nothing committed, built or run. tools/docs_check.py: all PASS.

## Findings (all done, none refused; 11 and 13-18 are part A's)
1 save refusal only while net_enable is on: 3.2, 4.2, N7. 2 --extra-names: section 0 fact 2, Gates. 3 break keeps the group: 3.1, N14. 4 link.close always allowed: 3.1, 4.1, N7, N12.
5 eject: 4.1, N4. 6 only /Azahar/load/ may stay in S4. 7 kept lazpy.4 core: S3. 8 workdir path in every state: section 0 fact 4. 9 container commands: 5.4. 10 Linux CI needs Guy's push: X4, sections 7 and 10.
12 lanes and order: section 7. 19 ten places: 2.2. 20 USING lines, NAND: 2.4. 21 overflow is an error: 3.2, 4.2, N10. 22 step bullet: 3.1. 23 role read at button A: 4.4, N2.
24 USING on saves: 3.3. 25 Linux claims: 5.4, section 9.

## Changed beyond the review
- Console ids are fixed by a double boot in Wireless.open (the spike found a random id per fresh folder); proof is N2(a). 3.1 lists what repeats.
- One save refusal, in the host. Four host calls, not five. New row N14. RebaseUserPath sits in its own header so a fast test compiles it alone. N2(b) needs patch 0025.
- core/README.md rows are handed over as text, as in part A's briefs.
- p16-sd2 builds the core once in full through build-core.sh (about 27 min): the dev tree's build record is old and holds patches 0000-0015 only, and gate_f2's keyblob check reads that record.
  The library now in runs/p9/devcore-mac is still the spike's (16 lazpy_ names); its source is clean. Nobody should use that library before SD's build.

## Briefs let a lane commit shared wiring once
sd2 and w1 put conftest.py and Makefile lines in one last commit named "wiring:", so their own tests run. The main loop takes or rewrites it.

## For the main loop
- Fill <BASE> in the three briefs.
- docs/storage/in-use.tsv rows: .claude/worktrees/p16-w1, .claude/worktrees/p16-l1, runs/p16/sd2, runs/p16/w1, runs/p16/l1, /tmp/libazahar-py-p16-{sd2,w1,l1,rb}-report.md.

## Open
- Not known: whether a .3dsx may open ext data and NAND (sd2 step 2 measures it; a refused button is dropped). Whether three copies work (w1 T3). Whether the client is told that the host left (needs patch 0023).
- Two copies from one state share a console id: unproven until W2 (N2b).
- A refused lazpy.4 state stops lane SD for Guy.
- Linux C code is not compiled before L4.
