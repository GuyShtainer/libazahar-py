# Phase 16 plan: adversarial review (read-only; nothing built, no emulator run, no repo file changed)
Written 2026-12-22. A = `docs/plans/phase-16-a.md`, B = `docs/plans/phase-16-b.md`. AZ = `dl/azahar-src/build-src/azahar-unified-source-2126.2/src`.

## Verdict: GO AFTER FIXES. 2 blockers, 10 should fix, 13 small.

**Measurements taken into account.**
- Camera/NFC probe (F1, F2 pass on lazpy.4, reported by the lane, `docs/reviews/p16-a-report.md`). One `.3dsx` opens both services: drop the `.cia` fallback. F1 used the blank, constant picture, so it proves the event chain only. It does not prove the context B size bug, a save close to a completion, or a drain that ran frames.
- Wireless spike: I had no verdict message. I read `runs/p16/ws/*.out` myself. Connect and data work at step 1 (connected at frame 39) and step 4 (frame 46). n1a = n1b, n4a = n4b and bat4a = bat4b in every field except time (compared with a script). `off` never connects. Pair 114-151 fps, single 167-188, on a loaded Mac. So B's "pass at 1 and 4" branch applies; have the lane's own report confirm it.

## Blockers
**1. The save refusal changes callers that never use wireless groups** (B 3.2 row "in a group or not", 4.2 `host/state.c`, N7).
- Evidence: B:150 itself says such a save "works well enough" today. B:37 (gate 5) says "Wireless off is the behaviour of lazpy.4 (N8)", and the brief asks for no change for them. An app that opens wireless at boot would start failing on `save_state`, raw saves and live saves.
- Change: refuse only when `azh_net_enable` is on for that copy. Otherwise save as today, plus one USING line. Then delete `drop_wireless`, `azh_net_drop_ok`, `--drop-wireless`, the protocol key, and W5's edits to `live.py` and `_live_holder.py`. Gate 5 (B:37) and N7 become: refused in a group; saved as before outside one.

**2. Lanes C1 and W2 cannot pass their own gate** (A:298, B:373, `gate_f2.py --only keyblob,symbols`).
- Evidence: `tests/gate_f2.py:260-268` compares exactly (`have != want`): the unpatched `.def` plus the 12 names of `LAZPY_EXTRA`. C1's core exports 13, but the list is only raised in C2 (to 17). W2's dev tree is 0000-0020 + 0025 + 0023 (B "Dev core"), so 12 + 4 = 16 names, while the list says 17 before W2 and 21 after. SD is fine (12, merged before C2).
- Change: give `gate_f2.py` an `--extra-names` argument (or read the names added by the patches in the tree under test). C1 passes 13 and W2 passes 16. The checked-in 21 is proven once, in the rehearsal tree before W5, and again at step B.

## Should fix
**3. A breakpoint ends the wireless group for good** (B:145). "Make a new group to go on" cannot work: B 3.2 also refuses a join when the app already has wireless open. Debugging a connected pair is then impossible. Change: a stop by break, watch or step keeps the group; the next `link.run` finishes the open frame first. Only an exit, fault or dead worker ends it.

**4. `link.close()` with wireless open is undefined** (B 4.1). `lazpy_net_enable(NULL)` returns -2 "wireless is open", which is the normal state at the end of every run. Change: off is always allowed, drops queued packets, and later sends are dropped silently. Say what the member copy may do afterwards. Add it to N12.

**5. After an eject, host and client disagree** (B 4.1, N4). `EjectClientHLE` (AZ `core/hle/service/nwm/nwm_uds.cpp:1065`) only sends the frame. The host keeps the node in its map and count, and `HandleAuthenticationFrame` (:474) silently refuses an address it still has. With the new client side the ejected copy goes "not connected" and can never rejoin. Change: on eject the host also removes the node, with the steps `HandleDeauthenticationFrame` (:499) uses. N4 also checks the host's node count and one rejoin.

**6. S4 cannot find a forgotten path** (B S4). It greps the twelve places already known. Change: load A's state in B, save again from B, unpack the core stream, and assert A's folder appears nowhere. That row can fail for a thirteenth place.

**7. S3 needs a core that is not there yet** (B S3, B:371). `runs/p16/core-lazpy4` is only copied at step B, but lane SD runs in wave 1. Change: the main loop copies it before wave 1.

**8. "No host path in a state" is false** (A:75, T18). States hold the work folder's path; that is what the SD fix is about, and B's point 4 already says so. T18 as written ("neither the home folder") would go red if the work folder is under home. Change both to "neither the tag's file name nor its folder"; T18 uses a tag in a folder of its own. IP condition 4 is about the tag only, and that part is met.

**9. L4 can redirect another project's Docker** (B 5.4). `colima start --help` lists `--activate` with default true: starting `lazpy-linux` switches the machine-wide Docker context. A plain `docker` command before that hits another project's VM. Change: `--activate=false`, every command as `docker --context colima-lazpy-linux`, and record the context before and after (must be equal). Two other VMs already hold 8 + 3 GB of an 18 GB Mac, so start only with memory free and drop the optional core build.

**10. Gate 6 / X4 claims "no internet socket" on Linux without testing it.** X4 runs the released app in one worker; wireless never opens there. Change: claim Mac and PC only (N9).

**11. The capture rate reads as a promise the guest will not see** (A:54). 67 ms is the time from `SetReceiving` to completion (AZ `core/hle/service/cam/cam.cpp:63, 203, 225`), not the time between pictures. The probe app saw one per about 6 frames (100 ms), because it re-arms only after the wait, then does a CRC, an SD log flush and drawing (`testapp-camnfc/source/main.c`, `cam_one`). The rate in the plan is right; that this extra work accounts for all ~33 ms is my inference. Change: "completes 67 ms after the app asks; the rate an app sees also depends on its own loop". Also A:46, "from the next frame on" contradicts A:54: a picture set in mid-capture is in that capture. T4 must compare runs with each other, not with a computed frame.

**12. Lane gates name a Python without pytest** (A:298-302, B:373-375). The default `python3` here has no pytest; `/usr/local/bin/python3` (3.14, pytest 9.2.0) does. Name that interpreter in every brief.

## Small
13. A T8 and 4.5: the app as built has `write=1` and `again=1`, not "press A" and "B".
14. A T5: give context A another size than B and use the non-uniform T1 picture, or the `contexts[0]` plant may stay green.
15. A 4.1: with deferred capture, guard `get()` with `valid()`: a driver re-init during a capture, followed by a save, can reach an empty future.
16. A 4.2: the log lines in `nfc_device.cpp:70, 75, 305, 311, 316` print the "file name", which is now 540 raw bytes. Print a fixed text. `nfc_remove` must copy the bytes before `UnloadAmiibo` clears the string.
17. A T9: `GetAmiiboDate` (`nfc_device.cpp:1027`) uses local time, so never compare tag bytes between Mac and PC; confirm the row runs with a fixed guest clock.
18. A C1: a core with only the camera export is refused by lane H's ABI 11 host (none/all/some rule). C1 uses the ABI 10 host with its ctypes script; say so.
19. B 2.2: the wrapper at `layered_fs.h:145-146` changes nothing, since that path is `load/mods`, left alone by design (`ncch_container.cpp:641-646`). Ten places, not twelve. USING: a restored state still reads the saver's `load/mods`.
20. B 2: USING must say that a restored state now sees the new copy's fresh NAND, so NAND data written before the save is not there.
21. B 3.2: 1 MiB per frame times step 30 is more than the 8 MiB batch buffer (4.2). A full buffer is the same `HostError`; test it in N10.
22. B 3.1: `run(n)` with n not a multiple of `step` ends in a short step, so splitting calls changes results when `step` > 1. Say so.
23. B N2: the app must read `role.txt` when it opens wireless, not at boot (the spike's app reads it at boot, `testapp-uds/source/main.c:215`). Otherwise both copies restored from one state have one role.
24. B 3.3: "No network socket is opened for it" is right for local wireless. Add: an app that uses internet sockets itself still opens real ones (AZ `soc_u.cpp:845, 895`).
25. B 5.4: `test-windows.yml` runs on a push to any branch, so each CI round also starts a Windows job. Put it in the question to Guy.

## The legal conditions (`docs/reviews/p16-ip-report.md`)
| Condition | State in the plan |
|---|---|
| No key input of any kind; encrypted tags refused | Met (A 2.5, 4.2, T11, T18) |
| Synthetic tags only, generator with fixed bytes | Met (T12) |
| `*.bin`, `*.nfc` in `.gitignore` | Planned, not there yet; no tracked file matches. Merge it before lane N creates a tag |
| Tag copy: no file name in a state | Met; wording wrong (finding 8) |
| Key detail cut from `p16-nfc-report.md` before commit | Mostly done: it now says keys are not loaded. Line 53 still names one key slot, and line 18 says "names above" though they are gone. Cut both |
| Feature name used sparingly, item titles neutral | Met |
| Wireless: no socket, no beacon key, Download Play gated, own addresses, own app | Met by design; N9 and N13 are the proof |
| Host path wording for the SD fix | Right in B, wrong in A (finding 8) |

## Test rows
- **Cannot fail:** S4 (finding 6); X4's socket part (finding 10); T5 if A and B have one size (14).
- **No row for a real path:** a break inside a group and going on; `link.close()` with wireless open; host state after an eject; rejoin.
- **Overkill:** N13 as a kept test (do it once in lane W2); S3 beyond the old-state gate; N11 with two processes (one fake is enough); the N12 rows that only repeat `ArgumentError`.

## Size: what to cut, in order
1. `drop_wireless` through C, Python, CLI and live (follows from blocker 1). About 0.3 h, and it takes W5 out of LV's files.
2. The optional core build in the container, the `.cia` fallback, and slot 0024 (B itself says Linux has no patch).
3. Merge lanes: K into G; W4 into W5; Q with LV (same wave, both wait for P); L1 + L2. Four fewer lanes, briefs and merges.
4. If hours run out: **drop L3 and L5 first** (core script, workflow, CI rounds). They end at a push only Guy can allow, and nothing else waits for them. Keep L1 + L2 and a short L4 (X1-X3), which is all gate 7 needs.
Do not cut SD, N2, N9 or T19.

## Frame and merge order
- One ABI bump, one protocol bump, one rebuild: consistent. No deadlock in the merge order; the only lanes that cannot run their gate are C1 and W2 (blocker 2), and SD for S3 (finding 7).
- Without `drop_wireless`, part B adds no protocol key; fix the frame table (A section 0, B section 0).

## Linux without a push
The route is real: colima and docker are installed. An arm64 container proves that the host compiles with gcc, the C tests and the fast Python tier. It leaves x86-64, the core build, lavapipe and the slow tier unproven, as B says. `--vz-rosetta` might run x86-64 there; not tried.

## Checked and found right
- SD load order: the user folder is set long before a state loads (AZ `core/core.cpp:945`). The marker `/Azahar/sdmc/` also holds on Windows. No archive path sits outside the known places. `UpdateUserPath` is never called in the libretro build.
- NFC: the file name is opened in only two places (`nfc_device.cpp:55, 301`). `IsAmiiboValid` refuses encrypted or random bytes. The random fillers are all named.
- Camera: the `contexts[0]` bug is real (`cam.cpp:1174-1177`); a completion event is not doubled by a load.
- Wireless: nothing in the libretro build starts Azahar's network, so local wireless opens no socket. No random number or host clock in `nwm_uds.cpp`. Status 3 / reason 4 in N4 is right. Packets sent while handling a `put` leave with the next step, in a fixed order.
- `AZH_MAX_FIELDS` is full at 192. The export lists named in B 4.1 are the exact compares I found.

## Not checked
`git apply --check` of any patch; whether old states load (needs a run); PC behaviour; the camera and NFC lanes' full research reports; items 1620, 1630, 1650; hour estimates against `docs/hours.tsv`; apt package names; the ~14 h total beyond the lane count.
