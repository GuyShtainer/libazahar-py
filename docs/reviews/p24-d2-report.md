# Phase 24 lane D, second half (laz-2400)
Branch p24-d2, worktree .claude/worktrees/p24-d2. Commit 6655b261: README.md, STATUS.md, docs/USING.md, docs/release-notes/v1.7.0.md. Not pushed.

## Done
- STATUS: "New in 1.7.0", debugger entry added (rewind entry was there), Windows speed sentence, "on main" wording gone.
- USING: every "not released yet" and "on main" is now "new in / from 1.7.0"; 12k to 12m got the same line; disasm, backtrace, gdb_server added to the 1.7.0 list.
- README: the "On main, not released" line (came with the rewind merge) reworded; rewind in the 1.7.0 sentence.
- Notes: the rewind marker was already filled by the rewind merge; added rewind to the intro, the files in <workdir>/rewind, and the cost.
- False text fixed: "interrupt is kept for a later release / nothing sends it yet" (notes, USING 7). _gdb.py sends it on a GDB Ctrl-C or a lost connection (read in code, not run).

## Rewind cost used
Rewind's own cost: not measured, said so. For scale, phase-19 M1 (PC quiet, v1.6.0 files) state file save/load: 0.5 s / 1.1 s test app, 4.8 s each large app on a USB hard disk. Drop it if the notes should hold no figure that is not rewind's own.

## To update when the running Windows rows are in (notes, section "Tested")
1. "Patched apps and `.cia` files, on the real core, on the Mac and on a Windows PC: ..." 
2. "The debugger, on the real core with our test app: call stacks and disassembly on the Mac only; a real GDB and our own small client on the Mac and on a Windows PC. Not on the real core: `disasm` and `backtrace` on Windows."
3. "Rewind, on the real core with our test apps, on the Mac and on a Windows PC: ..."
All three rest on the phase records. The rewind one is from before its review fixes; those rows were not rerun (p21-fix-report).
STATUS says the same in "New in 1.7.0" (patches, debugger, rewind).
The sentence that held "all of these calls on Windows" is now: "The callback, freeze and recording tests also passed on a Windows PC (2026-12-24). Not yet on the real core: `on_stop`, `stop_run`, the one-button calls, thumbnails and video files."

## Checks
- "not released|not yet released" grep (-i) over README, STATUS, USING, v1.7.0 notes: nothing. "on main": nothing.
- 1.6.0 grep, what is left: README history and published release; STATUS/USING history and "v1.6.0 and earlier"; emulator.py comment; tools/fetch.sh (plan step 7); docs/CI.md and examples/ci/macos.yml (after the tag).
- notes_wording_findings: [] ; windows_wording_findings (real tool): [] ; macOS 15 or later: True
- docs_check rc 0; status_check --strict-handoff rc 0; map_check OK.

## Planted faults
- "Not released yet" put back in USING: grep "docs/USING.md:307:... (Not released yet; v1.6.0 could wait for ever here.)" rc 0; after undo rc 1 (no match).
- Windows 11 line removed from STATUS: ('FAIL', "STATUS.md lacks 'Windows 11 and AMD and Intel GPUs are untested.'"); after undo [].

## Left
- <!-- step 7: suite results --> left in the notes.
- docs/storage/in-use.tsv (main's): rows for worktree p24-d2 and this report.
