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
- 2026-12-22 12:29 W1, first runs of the wireless app (branch p16-w1, 5513bb5, spike core, Mac): two copies link and exchange about 130 packets each way in 900 frames, 0 missing, CRC right, stepping 1 frame (T1) and 4 frames (T2); roles written after boot are honoured (T4). Three copies, the failure cases, the planted fault and the gate are still running.
- 2026-12-22 12:32 W1 T3 FAIL, a fault in Azahar and not in the app: with a host and two joiners that connect at the same time, both joiners read node id 2 (runs/p16/w1/t3/summary.json; host `bad` 132). The host broadcasts the answer with the new node id, its client address field is never filled in, and a second copy still connecting takes it as its own. Checked in the core's source; the fix is in lane W2's brief (docs/briefs/p16-w2.md step 2, run R2).
- 2026-12-22 12:40 W1's other runs, all done: a third copy that joins later gets node id 3 and all six directions work (t3b PASS); 600 packets in a burst all arrive, at most 272 in one frame (T5 PASS); a dead joiner does not hurt the host (T6 PASS); leaving and joining again works (T7). Two gaps in the core for lane W2: a host that quits still reads 2 nodes and its joiner is not told, and eject does nothing (T8). Planted packet loss is RED as wanted. Numbers: the W1 report, filed in docs/reviews at the merge.
- 2026-12-22 12:54 W3 merged: host side of local wireless (4 calls, batch packet buffer) at host ABI 11; merged-tree C gate green, 3 planted faults red in the lane. Not proven: a real core, Windows, Linux.
- 2026-12-22 13:08 W1 (a5a87fbd41a049155, sonnet) merged: test app testapp-uds, two and three copies linked on the spike core, report docs/reviews/p16-w1-report.md. On the merged tree: 41 passed in the tests that name the touched files, plus the lazpy.2 refusal test with LAZ_CORE_OLD set (first real-core run of the ABI 11 host). The full suite was stopped at 32 % (load 90): 1 failure, test_idle_ends_the_session_and_the_holder, passes alone; 1 error was LAZ_CORE_OLD not set. Full suite is owed after HF merges.
- 2026-12-22 13:48 lane W2 (the kept core patch, brief docs/briefs/p16-w2.md) started from 23b77aa, opus, in the build tree lane SD left with patch 0025 and nothing planted.
- 2026-12-22 15:04 lane W2 done, patch 0023 on branch p16-w2 (a639252), NOT merged on purpose: against patch 0021 three hunks clash (CMakeLists.txt hunk 2, both of libretro.osx.def), the rehearsal lane re-makes them. R1 to R9 pass on two and three copies, gate_f2 0 FAIL; a lazpy.4 state is not refused, wireless open or not. An ejected copy rejoins after 24 frames (342 without the node removal), so brief W5b row N4 now checks when. A client learns its host left after 1 frame. Hand packets over every frame: a burst of 600 overflows with one take per 4 frames, at most 272 with one per frame. Not proven: the PC, a core with 0021 and 0023 together, the older wireless-open call. Facts for W3 and W5: docs/reviews/p16-w2-report.md.
- 2026-12-22 16:32 The three small faults of the second look are fixed on branch p16-w2 (9530d6d, e4c0d0a): a spectator who joins later hears every player, the others learn who left in the host's own frame, and app data that names a size outside 14 to 1492 is refused. Rows G1-G4 pass on the new core and the first three are red on the old one; old row R7 changed because beacons are now capped at 1024 bytes. Core sha256 eb7874de. Not proven: consoles, a real game with spectators, Windows and Linux builds. Report: docs/reviews/p16-fix2-report.md
- 2026-12-22 16:33 The wireless core patch and its test app options are merged from p16-w2. Until the rehearsal lane lands, the patches on main do not apply as a set, so no core is built from main.
- 2026-12-22 18:04 lane W5a merged (9a1ebb5): the Python base for wireless. Merged tree: 426 passed, 6 skipped in the fast tests that name the touched files. Not proven here: the Wireless class and its live tests (lane W5b). Report: docs/reviews/p16-w5a-report.md
- 2026-12-22 18:27 lane W5b: the 16 live tests of the Wireless class passed on their first run on the rehearsal core (16 passed in 252 s, 0e6d5d6). Linked at frame 97 (joiner) and 59 (host); copies from one state share its console id and the link is whole; host quit seen after 1 frame, eject back after 21, a third node's leave after 3 to 4; a burst of 600 arrives whole. The gate on 13b6a01 (main merged in, public names added) runs since 18:25: reds, fast suite, live file twice.
- 2026-12-22 18:42 lane W5b's gate on 13b6a01: five planted faults red, two survived (N14: the cut step held no data packet; N3: the core hides a console's own broadcast, the fast router test catches it), both corrected in runs/p16/w5b/fix-tree, their check is runs/p16/w5b/fixcheck.sh. Fast suite 1399 passed, 1 failed (a slot freed by macOS some ms after a failed start; the test now waits). Live run 1: 16 passed.
- 2026-12-22 18:49 the Wireless class is merged (branch tip d000114): 16 live tests green twice on the rehearsal core, fast suite 1399 passed with one late-release slot test corrected, seven planted faults red (N14 and N3 after a correction), p13 and p15 live files green. Mac only; Windows rows and the shipped core are open. Report docs/reviews/p16-w5b-report.md.
- 2026-12-22 20:26 Lane w6, Mac half, merged: USING 12g with two examples run word for word (linked [2, 2]), N9 with a socket control and its Windows branch (never run yet), N3 and N9 "2 passed", fast 525+434+441 passed, 0 failed. Report docs/reviews/p16-w6-report.md. Open: the PC rows (brief step 5).
- 2026-12-22 23:11 Closed against plan part B section 1, points 2 to 6, on core lazpy.5: all 16 live rows on the Mac ("16 passed", docs/reviews/p16-pc-report.md, step 5), N1, N2, N6 and N9 on the PC ("5 passed", N9 red with a planted socket), end to end check 39 on both. The three-copy row is Mac only by plan section 6; N4, N7, N8, N10, N12 and N14 to N17 have not run on Windows, also by that plan. Not proven: a real console, an app that is not ours. Not in a release yet.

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
