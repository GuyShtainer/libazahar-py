# p16 lane nt (laz-1660): amiitool notice and its siblings
Branch p16-nt, worktree .claude/worktrees/p16-nt, commit f72edf0. Not pushed. No emulator, no core build.

## 1. Sweep (4104 compiled files of the 2126.2 tree: src/ and externals/, list from the .o.d files)
Method: header blocks of every compiled file, files with 2+ copyright/licence blocks, "based on / taken from / ported from" credits, and licence identities (SPDX, "License:", MIT/BSD-2 titles) per component.
Second-header files in src/ (about 32): all other holders (Dolphin, PPSSPP, yuzu, SkyEye/ARM, Pixellizer, Tony Wasserka, Google CityHash, AMD VMA) were already named by SRC_NOTICES. Gap: only `src/core/hle/service/nfc/amiibo_crypto.cpp` (yuzu header first, then 2017 socram8888/amiitool, MIT). mknotices read only the first foreign block of a file, so the second never reached any check.
Gaps in externals/ (a header in another project's licence than its component's NOTICES text):
- `externals/dds-ktx/dds-ktx.h`: code "taken from bimg", Branimir Karadzic, BSD-2. dds-ktx/LICENSE names only Sepehr Taghdisian.
- 4 glslang C-interface files (`glslang/Include/glslang_c_interface.h`, `glslang_c_shader_types.h`, `glslang/CInterface/glslang_c_interface.cpp`, `SPIRV/CInterface/spirv_c_interface.cpp`): Viktor Latypov, BSD-2, absent from glslang/LICENSE.txt.
Checked and not gaps: boost (every compiled file names the Boost licence), cryptopp (LICENSE already holds CRYPTOGAMS), nihstro (Wasserka = its licence), zstd (Meta, folly), glslang's 3Dlabs/NVIDIA/LunarG/Google/Arm/AMD/Mobica/Bison (the same BSD-3 text; component LICENSE.txt covers it; per-file holder names stay in the shipped source), json, vma, robin-map, xxHash, spirv-tools.

## 2. Added groups (new section "Other projects' code inside those files" in NOTICES.md, full licence text each)
- amiitool: MIT, Marcos Del Sol Vives, javiMaD, Michael Armbruster. Text fetched from https://github.com/socram8888/amiitool LICENSE at 4fe80a1de5ae19e1a1a6a7faeca645dafd0189c3, saved as core/licences/amiitool-LICENSE.
- bimg: BSD-2, Branimir Karadzic. https://github.com/bkaradzic/bimg LICENSE at 8ac8ecf85671fb4923bf8e4ca53c1af38563298a, core/licences/bimg-LICENSE. (That file reads "2010-2026"; the shipped header says 2011-2019.)
- glslang C interface: BSD-2, Viktor Latypov, text verbatim from the header on disk.
release_check NOTICE_PHRASES gained the three owners; WIN_NOTICE_PHRASES gained "Marcos Del Sol Vives" only (the Windows list is not checked against a Windows build here).

## 3. mknotices check
`scan_src` now reads every foreign header block of a file; a later block that no SRC_NOTICES or THIRD_PARTY entry fits exits 1 as `src/ notice missing from the table: <file> (a second header: block 2 of 2, which no group names)`. New `scan_externals`: a licence identity in a compiled externals header that is not in EXTERNAL_IDENTITIES for its component (or a third-party credit) exits 1 naming the file. Windows-only components (xbyak, zydis, zycore, glad, dynarmic x64) were scanned too: no new identity, so CI will not trip.
Test `tests/python/test_mknotices.py` (5 cases, runs the real script on a planted tree). Old script (HEAD): 3 failed, 2 passed (RED). New: 5 passed (GREEN).
Regenerated macOS NOTICES.md: old script reproduces the committed file byte for byte; new output differs by additions only (105 lines, 0 removed): the new section.
Windows: NOTICES-windows-x64.md is not in the repo; core-win64.yml builds it with `mknotices.py --target win64` from the mingw deps, so the next CI run writes it with the same section (amiitool, bimg and glslang files if compiled there). I could not make it locally.

## 4. Gate
tests/python/test_mknotices.py 5 passed; `release_check.py --self-test` 66 of 66; `docs_check.py` all PASS; `map_check.py` OK. (A full release_check on a staged release was not run: no staged release.)

## For the main loop
- Item 1660 and briefs/review are uncommitted in main, so I left the item file out of my commit. Add Evidence: commit f72edf0, RED 3 failed/GREEN 5 passed. Exit gate still open: "the next release notes mention the fix" (docs/release-notes), and a hours.tsv row for this lane (not booked by me).
- Merge note: `git merge p16-nt` touches NOTICES.md, tools/mknotices.py, tools/release_check.py, core/licences/, tests/python/test_mknotices.py only.
- Released v1.x cores keep the gap (legal: fix in the next one).
