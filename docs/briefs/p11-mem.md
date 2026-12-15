# laz-1101 + laz-1102: memory domains and search (L1) (lane p11-mem, worktree .claude/worktrees/p11-mem, branch p11-mem from main 56f21cd87b)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read the golden rules for the language you touch (`~/.claude/c-golden-rules.md`, `~/.claude/python-golden-rules.md`).
Commands: `docs/map/runners.md` (Mac section). Plan: `docs/plans/phase-11.md` Rev 1: section 2 (the D rows your lane
names), section 5 "Common rules", "Load policy", and your lane's section at line 463. Read only those.
Items: `docs/status/lazpy/*/<id>-*.md` (read, never move or edit: the main loop does).
Stop rule: if the code contradicts an anchor in your lane section, stop and report. Never commit on main; commit in
the lane per step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: Mac only. Emulator runs and builds that need the lock take it with `sh tools/maclock.sh wait p11-mem 3600` and
`release p11-mem` right after; the Mac is near load 60-90 from other sessions, so do all fake-based work first and the
emulator gates last in one batch. Timing/RSS gates run only at 1-minute load under 10, else mark them "deferred to
deploy" in the report. No PC work, no Windows DLL. Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11/p11-mem/; delete working dirs and SD images when done. Storage map: the main loop mapped your worktree
and report (docs/storage/README.md).
Setup: worktree exists (`cd .claude/worktrees/p11-mem`, branch p11-mem, from main 56f21cd87b which has L2a's probe op and reset).
  Worktree build needs two git-ignored links: `ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/vendor vendor; ln -s /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/dl dl` (without dl/ MoltenVK fails to
  load: BootError "cannot load MoltenVK"). Then `make`. Core: `LAZ_CORE=/Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build-core/azahar_lazpy_libretro.dylib`.

## Steps
1. The three commits in the lane section (Memory.domains/domain from the probe op with the cache dropped on run, load
   and reset; Memory.search + SearchResults.narrow, chunked with overlap; `run --domains` + USING 12a). Planted REDs
   first (fake memory), shown red, then fixed.
2. The gate's search for `0x1A2B3C4D` needs the phase 11 test app with the cheatword hook (lane L3a). Check
   `nm /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/build/testapp.elf | grep g_cheat_word` (or the ELF beside build/testapp.3dsx). If it is not there yet, run
   every other gate part (frame counter search narrowed to its two addresses, domain list, host.log lines) on the
   current test app and report the cheatword part as pending D1; the main loop resumes you after D1.
3. Leave `__init__.py` exports and USING section 20 rows to the main loop.
4. **Gate**, once: `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`, then under the Mac lock the lane gate.

## Hand-back
Write the full report to `/tmp/libazahar-py-p11-mem-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven. Reply in about 15 lines: verdict, the gate lines, findings or open items
one line each, the report path. Hand back once, after your gate has finished (wait for your own background run).
