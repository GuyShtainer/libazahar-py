# p19 lane R-pc report: complete (2026-12-24, Windows PC)
Results in runs/p19/pc/ (not in git): {qr,m2,m3,m3-again,m1}/
Sums: core ffc7e9fd2e4e, host d65d85e6a36f, testapp.3dsx f076f4a2c53f, REAL app 9299f4ec3ad2. 16 logical CPUs, Win 10 19045, Python 3.10.11, no numpy. Power plan Balanced, not changed.

## Verdicts against the plan
| Row | Verdict | Machine |
|---|---|---|
| quiet_run Windows branch | works, after a harness PATH fix | - |
| M2 (testapp-3d) | PASS (saving did not change the run) | not a timing run |
| M3 | FAIL in both scenes (lowest (c) 24.5 and 22.5, limit 60) | quiet |
| M1 | FAIL: REAL file save 4.765 s, limit 2 s; everything else within limits | quiet |

## Ship
state_times, save_effect, picture_cost, scenes, quiet_run: PASS (20:20).

## quiet_run.py, first Windows use (20:21)
First try failed before any sample: WinError 2 (no `powershell` found). Cause: the lane's cenv.sh PATH lacked PowerShell's folder, which a normal Windows PATH has.
Fixed only in the lane's cenv.sh (runs/p19/pc/pc-scripts/cenv.sh and the PC tree; diff runs/p19/pc/cenv-path.patch). No change in tools/.
Rerun with --max-load 0 --max-wait 0 around a 25 s sleep: ran at once, ended loaded ("1.9 is not under 0"), rows had real program names and CPU numbers
(qr/load.tsv). The power column is a constant AC in the Windows code: not a reading. Two everyday programs of the owner ran on the PC (2-20 % of one core).

## M2, testapp-3d (20:22:01-20:22:29) PASS
| against N1 | pictures | log rows | sound | SD | memory blocks |
|---|---|---|---|---|---|
| N2, F, R | same (18) | same (2098) | same (3) | same (2) | same (2087) |
| back() vs F at 1200 | same (6) | same (1498) | - | same (2) | - |
136404992 bytes in 11 regions. k=0 in all four saves; bytes file 221393, 221571; raw 221433, 221612. Sound is all zero in this scene, so it says nothing.
Run without `python -I` (the plan writes -I; same tree). No JSON "quiet" field (load None on Windows): not a timing run.

## M3, frames a second over 600 frames, lowest / median of 5; costs in ms
| run | scene | (a) run(600) | (b) run(1) | (c) +screens | b-a | c-b | same end |
|---|---|---|---|---|---|---|---|
| m3-again, quiet (the result) | testapp-3d | 1753.3 / 1911.6 | 1438.8 / 1636.7 | 24.5 / 24.6 | 0.088 | 40.11 | yes |
| m3-again, quiet (the result) | REAL | 250.9 / 251.6 | 234.9 / 239.1 | 22.5 / 22.6 | 0.207 | 40.15 | yes |
| m3, loaded | testapp-3d | 2051.7 / 2252.6 | 1539.1 / 1685.5 | 24.7 / 24.8 | 0.149 | 39.75 | yes |
| m3, loaded | REAL | 251.1 / 253.6 | 235.6 / 240.7 | 22.3 / 22.5 | 0.212 | 40.23 | yes |
State bytes: testapp-3d 221664, REAL 12557149. Start frames 300 and 1849.
Times: m3 20:23:36-20:29:45, loaded because another emulator appeared near its end (not ours; left alone). Repeated once: job.sh waited for it, 20:37:44-20:43:52, quiet.
Other CPU % (mean, lowest, highest): m3 quiet run 2.3, 1.6, 8.1; loaded run 2.5, 1.6, 7.8; m1 2.5, 2.1, 3.0 (limit 10).

**Finding for phase 20:** a picture costs about 40 ms here in both scenes (Mac rehearsal, loaded, with numpy: 0.9 and 1.8 ms). Checked on the PC: it is not the
failed `import numpy` (0.36 ms) and not the byte copy (0.012 ms). By the same size for both scenes and the cheap run(1), it sits in the raw shot request on Windows
[inferred; not located]. The plan's "else" (video takes every second frame) would still not reach 60: 40 ms per two frames is about 48 game frames a second (arithmetic).
Worth its own item before phase 20 picks a default.

## M1, seconds: median / lowest / highest (round 1); 10 of 10 rounds; quiet; 20:44:01-20:47:46
| call | testapp-3d | REAL |
|---|---|---|
| raw save | 0.472 / 0.437 / 0.508 (0.477) | 0.605 / 0.582 / 0.628 (0.610) |
| file save | 0.494 / 0.468 / 0.610 (0.480) | **4.765** / 2.041 / 6.279 (2.041) |
| raw load | 1.131 / 1.054 / 1.313 (1.125) | 1.311 / 1.221 / 1.483 (1.302) |
| file load | 1.137 / 1.105 / 1.341 (1.134) | 4.789 / 3.587 / 5.284 (4.612) |
| run(60) after | 0.056 / 0.051 / 0.059 (0.058) | 0.422 / 0.418 / 0.439 (0.433) |
| bytes raw | 220528-222097 | 12549970-12569825 |
| bytes file | 220645-222024 | 12545638-12570392 |
| k | 0 | 0 |
| file/raw save | 1.05 | 7.88 |
| boot to start | 1.1 s | 7.8 s |
REAL booted first time on the PC and started at frame 1849 (ready at 1669, as on the Mac, plus settle 180), so no fallback was needed.
By the plan's rules: rewind spacing 1800 frames (the script's figure from the file save); file/raw above 1.25, so 21's plan chooses the state kind again (raw save is 0.6 s, within the limit).
Where the time goes (host.log, REAL): sd_ms 1201-5421 in file saves and 2200-3937 in file loads; serialize_ms 577-617, drain_ms 582-638. testapp-3d sd_ms: 4-46 save, 5-239 load.
So the SD card part of the state file is the cost. Why it is that slow on this PC (antivirus, disk) is not checked; "quiet" measures CPU only.

## Not checked
tone and REAL under M2 (Mac only, by the plan). The cause of the 40 ms and of the slow SD part. M3 with numpy on the PC. M6 (not repeated).

## Left as it is
PC lock released; no work folders left in the tree; no program of ours running job. The PC tree D:/lazpy/p8/p19 is left for the main session (holds a copy of the game file and save).
The collect step also brought runs/p19/pc/m6/ (lane W's PC run, from the tree). Chain script and its output: runs/p19/pc/chain.sh, chain.out. No commit, no tracked file changed by this lane.
