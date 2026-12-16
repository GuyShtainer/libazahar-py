# PC py route redeploy to phase 13 dev core (2026-12-16 ~21:10)
Verdict: DONE. STAMP.py now = C:\lazpy\deploy-py-c543b6abc2; native stanza untouched.
- Backup: C:\lazpy\STAMP.before-p13dev.json (sha256 8200FECF1C30...64B0); STAMP.before-py.json kept.
- Source: new clone D:\lazpy\src\lazpy-p13 from `git bundle` of LAZ main (uploaded D:\lazpy\dl\laz-main.bundle; no push), checked out 1ca034d (main is now f4c1cf6, docs-only after it; fingerprint paths identical). BASE=1ca034d -> port.patch empty (main builds Windows natively). Old clone lazpy-win untouched.
- Host: built in the clone with plain MSYS2 mingw64 gcc (`make build/libazhost.dll`, vendor/ copied from lazpy-win): sha256 920d100f...c1281.
- Core: D:\lazpy\p13\tree\build-dev-r4\azahar_lazpy_dev.dll copied as D:\lazpy\dl\p13dev-core\azahar_lazpy_libretro.dll, sha 3afb2cfd44180c55d88594c3f7abd5559a0f52f4a43c5e4b90a97322d7bbf7ed. PC tree has no build.inputs; its 21 patch shas equal the Mac build.inputs patch lines, so INPUTS = Mac LAZ/build-core/build.inputs (tarball/pin/patch/drop lines).
- Command: BASE=1ca034d CLONE='D:\lazpy\src\lazpy-p13' CORE_FROM='D:\lazpy\dl\p13dev-core' INPUTS=<LAZ>/build-core/build.inputs python3 tools/pc/deploy_py.py (DRY=1 first, then real; folder reused).
- lazfp Mac = PC = 5d5733ae82f2 (dry and real).
- Pre-stamp check on PC (LAZ_ROOT=new folder, smoke.py direct): host loaded dev core, PASS 300 frames.
- stamp_mismatch(py view) from the Mac (lazpy-py function, real PC STAMP): [] . native view still lists the old mac-only/pc-only pin and patches 0005, 0016-0020 (expected, other route, not touched).
- Smoke through the live route: EMU_HOST=pc tools/pc/lane-pc --owner pcpy --tree <dir with smoke.py+testapp.3dsx (v1.4.0 fixture)> --id p13dev-smoke -- smoke.py ... 300
  -> "copy 0: frames=300 stopped_by=frames sizes=[(400, 240), (320, 240)] A-seen=True PASS" / "smoke: PASS"
  -> GATE lane-pc PC PASS: host=pcn:90ad755e08 fp=5d5733ae wall=7s
- Lock D:/lazpy/p8/pc.lock taken (owner pcpy) and released; free RAM ~9.9 GB; no leftover python/azhost from us.
- Tool change (working tree, uncommitted): tools/pc/mkpyroot.py now copies build/libazhost.dll when present (main's Makefile output), else the old build/win64/libazhost.dll (+4 lines). deploy_py.py/lazfp.py unchanged. mkpyroot.py is a staged file, so the next deploy-py folder id changes for the same inputs (as noted 12-10).
- Left on PC (not removed): D:\lazpy\dl\{laz-main.bundle,pcpy-lock.py,pcpy-build13.sh,p13dev-core\(core copy, testapp, smoke.py, pre.ps1)}, D:\lazpy\src\lazpy-p13, old deploy-py-0bc0268abc.
