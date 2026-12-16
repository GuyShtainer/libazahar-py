# p13-m34 report (M3 PC py redeploy + M4 live installs), 2026-12-17 00:50-01:05

Verdict: M3 DONE, M4 PC DONE, M4 Mac: no install exists on the Mac, smoke-only (see open items). Base main 7d210438a0 (main HEAD moved to 06a6c1a by docs-only commits; no python/host/core/testapp/tools/win/Makefile change in between).

## Shas
- Clone: D:\lazpy\src\lazpy-p13f at 7d210438a08b2f0f682fe9fcdb5c82a37aab45b2 (git bundle over ssh, D:\lazpy\dl\laz-p13f.bundle; no push; vendor copied from lazpy-win).
- Host DLL (plain MSYS2 gcc, make build/libazhost.dll): fd283b9f7b357b1c34d19962ca50d9bc0987df7894ea00728cc8feeb5ab627a5
- Core DLL (F3 r5, 2126.2-lazpy.4): 42cde0de237b37ea2d0362e214589933f7db14a8d2e96c23260a2d9d6d0750e8 (checked equal to D:\lazpy\p13f\tree\build-dev-r5\azahar_lazpy_dev.dll), copy D:\lazpy\dl\p13f-core\azahar_lazpy_libretro.dll
- Deploy dir: C:\lazpy\deploy-py-cd85362898 (head 7d21043, lazfp fp a9659391e448). DRY run first gave the same folder id.
- Staged live code folder: D:\lazpy\live\code\7d210438a0 (staged from a throwaway shared clone at 7d210438a0, removed; test app = MAIN/build/testapp.3dsx built 00:00, testapp/ unchanged since 08d3e3c 23:08). Has core/options-lazpy.txt and host/options-default.txt.
- Live host folder (new): D:\lazpy\live\host\fd283b9f\libazhost.dll (named by DLL sha8; old host folders untouched).
- Mac: build/libazhost.dylib df15c96f9080..., build-core/azahar_lazpy_libretro.dylib 7edec3b9ceb1...

## Gate lines (word for word)
- deploy_py DRY: "deploy_py.py: C:\lazpy\deploy-py-cd85362898 head 7d21043 fp a9659391e448" / "deploy_py.py: lazfp mac=a9659391e448 pc=a9659391e448 EQUAL"
- deploy_py real: "... (existed)" / "EQUAL" / "deploy_py.py: STAMP.py.root = C:\lazpy\deploy-py-cd85362898"
- stamp_mismatch py: []   (native view: pin + patches 0000, 0005, 0012-0020 + drift python/libazahar/_abi.py, the other route, expected, not touched)
- smoke: "copy 0: frames=300 stopped_by=frames sizes=[(400, 240), (320, 240)] A-seen=True PASS" / "smoke: PASS"
- "GATE lane-pc PC PASS: host=pcn:d0a9f1d440 fp=a9659391 wall=6s"
- "stage: ok sha=7d210438a0 host=fd283b9f core=42cde0de"
- PC live smoke: live start p13m34 -> ok, protocol 6, core 2126.2-lazpy.4, exact true; live stop -> ok reason=stopped exit_code 0. live.env.json now: code ...\code\7d210438a0, host fd283b9f, core D:\lazpy\dl\p13f-core\azahar_lazpy_libretro.dll.
- Mac smoke (scratch LAZ_LIVE_DIR runs/p13/m34/maclive, under Mac lock): live start m34mac -> ok, protocol 6, core 2126.2-lazpy.4; live stop -> reason=stopped. Scratch dir deleted.

## Backup and leftovers
- STAMP backup: C:\lazpy\STAMP.before-p13f.json (sha256 90AD755E083D..., = the STAMP before this lane; older ones kept).
- Left on PC: D:\lazpy\src\lazpy-p13f 36.7 MB; D:\lazpy\dl\p13f-core 81.9 MB; D:\lazpy\dl\laz-p13f.bundle 5.3 MB; D:\lazpy\live\host\fd283b9f 2.4 MB; D:\lazpy\live\code\7d210438a0 0.9 MB; C:\lazpy\deploy-py-cd85362898 85.3 MB. Total ~212 MB. Removed: smoke session D:\lazpy\live\sessions\p13m34 (+ .claim), upload dirs D:\lazpy\p8\p13-m34-s1, -s5, -tmp. Install's prune kept all 8 older code folders (every one is named by a session).
- PC lock D:/lazpy/p8/pc.lock taken (owner p13-m34) for the build, the deploy and the install, released each time; free at the end. No python/azhost of ours left. Free RAM ~9.2 GB.
- Mac: runs/p13/m34/ (logs, smoke/, into/, s1, s5 scripts) kept small; not added to docs/storage/in-use.tsv (no tracked file changes in this lane): the main loop should add the row or delete the folder.

## SR.md entry (appended, uncommitted, /Users/<user>/VSCodeProjects/3ds-toolkit/docs/pc-worker/lanes/SR.md)
"- 2026-12-17 00:5x (libazahar-py, lane p13-m34, M3 of the phase 13 plan): STAMP.py -> C:\lazpy\deploy-py-cd85362898, built from a new clone D:\lazpy\src\lazpy-p13f at libazahar-py 7d210438a0 (git bundle over ssh, no push; BASE=7d210438a0 so port.patch is empty; libazhost.dll by plain MSYS2 gcc, fd283b9f...) and the F3 r5 dev core ... (42cde0de..., copied to D:\lazpy\dl\p13f-core) with the Mac build-core/build.inputs (rebuilt 12-17 00:06) as INPUTS. lazfp Mac = PC a9659391e448; stamp_mismatch empty for py (...); lane-pc smoke PASS (host pcn:d0a9f1d440). Backup C:\lazpy\STAMP.before-p13f.json (previous py stanza: deploy-py-c543b6abc2 ...). Why: the Mac build-core was rebuilt at 00:06 ..., which broke py STAMP match for 3DS-MCP's PC pyjobs (exit 75) until this redeploy."

## Open items
1. Mac "live install": runners.md has no "live install" Mac lines and stage_live.py is PC-only; the Mac runs live from the repo (build/libazhost.dylib + build-core core). I did a smoke on a scratch dir only, installed nothing (stop rule: path differs from the brief). If a Mac staged install is wanted, it needs a definition.
2. Tell 3DS-MCP (py STAMP now matches the 12-17 00:06 core; pyjobs exit 75 should clear) and the live-install requesters (code switched to 7d210438a0, protocol 6; 3DP had no live sessions).
3. An orphan `maclock wait` from my first (killed) Mac script took the Mac lock at 00:56:36 as p13-m34 and held it until I released it at ~01:02; any other lane that waited in that window was delayed ~6 min. Released; lock free.
4. Tracked-file changes pending for the main loop: SR.md entry (toolkit repo); status item 1300 Evidence entry and storage rows not touched by me.
