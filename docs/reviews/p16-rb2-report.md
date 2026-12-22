# Lane rb, task 2: briefs W2, W3, L4, W5a, W5b (part B)
Verdict: ready to dispatch once <BASE> is filled in. Nothing built, run or committed.

## Files (main checkout, uncommitted)
docs/briefs/p16-w2.md (76 lines), p16-w3.md (65), p16-l4.md (48), p16-w5a.md (47), p16-w5b.md (59); docs/plans/phase-16-b.md.
There is no p16-w5.md: W5 does not fit about 100 calls. Split point: "everything below `Wireless` is merged". W5a = router, slots, worker ops, console ids, member refusals, error texts. W5b = wireless.py and the live rows, from main with W5a merged.

## Plan holes fixed in phase-16-b.md
1. l.28 `packets` defined; worker ops `net_enable`, `net_state` named beside `net_run`.
2. l.147-149 what the finished cut step means: frames 1..L of the new call, its inputs and shots kept, lowest index if two copies stop.
3. l.151-152, 238 a copy keeps its slot between its two boots: the opener holds and releases it, not the client.
4. l.174-175 a fatal guest error counts as a dead worker; a guest exit does not.
5. l.224-228, 240 which host calls work with a frame open; overflow is AZH_E_IO; `from_code` today would answer the wireless save refusal with the breakpoint text, W5a corrects it.
6. l.242 and the risk row: the SD folder is emptied before the second boot only if it was empty before the first (or `fresh_sd`), so a caller's files are never deleted.
7. l.371-375 brief paths, W2 also N3, W5a 0.5 h and W5b 0.7 h (sum still 5.8).
8. Dev cores, shared files, merge order: 0023 applies before 0025 by name; 0021/0022 kept out of W2's tree; W5a before W5b.

## For the main loop
- Before W2: SD done with runs/p9/devcore-mac and no plant left in it; W1 merged (testapp-uds on main).
- W2 runs gate_f2.py from a copy inside the dev core tree, because that script compares with the patches of its own repo root. If BASE holds 0021/0022, W2 deletes them from the dev tree's copy only.
- W2 and C2 both change CMakeLists.txt and libretro.osx.def: the rehearsal tree needs those hunks of 0023 re-made on top of 0021/0022. W2 names them.
- W5a/W5b: give the path of the rehearsal core (21 exports) at dispatch; both briefs call it <CORE>.
- W5b needs `uds_app` in conftest.py (W1's wiring commit) and `old4_core` (SD's).
- in-use.tsv rows come from the lanes: runs/p16/{w2,w3,l4,w5a,w5b}; L4 also the VM profile lazpy-linux.
- W3 cannot run `make win64` on this Mac: PC, at merge.

## Open points
- W2 R8: a refused lazpy.4 state is a stop for Guy.
- L4 needs over 30 % free memory and 15 GB free disk before it starts the VM; memory was 33 % free when last looked at, so it may have to wait for a quiet moment.
- W5b is the fullest brief; if it runs out, N14 and N3 are its last rows and it reports which are missing.
- Code anchors were read on main before lanes H and P; H's report was read and used, P's brief too. Lanes are told to grep.

## Checks
tools/docs_check.py: no FAIL. The home path, hardware address, mail and private IP patterns of tools/pushcheck.py: no hit in the five briefs; home path and hardware address: no hit in the plan's diff. The private word list was not run (I do not have it).
