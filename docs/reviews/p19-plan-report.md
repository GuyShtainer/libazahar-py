# Report: plan of phase 19 (planner, 2026-12-24)
Written: docs/plans/phase-19.md (158 lines), runs/p19/side-test-plan.md (git-ignored, private). Nothing built, no emulator run, nothing committed, nothing changed on the PC.
Gate: `python3 -I tools/map_check.py` OK. A grep of the tracked plan for private words found only the allowed sentence and the old USING text it quotes.

## Checked, and how
- Code same as v1.6.0: `git diff --stat v1.6.0 HEAD -- python host core testapp` is empty.
- Core sums from runs/release/v1.6.0 zips: Mac 0451569ebd73, Windows ffc7e9fd2e4e. build-core/ holds another build (35053e45168a), so runs must pass --core.
- Real scene: sha256 of the .3dsx files in Gen3D's checkout and of about 60 builds on the PC; none is f2f80aee. That PC list was cut at 150 lines, so "gone" is firm for the Mac, likely for the PC. The driver script is gone. Replacement: Gen3D-flipdev.3dsx 9299f4ec.
- Shots are PNG only, 64 per batch (emulator.py:808, _abi.py:71): a raw picture per frame needs one call per frame.
- .cxi / .cia: read in the loader and NCCH code (lines in the plan).
- M6 instruction: objdump of build/testapp.elf, 0x101A58 = 0xE2833001.
- Doc fixes: each line read; the `.cia` text in USING.md:62, _cli.py:699 and STATUS.md:265 is right and stays.
- Machines at 19:48: Mac load 11.30 (not quiet); PC lock free, no ALONE file, Balanced power plan.

## Not checked
- That the present Gen3D build reaches the 3D world with the old key pattern (lane S proves it, two tries).
- That makerom packs the test app without an icon, and that the packed app boots.
- That a write to the code page is accepted by the export, and that the two CPU back ends act the same.
- That the test app is silent; that vram/linear are the only regions the flush touches.
- The 15-minute guess for the Mac timing window.
- Private plan: that the opening can be passed by the key pattern in it.

# Revision (Rev 1, 2026-12-24)
All findings of docs/reviews/p19-review.md taken; answers in section 9 of the plan. Private plan revised after its own review (all nine findings).
Checked in the code for the revision: ReadBlock's flush (memory.cpp:213-221, 338-340), the raw save log line (host/state.c:667), the 0x4000000 read cap (_abi.py:97), watch_word written only with watch= (hooks.c:194-200),
BootError -> exit 3 path (_cli.py:329), host sum in the Mac zip (20596f0bf419), console id rule (USING.md:649-651), scene.json format.
Inferred: the 10-minute window, the PC loading the real scene, watch_word being inside domains().
