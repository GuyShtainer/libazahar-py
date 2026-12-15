# p12-s2 report: right eye (laz-1113)

Worktree .claude/worktrees/p12-s2, branch p12-s2, one commit 7da4f19 (hack: host/frame.c LAZ_FULL_FRAME=1 writes
`<prefix>_full.png`; host/input.c LAZ_TH_W/H/X0/Y0 override the touch pointer mapping; storage rows). Main HEAD 9e417be.
Core: build-core/azahar_lazpy_libretro.dylib (our core). Test app: MAIN/build/testapp.3dsx. Run output, scripts and
numbers: MAIN/runs/p12/s2/ (SD images deleted).

## VERDICT: SHIP (the drop rule does not fire)
- Rule 3 (right rect shows the right-eye colour): passes in 2D and 3d, factor_3d 0 and 100. `stereo_check right` ok.
- Rule 4 (2D exactness): passes. Left rect and bottom: 0 differing pixels against the factor-1 non-stereo shots.
  Right rect (colour aside): 95 differing pixels, all in x 184..214, y 118..122, the frame counter, which the app
  draws on the left top only (testapp/source/main.c:263; the right eye gets background + markers, :256-258).
  Everything else in the right rect is identical to the factor-1 top. This is the app, not the core.
- Rule 5 (touch): predicted stale position confirmed, touch stays refused (B1 holds).
- Cost never drops the item; numbers below go to USING.

## Measures
1. Frame size: `[info] frame size 800x960` (stereo, factor 2, side-by-side-full); factor 1 non-stereo: 400x480.
2. Rects, from the full-frame PNG and corner markers (identical in all four stereo runs): content fills only rows
   240..719; rows 0..239 and 720..959 are black. left-top (0,240,400,240), right-top (400,240,400,240), bottom
   (40,480,320,240), and a second bottom copy (440,480,320,240). Matches the plan's prediction exactly.
   Current crop (`azh_crop_rects`) would give top (0,0,800,480) and bottom (80,480,640,480) = wrong, as expected (L1 work).
3. Right-eye colour (0x203060) present: 2D scene right rect 95744 px bg + 4 markers x 64 px, both factor_3d values;
   3D scene right rect 96000 px all 0x203060 (the app only clears it). `stereo_check` left/right: ok in all four.
4. 2D equality: see verdict. Bottom copies (both) = factor-1 bottom, 0 px differ. 3D (not a rule): bottom 0 px differ
   vs factor-1 3D; left eye 91 of 96000 px differ from the factor-1 3D top (decimated 2x render, as the plan expects).
   factor_3d 0 and 100 gave identical colour histograms; no visible effect on this scene.
5. Touch, hacked mapping (LAZ_TH_W=800 H=960 X0=40 Y0=480, y=100, press/release per point, guest tx read 8 frames
   after each press): x=0 -> tx 0; x=139 -> 139; x=140 -> 139 (stale, td=1); x=200 -> 139 (stale); x=319 -> 139
   (stale). Exactly B1: guest sees a pressed touch at the last position. Other (W,H,Y0) combos tried (400/800 x
   480/960 x 240/480) gave either the same cutoff (800x480, 800x960) or 0 / wrong y; unhacked mapping gives
   tx 40 ty 200 then release (wrong place). Step 5 holds the rule: touch stays refused.
6. Cost, 3D scene, 600 frames, 6 shots (readback + PNG), ABABAB under one lock. A = factor 1 non-stereo, B =
   factor 2 stereo (factor_3d 100). wall_ms_mean per frame; load = 1-min load at start of the batch (47.9 to 49.9,
   other work on the Mac):
   A: 1.86, 2.61, 2.26 (mean 2.24 ms). B: 2.67, 2.31, 2.51 (mean 2.50 ms, about +12%, inside the noise).
   Max RSS per instance (/usr/bin/time -l, includes the whole host): A 548, 796, 806 MB; B 568, 617, 834 MB.
   RSS varied by 250 MB between identical runs; no reliable factor-2 premium is measurable here. Single-shot runs
   (300 frames, load 71-90): b3d 12.4 ms/frame at factor 1 vs s3d 4.6-6.1 ms at factor 2: boot and load noise
   dominate; do not quote. For USING: about +10% frame time and no measurable RSS change at factor 2 on this scene
   under load 48; state the noise.

## Contradictions with the plan
- None on anchors. Detail the plan does not state: the 800x960 frame is padded with 240 black rows above and below
  (content rows 240..719), and the bottom screen appears twice (x 40..359 and 440..759); L1's crop must use the
  measured rects, and the batch shots' top/bottom PNG must not use the current crop (gives 800x480 / 640x480).
- plan line ~228 "right rect (colour aside) equal to factor-1 shots": true except the app's frame counter, which is
  drawn on the left top only (testapp/source/main.c:263). Either the L3 test excludes that box or the app draws the
  counter in the right eye too.
