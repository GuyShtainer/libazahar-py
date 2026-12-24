# laz-2200: planner's report, phase 22 (2026-12-24)
Written: docs/plans/phase-22.md (rev 1). Nothing built, booted, committed or started; no other repo file changed.

## Checked, and how
- Read: brief, rules, runners, roadmap 2, phase-20.md, both research notes, item 2200, p19-w report and script, patch 0020 whole, patch 0001's memory exports, debug.py, elf.py, most of emulator.py, host/dbg.c, host/run.c (frame loop), hooks.c, live debug tests.
- Cache clear (patch 0020, lazpy_break): ADD of a new address, DEL (even of an unlisted one) and CLEAR each end in ClearCaches(). So one DEL is enough. From the text; not run alone.
- Watch: with exact_watch=True registers go back to before the access and the first step re-runs it muted (lazpy_step mute_first). Default route: stop is late. Item 2200's note covers only the default.
- Steps: PickStepTarget takes the stopped thread if it is current, else core 0's current; no way to step another thread directly. Single steps skip breakpoints.
- build/testapp.elf (readelf, nm, objdump, addr2line): 73 line tables of DWARF 3, 9 of version 5; bp_frame is inlined into hooks_frame; chain bp_target, hooks_frame, run_hooks, main; main's lr is loaded by hand with __ctru_exit.
- Prologue reader: a throw-away script in the scratchpad (prol.py) compared the rule with readelf's interpreted CFI at every ARM return address: 1,338 of 1,349 agree, the other 11 all in archive_rename (CFA in r11).
- Hours: summed docs/hours.tsv: phase 10 11.14, phase 11 15.08.
- capstone does not import under the Mac's python3. arm-none-eabi-gdb 14.1 is in /opt/devkitpro/devkitARM/bin.

## Not checked
- Whether the PC has arm-none-eabi-gdb or capstone.
- That a breakpoint at the pc after an svc fires when the thread wakes; GDB's view of a breakpoint stop on another core during its step; select and Ctrl-C on Windows; which thread is current after a guest crash. All marked [I] in the plan.
- The prologue reader on newlib and on Thumb (no unwind data to compare with): row V1.
- Phase 20's _split.py was not in its worktree yet when looked at; the plan uses its text.

## For the main session
- docs/storage/in-use.tsv needs a row for this file.
- The weekly usage limit cut the last look-ups short (the OPEN lines in section 6 of the plan).
