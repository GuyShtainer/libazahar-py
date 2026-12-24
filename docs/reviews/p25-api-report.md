# p25-api: ABI 12 section of docs/HOST-API.md

Added: "## ABI 12: system controls" before `## azhost layout` (parts and exports, when, order of checks, returns, core
codes, 16 calls with ranges, voice and texture row words, what a load or reset sends again, load drain / code write /
encrypted-file changes, tested list); 16 rows in the function table; ABI number 11 -> 12 (two places); the "azhost has
no --help" sentence corrected (--help and -h exist since this branch).

Name check (script not committed):
abi12 header=16 exports=16 same=True missing_in_section=[] missing_in_table=[] extra_in_table=[] not_in_header=['AZH_RAW_STATE_VERSION']
(the one "not in header" is an older sentence; it is defined in host/azh_pure.h, so not invented.)
docs_check.py: all PASS.

## Differences between code and other text
1. azhost.h ABI 12 comment says calls are "called between frames" and names "the guest stopped by the debugger" as a
   core code. The host refuses an open frame only for azh_read_phys (controls.c). No export behind these 16 calls
   returns -5; only lazpy_drain does. The other 15 pass with a frame open; the patches say "call only between frames".
   Behaviour then is untested. Possible fix: add the guard in controls.c's gate().
2. azhost.h: "*dropped counts the rows over the core's limit"; the core counts uses (textures.cpp TexList::Add).
3. azhost.h: voice "words 0..23 state, 24..32 ADPCM" leaves out word 33 (last ended buffer id), and points to the plan.
4. python/libazahar/_controls.py Texture doc: face is 0 unless cube. The GL and Vulkan shadow hooks set face = binding+1.
5. docs/USING.md "Writes to code" lists .cia among files whose header gives the code range. azh__code_range reads .3dsx,
   NCCH-at-0x100 (.cxi) and ELF only; a .cia gets the whole 0x00100000..0x04000000 range (harmless).
6. HOST-API.md ABI 10 (older, not changed): "azh_save_state is AZH_E_ORDER until the next run, load or reset". By the
   code and docs/reviews/p25-review.md S7, the core also refuses a load while it holds a stop. Not run.

## Unproven
- The live run (p25-i2) was on the core from before patch 0032; slider "next frame" comes from the patch and commit
  only. No live row checks it (the slider row runs 6 frames).
- Not live-tested: voice mask / cheat / texture watch sent again; azh_load_state for values sent again; calls with a
  frame open; load while stopped; error returns of the C calls; HOME press waiting. Core fault runs not done.
- Windows and Linux: not run.
