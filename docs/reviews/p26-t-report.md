# Lane T report (phase 26, test app)
Worktree .claude/worktrees/p26-t, branch p26-t, HEAD b2d4920b (two commits, not pushed).

## Commits
- f8ef33ef testapp: key view=1 and the bytes of its 14 textures, with host checks
- b2d4920b testapp: view=1 draws 14 texture quads and two depth quads

## Test lines
- host test (compiled as tests/gate-b.sh does): `host_test ok`
- make testapp: rc=0, 0 warnings (runs/p26/t/make.log)
- docs_check.py: all PASS; status_check --strict-handoff: `status_check: OK: 148 status files, 742 ledger rows each claimed once, entry file and page current`

## Faults (runs/p26/t/faults.log)
- view key ignored: RED (`host_test FAIL: view key parses and is listed`, plus 2 more), undone, green.
- extra, ETC1 bit 33 not cleared: RED (4x `host_test FAIL: ETC1 differential colour leaves 0..31`), undone, green.

## Built app
runs/p26/t/testapp.3dsx (and .smdh). The worktree's build/ is a plain folder; build untouched.

## Differences from the brief
- New file source/texfill.h (pure generator and ETC1 rule), beside textures.c/.h, so the host test compiles it with no change to gate-b's command.
- textures_draw also sets TEV stages 1..3 to pass-through: citro2d writes them for its own drawing (libcitro2d.a calls C3D_GetTexEnv 0..5) and they could still be set at the next frame's draw.
- Commit trailer is Claude Sonnet 5.6, the model that did the work, not Opus 5.6 as the launch message said.

## Unproven until lane V (nothing on screen has been seen; no emulator booted)
- the 14 quads draw, at the README places, with the right format each; C3D_TexInit sizes match at run time (else "scene3d init failed");
- memory's first row on top (from reading sw_rasterizer.cpp:558 of the core);
- which depth quad is nearer: z 0.25 at x 280, from Mtx_OrthoTilt/depth map as I remember them, not read;
- the triangle, cube, markers unchanged on screen; no overlap is checked on paper only (quads x 280..384, triangle ends at 270, markers start at y 0..8 and 232..240);
- A8/A4 and other alpha formats are blended with the app's default alpha blend.

## Text for the docs
testapp/README.md has the key, the generator, the 16 places and the nearer quad.

## For the main session
This report file needs its row in docs/storage/in-use.tsv (the worktree and runs/p26 already have rows).
