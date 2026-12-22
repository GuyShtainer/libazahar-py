# Lane C2 report: core patch 0022, an NFC tag from bytes

**Verdict: done.** Patch written, built from a fresh unpack with every patch of the worktree (0025 included), both gates green, five planted faults seen red.
Mac emulator runs only; nothing here is a hardware pass.

## Commits (branch p16-c2, base 07385ab, not pushed)
- 295170d core/patches/0022-lazpy-nfc.patch (new)
- 7c8f2a9 tests/gate_p16_c.py: rows T7a T7b T8 T9 T10 T11
- 91b2f4f tests/gate_p16_c.py: T8's second tag, as the coordinator ruled (runs/p16/c2/t8-proposal.diff)

## F3 and F5
- **F5 yes**: a tag can be placed right after boot, before any frame. T7a: `lazpy_nfc_place` returned 0 with the device still in state 0 (off); the guest's later search found it, logged serial 4C5A009E, state 5.
- **F3 yes**: a mounted tag goes through a saved state. T10: a new process loads the state, runs 400 frames (over the old 3 s timer) without an NFC call: state 5, tag on, same 540 bytes. After a reset a read gives -5, state 0.

## Gate, word for word
Core: <MAIN>/runs/p16/devcore-a/build-core/azahar_lazpy_libretro.dylib, sha256 a4ed6562906c76006c793be611d38f1721a78a07fb3f33ccdb11d8568aee2d03.
Build 15:20:25 to 15:35:48, rc 0; 0022 and 0025 both "ok" (0025 applies on top of 0022).

gate_f2 (exit 0):
```
PASS keyblob all f1 checks hold
PASS symbols.ours the 25 retro_* names plus the 12 lazpy_* names
PASS symbols.stock exactly the 25 retro_* names
gate_f2: 0 FAIL, gate_c.failed 0
```
gate_p16_c (exit 0):
```
T1: PASS guest crc 70F69D45 = script's 70F69D45 on 4 captures
T2: PASS corners 554D 1595 FF1D 95E2 = by hand
T3: PASS t3-cam0 DA896A2A; t3-cam2 CDF34AC6; t3-cam1-default D587E8F0; t3-cam1-none 97F600D2
T4: PASS 3 logs equal (56 lines), A and B both seen
T4b: PASS capture 3 = B AB023AD0, not A DE6F6662
T5: PASS a: saved at frame 15 (k=0, count 2), 3 runs equal, crc 70F69D45; b: saved at frame 18 (k=0, count 2), 3 runs equal, crc 70F69D45
OLD: PASS state loaded, 20 captures, the picture 70F69D45 shown
T7a: PASS place 0 before frame 1 (state 0), serial 4C5A009E logged, state 5
T7b: PASS placed while searching, serial 4C5A2BB5, state 5; second place -4; removed, the guest saw it
T8: PASS app areas as the guest wrote them; t8-new write counter +2, app area d8d8d8d8...; t8-own write counter +1, app area 10111213...
T9: PASS tag, log (17 lines) and g_camnfc equal; write date 2000-01-01
T10: PASS mounted, on and the same bytes 400 frames after a load in a new process; after reset read -5, device [0, 0]
T11: PASS places [-3, -3, -3, -2, -2], every read after them -5, still searching
gate_p16_c: 13 passed, 0 failed
```

## Planted faults (each built, run, taken out; log runs/p16/c2/plants.log)
| Fault | Row | Result |
|---|---|---|
| LazpyPlace works only while searching | T7a | RED: never found, device [0, 2, 0]; T7b stayed green |
| keyless fallback back in LoadAmiibo, check out of LazpyPlace | T11 | RED: places returned [-3, -3, -3, 0, -4] |
| Flush returns ok without copying | T8 | RED: both counters +0, first area 00 |
| timer's early return gone | T10 | RED: 400 frames after the load the device is [0, 4, 0] |
| write date from the computer's clock | T9 | RED: write date 2026-12-22 |

They were built in three sets (first two, next two, last), against the row text of 7c8f2a9, on incremental builds. In that text T8 was already red on its second tag; the
Flush fault is told apart by its message (first tag's area and both counters). The faults were not run again after 91b2f4f. In set B T9 was red too, because with Flush broken it kept the placed date 2001-02-03.
The dev tree was re-unpacked by the full build after that, and its nfc_device.cpp was byte-equal to the clean copy: no fault left.

## Measured write counts
Default tag +2 (initapp, update). Tag with the app's own app id +1 (update).

## Where the work differs from the brief
- **T8, second tag.** The brief wanted D8 everywhere. The app reads the area of a tag that is its own over its D8 fill and writes that back (testapp-camnfc/source/main.c, 291-294). By the coordinator's ruling the tag now
  carries its own pattern, and the row wants that pattern back, the crc the guest logged for it, and +1. **Limit: for the second tag a lost write shows only in the counter, because the bytes going in and coming out are equal.** The first tag shows a lost write in both.
- **T9** places the tag with write date 2001-02-03, because make_test_tag already sets 2000-01-01 and the row would have passed without any write.
- **T7b** uses serial 0x2B000007 (the app logs only the first four id bytes, the same for serials 1 and 7) and also checks: second place -4, remove 0, state 4 seen by the guest, read -5, second remove -5.
- **Removed as orphans** in nfc_device: SetAmiiboName and BuildAmiiboWithoutKeys, used only by the keyless fallback that is gone.

## Not proven
- The random fillers are now zeros. `grep -c AutoSeededRandomPool nfc_device.cpp` = 0, but **no run is behind this change**: the test app writes the whole area, so every filler length is 0; the delete and format paths are not run either.
- A second tag in one run: after a removal the app's reset is refused by the service (InvalidOperation in the removed state), so this app never searches again. Untested, not known to be broken.
- Windows: not built. tools/build-core-win64.sh does not name lazpy_camera_frame or the four lazpy_nfc_* exports; its export list is the main loop's.
- The core still calls itself lazpy.4, as the brief says.
- The OLD row loads C1's state where it lies; the run writes into old.state.work (log.txt, host.log, host.map, a shader file). old.state itself is unchanged.

## Hand-over
core/README.md patch-table row:

| `0022-lazpy-nfc.patch` | NFC tag: exports `lazpy_nfc_place(tag, 540)`, `lazpy_nfc_remove()`, `lazpy_nfc_state(out[2])` (device state 0..6, tag on), `lazpy_nfc_read(tag, 540)` in the new file `citra_libretro/lazpy_nfc.cpp` (0 ok, -1 not running, -2 not a plain tag, -3 null or wrong size, -4 a tag is on, -5 none on). The bytes live in the string the device already saves, so a state carries the tag; plain layout only, no file and no key is read, a flush writes back into the bytes; a tag may be placed before the guest searches and stays on until removed (no 3 s timer); unused areas are filled with zeros, not random bytes. No serialize change |

docs/storage/in-use.tsv: the first two rows are on main already (lines 89 and 90); only the third is new:
```
.claude/worktrees/p16-c2	laz-1640 lane c2 worktree	2026-12-22	laz-1640 core patch merged
runs/p16/c2	laz-1640 lane c2: gate output, kept states	2026-12-22	phase 16 closed
/tmp/libazahar-py-p16-c2-report.md	laz-1640 lane c2 report	2026-12-22	moved into docs/reviews
```

Save-state library: <MAIN>/runs/p16/c2/gate/t10/s.state (work folder <MAIN>/runs/p16/c2/gate/t10; keep them together). Shows: testapp-camnfc with mode=nfc write=1 again=1, default make_test_tag() placed, written and mounted (state 5, tag on).
Fits: the core above (0000-0022 + 0025, "2126.2-lazpy.4"), app sha256 cd3f48b64f409e8c730d35cc238ded0e1c55781e2f0e06256c32ad5ca498e48f. A core without 0022 does not know the stored tag. Remake: gate row T10.

State left: devcore-a built and clean; Mac lock free; no process of mine running; worktree clean. My scratch (session folders, planted cores) is deleted; logs, scripts, orig/ and the T10 state stay in <MAIN>/runs/p16/c2 (5.4 MB).
