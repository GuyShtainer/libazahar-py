# p19 lane W (M6: code writes), 2026-12-24 20:08

Commit: 51d3a89a on p19-w, one file: tests/p19_codewrite.py.
Run (from the worktree, LAZ_HOST = published host): python3 -I tests/p19_codewrite.py --core <core> --out <dir> --app <MAIN>/build/testapp.3dsx --elf <MAIN>/build/testapp.elf [--plant same]
--app/--elf default to <repo>/build/, so on a tree that has the apps there the plan's command works as written.

## Answer (Mac, ARM64)
A written instruction reads back at once but is NOT used; adding and removing a breakpoint on another function makes it used. Verdict PASS by the plan's rule.
Address checked: arm-none-eabi-objdump of testapp.elf shows 101a58: e2833001 add r3, r3, #1 inside bp_core1 (0x101a50).

## Planted fault (--plant same), exit 1
answer: no effect
FAIL
(all five blocks "old", difference-x = 1)

## Same command without it, exit 0
answer: only after a breakpoint was added and removed
PASS

## Raw rows (real run)
```
site bp_core1+8 = 0x00101A58; writes [{'app_frame': 305, 'wrote': '0xE2833064', 'read_back': '0xE2833064'}, {'app_frame': 425, 'wrote': '0xE2833001', 'read_back': '0xE2833001'}]
baseline: old (word 0xE2833001)
  f=251 calls=25 value=3275 difference=251 difference-x=1
  f=261 calls=26 value=3536 difference=261 difference-x=1
  f=271 calls=27 value=3807 difference=271 difference-x=1
  f=281 calls=28 value=4088 difference=281 difference-x=1
  f=291 calls=29 value=4379 difference=291 difference-x=1
  f=301 calls=30 value=4680 difference=301 difference-x=1
step1_write_new: old (word 0xE2833064)
  f=311 calls=31 value=4991 difference=311 difference-x=1
  f=321 calls=32 value=5312 difference=321 difference-x=1
  f=331 calls=33 value=5643 difference=331 difference-x=1
  f=341 calls=34 value=5984 difference=341 difference-x=1
  f=351 calls=35 value=6335 difference=351 difference-x=1
  f=361 calls=36 value=6696 difference=361 difference-x=1
step2_breakpoint: new (word 0xE2833064)
  f=371 calls=37 value=7166 difference=470 difference-x=100
  f=381 calls=38 value=7646 difference=480 difference-x=100
  f=391 calls=39 value=8136 difference=490 difference-x=100
  f=401 calls=40 value=8636 difference=500 difference-x=100
  f=411 calls=41 value=9146 difference=510 difference-x=100
  f=421 calls=42 value=9666 difference=520 difference-x=100
step3a_write_old: new (word 0xE2833001)
  f=431 calls=43 value=10196 difference=530 difference-x=100
  f=441 calls=44 value=10736 difference=540 difference-x=100
  f=451 calls=45 value=11286 difference=550 difference-x=100
  f=461 calls=46 value=11846 difference=560 difference-x=100
  f=471 calls=47 value=12416 difference=570 difference-x=100
  f=481 calls=48 value=12996 difference=580 difference-x=100
step3b_breakpoint: old (word 0xE2833001)
  f=491 calls=49 value=13487 difference=491 difference-x=1
  f=501 calls=50 value=13988 difference=501 difference-x=1
  f=511 calls=51 value=14499 difference=511 difference-x=1
  f=521 calls=52 value=15020 difference=521 difference-x=1
  f=531 calls=53 value=15551 difference=531 difference-x=1
  f=541 calls=54 value=16092 difference=541 difference-x=1
answer: only after a breakpoint was added and removed
PASS
```

## Files
MAIN/runs/p19/mac/m6/: codewrite.json, run.txt, app-log.txt, host.log; plant.txt and plant/codewrite.json. Work and seed folders deleted by the script.
sha256: core 0451569ebd73, host 20596f0bf419, app f076f4a2c53f, elf 410f4b437e8d.

## Unproven / open
- Windows (x64) not run: R-pc does it. The roadmap rule (detour) needs both machines.
- Add and remove each clear the caches (patch 0020), so the run does not tell which of the two did it.
- Only core 1's function and only the JIT; the interpreter and a never-translated function were not tried.
- Mac load was about 35 (warning from the host); nothing here is timed.
- docs/storage/in-use.tsv: rows for runs/p19/mac/m6 and this report are the main loop's (plan section 6); not edited.
