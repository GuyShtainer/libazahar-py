# p13-e part 2 report (run p13-e2)
Lane p13-e, branch p13-e. Verdict GREEN. Commits (trailer Claude Sonnet 5.5): af538ec + 74bb7d3 (check 28 skips the ps idle line on Windows, says so), then the docs/scripts commit (tip SHA in the reply).
## Gate lines
- PC `--phase 13` (D2 host DLL a1ae4429 copied to D:\lazpy\live\host\a1ae4429\, sha256 checked; B core build-dev-r4 3afb2cfd): `E2E: 27/28 PASS, 1 SKIP, 0 FAIL`, `E2E golden: equal to tests\data\p13-golden.json (8 entries)` (the Mac golden: same gyro sha 0db90183657f94cd). Check 20 `600 frames after removal / load / reset in [0.2, 0.2, 0.2] s wall`; check 25 `59 motion rows byte-identical in 3 runs`; 18 SKIP; 26 546.25/frame; 28 PASS with the idle line skipped (reason printed).
- 2b (PC, 3 interleaved, lazpy.3 r3 = D:\lazpy\p9\908\build-dev-r3\azahar_lazpy_dev.dll sha 07eb8987...): `median frame time lazpy.4 0.266 ms vs lazpy.3 0.264 ms, ratio 1.0070 (limit 1.02)`; wall ratio 1.0108. PASS.
- 5 cost: `16 bps 0.263 ms vs 0 bps 0.260 ms, ratio 1.0082 (limit 1.05)` PASS.
- 11: 2 copies, 3000 frames each, 16 bps + 4 watches, churn every 100 frames: `growth 0.0 MB (limit 50)` both copies, lists [16,4]. PASS. Caveat: Stats.peak_rss is a high-water mark (the host's Vulkan buffers put it at 1.09 GB at boot), so it can only show growth beyond that; same metric as the phase 11 reset limit.
- Watch cost (Mac lock, runs/p13/e/watchcost.log, load1 67-90, 3 interleaved x 600 frames): exact on: C2b hot set 1.05, S2-like set 1.01; exact off: C2b 1.33, S2-like 1.24. Runs swing 0.62-1.94 s for the same job, so noise-bound. S2's ~11x came from its spike app hammering 4 pages (34.65 M hits/1000 frames); the test app does not reproduce it. USING 12d now quotes both (11x as the worst case).
- `python3 -I tools/docs_check.py`: PASS numbers, forbidden, gated, quickstart, steps, links, first-paragraph, images. `python3 -I tools/map_check.py`: `OK: 133 files read, 27 top-level entries and 30 scripts covered` (in the worktree after making its empty status folders; MAIN's own map_check currently fails: `top-level live-remote-out is not named`, not ours). Fast suite: `1048 passed, 18 skipped, 192 deselected in 460.48s` (load ~83).
## Findings
- PC needs core/options-lazpy.txt and host/options-default.txt next to the repo root; the B core's folder has none. Without options-lazpy.txt both cores (r3 and r4) fail phase 12 checks 5-10 by flaky values (async fs/deterministic options missing); with it phase 12 is 10/10 on both cores, twice each. The PC ship dir must carry both.
- Check 28's ps idle line is Mac-only; adapted in 4 lines (sys.platform == "win32" skips it and says so).
- Golden equal across Mac and PC with the same ELF.
- USING edits: 12d cost bullet, 12c mic (546.25 on lazpy.4, 87 on lazpy.3), 6b gyro repeatable on lazpy.4 with exact_inputs (check 25). The 6b state paragraph (offset 14822554) already matches check 24. examples/: nothing added, open choice for Guy.
- The lazpy.3 r3 DLL in step 2b is the phase 9 build (908) as the B record names no other r3 path.
## Folders
MAIN/runs/p13/e/pc/ (S/ ship dir with t7.py, scripts, copies of tests, logs e2e1-5.log, t7a/t7b.log), runs/p13/e/watchcost/ + .log, pytest2.log. PC: D:\lazpy\p8\p13-e\ (shipped repo, tmp), D:\lazpy\p8\p13-e-peek\, D:\lazpy\p13\e\ (pc/run, p12-build-dev-r3, p12-build-dev-r4, t7-*), D:\lazpy\live\host\a1ae4429\libazhost.dll. PC lock taken and released per job (owner p13-e).
## Unproven
Emulator only. IT-block breakpoints (S1 asm). Test app is idle (0.26 ms/frame), so the 2 % line is a coarse proof. Watch cost on a page-hammering app only from S2.
