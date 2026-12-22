# Lane e2: phase 16 end to end, checks 39 and 40, golden (Mac half)

**Verdict: PASS on the Mac**, on core lazpy.5 (sha256 35053e45168a4019409a7bd33262cf119b7e295a7a53c9b47e66341cc2d09297), machine load 39 to 73. The PC (brief step 5) was not contacted.
`<MAIN>` = the main checkout, `<WT>` = `<MAIN>/.claude/worktrees/p16-e2`, `<OUT>` = `<MAIN>/runs/p16/e2`.

## Commits (branch p16-e2, base 2f9e699, not pushed, not merged, tree clean)
- 296c109 checks 39 and 40; tests/python/test_p12_e2e_cli.py lists the two new names
- 97e62db tests/data/p16-golden.json (tests/p11_e2e.py needed no edit)

## Lines 33 to 40 (mac1, at 296c109)
```
E2E 33 camera_picture: PASS guest crc 1FBF1F85 = our conversion's on 3 captures, first one included
E2E 34 camera_change: PASS two equal logs of 56 lines, captures show 1FBF1F85 then 18B5A197
E2E 35 tag: PASS serial 4C5A35AB found, 9 calls gave 0, appcrc 1151415957, the file is unchanged
E2E 36 tag_state: PASS mounted and byte-equal 400 frames after the load, then the guest saw it leave
E2E 37 state_no_path: PASS lazpy-tag: is in the 302808975 unpacked bytes, 'q7w4.bin' and 'shelf-q7w4' are not
E2E 38 live_devices: PASS captures show 1FBF1F85, status has 3 lenses and the tag, --out gives the tag back (sha 662685896c33)
E2E 39 wireless_pair: PASS host heard 133 and join 133 with missing 0, bad 0; 410 packets, sha dd9d57508235 in both runs
E2E 40 after_wireless: PASS the linked save was refused with no file; after close() a state of 186507 bytes, loaded in a new folder, ran 60 frames (app turn 103 to 163)
```
mac2 printed the same lines. 40's state size is 186507 bytes in mac1 and mac2 and 186557 in the quick run (not in the golden).

## Golden and totals, word for word
```
mac1  E2E golden: wrote tests/data/p16-golden.json (6 entries)
mac1  E2E: 39/40 PASS, 1 SKIP, 0 FAIL
mac2  E2E golden: equal to tests/data/p16-golden.json (6 entries)
mac2  E2E: 39/40 PASS, 1 SKIP, 0 FAIL
p13  E2E golden: equal to tests/data/p13-golden.json (8 entries)
p13  E2E: 31/32 PASS, 1 SKIP, 0 FAIL
```
- The camera_* and nfc_* values equal part one's rehearsal-core golden (runs/p16/e/p16-golden-33to38.json): no difference. New keys: net_packets dd9d575082357842d14a32da36d8b32ed56d3d03cdf0b03a308650ae65f214e8, net_counts {packets 410, host_heard 133, join_heard 133}.
- net_packets = sha256 over, per packet, `<III` (frame, copy, length) and the bytes. net_counts' three fields are my choice (the brief names only the key).
- 40 builds its own link with `Wireless([a, b])` on two Emulators, because a link from `Wireless.open` closes its copies in close() and copy 0 must save after it.

## Reds
- R3 **RED** (`--only 39`, router drops every tenth packet; `R3: dropped 59 of 594 packets`): `E2E 39 wireless_pair: FAIL CheckFailed: want stage 4, 100 or more heard, missing 0, bad 0 - host: stage 4, heard 72, missing 8, bad 0, ...; join: stage 4, heard 72, missing 8, bad 0, ...`
  Planted from outside the worktree by <OUT>/red3.py (it wraps `_net_router.route` in the running process), so no product file was touched.
- R1, R2: done in part one. R1 ran on 33-38 only, so 39 and 40 have NOT been run on the lazpy.4 core (the brief's R1 row asks what 40 does there).

## Gate, on 97e62db, under the Mac lock
- fast, three lists at once (128 files): 525 passed, 7 skipped, 86 deselected; 434 passed, 4 skipped, 72 deselected; 441 passed, 8 skipped, 83 deselected. Total 1400 passed, 19 skipped, 0 failed, all rc=0.
- docs_check: numbers, forbidden, gated, quickstart, steps, links, first-paragraph, images all PASS.
- The emulator runs were made at 296c109; 97e62db adds only the golden file they wrote.

## Skips
- e2e (16 and 13): 18 bp_it, "covered by S1 asm (docs/reviews/p13-s1-report.md)".
- fast (19): 17 Windows only (priority class, Job object x2, spawn path, holder's environment, Windows twin of test_s5, LoadLibrary rules x4, test_live_spawn_win x7), 1 "creation times are read on Windows only", 1 "this process is already nicer than 5".

## Findings
No product fault found.

## Open
- R1 for 39/40 on lazpy.4, if wanted.
- Step 5 (PC). It needs the golden from 97e62db and the four apps in <MAIN>/runs/p16/e/apps.
- For the main loop, docs/map/runners.md: `nice -n 10 /usr/local/bin/python3 tests/p11_e2e.py --phase 16 --core <lazpy.5> --out <dir>` (39/40, 1 SKIP, golden equal).
- docs/storage/in-use.tsv rows (tab-separated):
runs/p16/e2	laz-1600 lane e2: run scripts and logs	2026-12-22	phase 16 closed
.claude/worktrees/p16-e2	laz-1600 lane e2 worktree	2026-12-22	p16-e2 merged
/tmp/libazahar-py-p16-e2-report.md	laz-1600 lane e2 report	2026-12-22	moved to docs/reviews
- The run folders in <OUT> are deleted (569 MB); logs, runs.sh, gate.sh and red3.py are kept. The Mac lock is released.
