# laz-2300: report of the phase 23 planner (2026-12-24)

Plan: docs/plans/phase-23.md (rev 1, before its review).
Nothing was built, booted, committed or started. Only the plan and this file were written.

## Checked, and how
- Read: the brief, the legal consult, roadmap section 4, plans of phases 19, 20 and 22, USING, STATUS, hours.tsv.
- Read in our code: emulator.py (main, branch p20, branch p20-l4), title.py, pool.py, _cli.py, live.py, errors.py, _cheats.py, host/state.c, host/api.c.
- Read in the pinned Azahar source: ncch_container.cpp, cia_container.cpp, layered_fs.cpp/.h, patch.cpp, loader/ncch.cpp, archive_selfncch.h, archive_source_sd_savedata.cpp, file_util.h, citra_libretro.cpp.
- Measured with small read-only Python scripts on the packs in runs/p19/cxi/: flag byte 0x18F is 0x07 in makerom's unencrypted .cxi; header, certificate, ticket and title metadata sizes; content at 0x3900; the recorded sha256 equals the content's; the flag type is 0.
- Existing tests that already prove the state refusal: tests/python/test_state.py:110, tests/python/test_raw_state_live.py:69.
- tools/map_check.py: result in the hand-back.

## Findings
1. The core's mods folder is stored in states as an absolute path; loaded in another workdir the replaced files vanish without an error (layered_fs.h:142-151, layered_fs.cpp:142). Hence the plan writes the files into a copy: no host change, no ABI 12.
2. title.py:120-131 looks for the names of a .cia in the wrong place (before the content; they lie after it), and test_title.py:45 builds the same wrong layout, so the test is green. Lane B corrects both.
3. The consult's find is right: the core also reads luma/titles/<id>/code.ips on the emulated SD and <file>.exefsdir/. With patch= or mods= such folders are refused; without them all stays as today and is documented.
4. "Fixed-key counts as encrypted" is read as: no-crypto bit 0x04 must be set. A plain makerom file has the fixed-key bit set beside it, so "bit 0x01 must be clear" would refuse our own files.

## Not checked
- An app with a RomFS under .cxi in our core (no such pack exists); a .cxi on Windows; ELF symbols against a .cxi: all inferred, each has a check in the plan.
- makerom's RomFS setting in the rsf was not tried. The binary has RomFS messages, no more was looked at.
- Code that grew into .bss is read in the source, not run.
- Phase 21 has no plan yet; its overlap in emulator.py is inferred.
- The hours are an estimate from averages in hours.tsv; the part for full suites and docs is a guess.

## For the main session
- This file needs its row in docs/storage/in-use.tsv.
- If the main decision stands, the lines of roadmap-2.md and of items 2300 and 2500 that name ABI 12 and 13 change (plan, section 6, docs 4).
