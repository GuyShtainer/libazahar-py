# p27 lane N: licence lines of the core patches

Verdict: PASS (0 gaps). One inaccurate notice line, one brief question with nothing to judge. Nothing repaired.

Script: runs/p27/licence-sweep.py (as in the brief; git-ignored)
Ref: p25 = 38e936fd (the planner ran 80c8fe32; the commits between change docs/README/STATUS only, no patch).

## Gate lines
`python3 -I runs/p27/licence-sweep.py p25` -> rc=0: "36 patches, 23 files made, 65 changed, 0 gaps"
`... p25 --plant` -> rc=1: "0020 src/citra_libretro/lazpy_debug.h: no 'Copyright 20xx libazahar-py'" (36 patches, 23 made, 65 changed, 1 gaps)

## Read of patches 0026-0040 (added comment lines)
- Doubtful: core/patches/0026-lazpy-base.patch, in src/core/hle/service/apt/applet_manager.h:
  "// Modified by libazahar-py, 2026: patch 0040 (sleep messages)."
  Patch 0040 does not change applet_manager.h (its files: lazpy/sleep_rule.h, lazpy/sleep.cpp, apt.cpp, applet_manager.cpp);
  only 0026 does. The other notice in that file (patch 0026) is right. No licence gap; a fix would change the 0026 patch sum.
- Every other patch number named in a 0026-0040 notice is a patch that does change that file (checked by script).
  The notices for later patches are added by 0026 itself, as its header says.
- New files: each has Copyright 2026 libazahar-py, GPLv2 or later, and a dated "Modified by ... new file" line.
- No "clean room" and no "rip" in patches 0026-0040.
- Texture decoder: patch 0030 holds no decoder (it lists textures and reads physical memory; no "decod" in it), and
  python/ at p25 has only format names (_controls.py:34). So there is no source statement to check there.
  Plan phase-27.md:121 asks it of the decoder of item 26: check it when that decoder exists.
- Known stale "-lazpy.3" in 0000: left as the brief says.

## For main
/tmp/libazahar-py-p27-n-report.md needs its storage row (docs/storage/in-use.tsv; lane is read-only there).
runs/p27 already has one. Main reruns step 2 on the commit the release core is built from.
