# p13-e part 1 report (run p13-e1)
Lane p13-e, branch p13-e, base 4a41df4. Verdict GREEN, part 1 done, part 2 not started.
## Commits (trailer Claude Sonnet 5.5)
- 79dfa3d e2e --phase 13, tests/p13_e2e_checks.py (checks 11-28), SKIP counted apart, golden write/compare
- (next) check 24 reads RAM through the domains list
- tip: tests/p13-golden.json + test_p12_e2e_cli.py follows phase 13 and --only ranges (see tip SHA in the reply)
## Gate lines (Mac, lazpy.4 core, load1 ~40-47)
- `E2E: 27/28 PASS, 1 SKIP, 0 FAIL` (runs/p13/e/mac.log; first run wrote tests/data/p13-golden.json, 8 entries)
- second --phase 13 run: `E2E golden: equal to tests/data/p13-golden.json (8 entries)`, `E2E: 27/28 PASS, 1 SKIP, 0 FAIL` (mac2.log)
- `--phase 12`: `E2E: 10/10 PASS` (mac12.log; p12-golden.json rewrite is byte-identical, git clean)
- fast pytest: first `2 failed, 1044 passed, 19 skipped, 192 deselected in 500.39s`; both failures were test_p12_e2e_cli.py (phase 13 was "invalid"); fixed, file now `23 passed`. Full fast suite not re-run after the fix.
## Check lines (good core)
11 gaps [1,1]; 12 suspend/restore x2, +60, refusal text; 13 tid 1; 14 ARM 0x1019e0, BL leaf 0x101938 lr 0x101947, T16 0x10193c, 3 runs equal; 15 thread_switch after 4 steps, tid 1->0; 16 pc 0x1019d4 r0=120; 17 pc 0x101940 r0=120; 18 SKIP; 19 core 1 tid 4 pc 0x101a50; 20 600 frames in 0.5-0.9 s x3; 21 r3=[0,1,1,3,3]; 22 pc 0x101cc4 str; 23 pc 0x101c98 ldr; 24 1 byte at 14822554; 25 59 rows, sha 0db90183657f94cd, load 39 x3; 26 546.25/frame; 27 {0:0,139:139,140:140,200:200,319:319}; 28 idle 0.00 s CPU ratio 0.0000 (load 42), watch stop exact, home step logged home_rejected=1, protocol 5 regs gets restart text.
## RED run (lazpy.3 backup, --only 11-28; runs/p13/e/red.log): `E2E: 0/18 PASS, 1 SKIP, 17 FAIL`
11,12 NeedsLazpyCore (citra_lazpy_home refused at boot; they fail at the option, not by value); 13-17,19-21 NeedsLazpyCore azh_break; 22-24 NeedsLazpyCore exact_watch; 25 motion logs differ (3 different shas); 26 87.00/frame; 27 {0:0,139:139,140:139,200:139,319:139}; 28 live start exit 13; 18 SKIP. The lazpy.3 core was accepted by the host with no LAZ_ANY_CORE.
Planted RED: LAZ_E2E_PLANT_STATE=1 (allowance 0) -> check 24 FAIL "differing offsets [14822554] (n=1, allowed 0)" on the good core.
## Notes / anchors
- 18 is SKIP, never PASS; summary prints `PASS, SKIP, FAIL` apart only when a SKIP exists; phase 12 line unchanged.
- Check 28: first real-session run in this check; used its own LAZ_LIVE_DIR (runs/p13/e/mac/live), no `live clean`. Idle CPU needs `ps` (Mac only; the PC part must adapt or skip).
- Check 24 needs the zstd CLI (found by PATH or /opt/homebrew/bin) and uses C2b's HOT_BASE/COLD_BASE addresses (this test app build).
- Check 28 and 22/23: watch `value` not asserted (printed). --watchpoint/--home/--exact-watch CLI flags were NOT live-tested here (check 28 uses the live verbs, check 22/23 the Python API).
- Golden holds addresses of this app build; the PC compare needs the same ELF.
- --only now accepts ranges (11-28).
## Unproven
Emulator only. IT-block breakpoints (S1 asm only). x64 removal hang guard (PC, part 2). No timing gate.
## runs/ made
MAIN/runs/p13/e/: dev/, plant/, red/, mac/, mac2/, mac12/, *.log, *.exit, gate.sh. Mac lock released. No PC folders.
