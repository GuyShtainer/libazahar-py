# Lane C1 report (p13 core patches 0016-0019, 0021)

Commits on branch p13-c1: 0a0912a (patches, host HOME bit, pins, gate script), 504b85f (gate fixes, e2e mic slope for lazpy.4).

## Gate lines
- Fresh tree (runs/p13/c1/fresh): patches 0000-0019 apply with --fuzz 0, no failures; the 7 touched files equal the dev tree.
- Dev build incremental ok; core reads 2126.2-lazpy.4; test-host 308277 checks 0 failed; test-savedrain 0 failed.
- C1 home1: PASS presses 150,218 -> home_rejected [151, 219]
- C1 home2: PASS presses 150,216 -> suspend [150, 216] restore [150, 216], frames 281 -> 341
- C1 home_off: PASS refused for home=1 and home=2: azh_run: input record 0: buttons has a bit outside the mask 0xCFFF
- C1 gyro: PASS 28 rows, one value (gx,gy,gz)=(287,574,-431)
- C1 touch: PASS touch (200, 100) -> [(40, 200)]; touch (250, 60) -> [(140, 120)]
- C1: 5/5 PASS
- E2E 1 title_info PASS; E2E 9 right eye PASS; E2E 10 mic PASS 158.01 samples/frame (offset), 225.48 (non-zero count), 29 rows equal in two runs
- Fast suite: 937 passed, 22 skipped, 181 deselected, 0 failed.

## Planted faults
- (a) HOME gate reverted to registered-only: RED (home1, home2 fail).
- (b) Home Menu round trip left in Prepare: RED only through the host.log assertion I added ("Home Menu failed to launch" must not appear); without it SURVIVED (log and APT state look the same).
- (c) mic read back to 128: RED, e2e 10 "write offset grows 87.00 samples/frame, want 150.0-166.0".
- (d) touch width/2 subtraction removed: RED (no touched rows).
- gyro stretch kept: RED (22 distinct values in 28 rows).
- (e) LAZPY_REV=3 with suffix .4: RED (build-core.sh check line fails with "patch 0005's version suffix is not -lazpy.3"); run as the grep line only, not a full build-core run.

## Anchors corrected
- p11_e2e.py --only takes check numbers (1,9,10), not names. Check 8 skipped (it rewrites tests/data/p12-golden.json).
- Touch y under the present host mapping is doubled (400x480 basis): ty 100 reads 200, ty 60 reads 120.

## What C2a must know
- Dev tree is a plain tree, not its own git (git -C walks up to MAIN); I kept backups in runs/p13/c1/orig and good.
- 0021 is an edit of 0005-lazpy-version.patch (not a new file); PIN, PIN-nokeys, pins.h, test_version.c, README updated to lazpy.4. 0000's header comment still says lazpy.3.
- citra_lazpy_home is NOT in core/options-lazpy.txt (a lazpy.3 core would refuse an unknown key; core default is off).
- Host HOME is record button bit 0x1000 (libretro id 14), accepted only after the option is set to on (azh_opts_set calls azh__input_set_home). Python still masks 0xCFFF and refuses stereo touch: lane P. The gate script monkeypatches both.
- Host touch mapping is still the 400x480 basis; lane H must do the 800x960 mapping.
- Mic: measured 158.01 samples/frame offset (225.48 non-zero count), NOT the plan's 545 +- 3. p11_e2e uses ranges by core version (lazpy.3 keeps 86-88). Cause not found; possibly the host feed delivers only what is due per retro_run (host/mic.c azh__mic_due). Needs a look before exit line 8 is claimed.
- NOTICES.md per-patch sha256 needs regenerating at release.
- Power button gating is by code reading only. home_off is proven at host level only.

## Unproven
PC build (step B), real hardware, exit line 7 (600 frames x3 runs under load > 40 gyro determinism), power button, exit line 8's 545.

## Cleanup
Dev tree source reverted to original (7 files cmp identical to orig/), touched, rebuilt once; dylib has no citra_lazpy_home string. Mac lock released. Worktree untracked `dl` symlink not committed.

## Correction (main loop, 2026-12-16 01:20)
The mic numbers above (158.01, 225.48) are wrong: the app's mic ring wrapped. Over frames 60-170 the guest gets 546.25 samples/frame (docs/reviews/p13-mic-report.md); tests/p11_e2e.py now reads that window, lazpy.4 range 542-548.
