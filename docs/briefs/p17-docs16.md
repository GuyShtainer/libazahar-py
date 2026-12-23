# laz-1700 step 2: version 1.6.0, the release docs, the credits check (lane docs16, worktree .claude/worktrees/docs16, branch docs16 from main)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Read
`~/.claude/python-golden-rules.md` before step 7. Commands: `docs/map/runners.md`. Plan: `docs/plans/phase-17.md` section 2.
Item: `docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md`; credits: `1660-amiitool-notice.md` beside it.
Stop rule: a claim with no item Evidence line, no USING section and no review report behind it is left out and listed in
the report. If the code contradicts an anchor below, stop and report. Never commit on main; commit in the lane per step.
The main checkout is read-only. Repo-relative paths only, never a home-folder path. Never write the names of Guy's other
private projects or of other sessions; names already in the repo stay where they are, add no new ones.
Machines: Mac, fast tests only. No emulator, no build of the core, no push, no CI, nothing on the PC.
Disk: one fast-suite log in <MAIN>/runs/p17/docs16/ (the folder exists and runs/p17 has its storage row).
Setup: `git worktree add -b docs16 .claude/worktrees/docs16 main`, then `ln -s <MAIN>/vendor vendor; ln -s <MAIN>/dl dl`
and `python3 -m venv .venv && .venv/bin/pip install -e . pytest numpy`; `make && make build/mic-gate` for the host.

Facts come from: docs/status/lazpy/5-done/1600-*.md, 1610 to 1650 items (Evidence), docs/USING.md sections 12e to 12g,
docs/HOST-API.md, docs/reviews/p16-r-report.md. Model: docs/release-notes/v1.5.0.md.

## Steps
1. **Version.** `pyproject.toml:7` and `python/libazahar/__init__.py:13` become 1.6.0. `git grep -n "1\.5\.0" tests/`: the hits in
   test_abi.py are history and stay; report any that pins the current version.
2. **docs/release-notes/v1.6.0.md**, on v1.5.0's layout and with its fixed sentences word for word (macOS 15 or later, the 1.0
   promise, "Unofficial", the Nintendo lines, Licence and source, Homebrew only, Install; versions moved).
   - What is new: camera pictures; NFC tags (a made-up plain tag); local wireless between 2 to 8 copies (Python only); audio
     capture (macOS only); a restored state follows its new working folder; Linux x86-64 from source; core
     `2126.2-lazpy.5`; the live step that holds touch, sticks and buttons together (phase 15). Each names its USING section.
   - Linux: no Linux binary ships; built and tested only in GitHub's CI (1437 fast tests, 104 emulator tests on software
     Vulkan); not tested there: other distributions, real graphics cards, camera, tags, wireless, several copies at once.
   - Upgrading: host ABI and live protocol (read the real numbers in host/azhost.h and the live code); which older states
     load on lazpy.5 (only what item 1600 or USING proves); the new calls need lazpy.5.
   - Licence credits: this release adds the credits for amiitool (MIT), bimg (BSD-2) and the glslang C interface (BSD-2),
     whose code is compiled into the cores; the earlier releases' NOTICES files lacked them.
   - Not shipped: the camera/tag and wireless test apps (built from source with devkitARM).
   - Keep every WIN_PIECES phrase and none of WIN_REJECT or PLACEHOLDERS (tools/release_check.py:931-937).
   - Release-core runs have not happened yet: write "the release runs are listed in STATUS.md", never "not yet run".
   - Assets: v1.5.0's list with lazpy.5 zips and `libazahar-py-host-1.6.0-*`; the four inherited v1.0.0 files named as such.
3. **README.md** :10-13 (add a v1.6.0 sentence) and :26 (Linux wording). True before publishing; list the lines to change at publish.
4. **STATUS.md.** :3 "v1.6.0 is staged, not published yet". "Since 1.5.0 (not released)" becomes "New in 1.6.0"; its intro (:12-15)
   is stale: the Windows runs are done (item 1600 Evidence; quote gate lines from there only). Same for :185 and :210. Keep the 1.5.0 lines.
5. **docs/USING.md** :16-18 (promised from 1.6.0 / marked lazpy.5), :862 "No release has that core yet", any like it
   (`git grep -n -i "no release"`), and the LAZ_OPTIONAL_INPUTS text only if it says p16_core is optional everywhere: do NOT
   change workflows. Section 12e: say "up to about 15 seconds on our Mac" where the time is given without a machine.
6. **docs/HOST-API.md, docs/CI.md**: same wording rule. examples/ci/macos.yml and tools/fetch.sh stay on v1.5.0 (main loop moves them later).
7. **tools/release_check.py** (near :940 WIN_NOTICE_PHRASES): ask the Windows notices for bimg and the glslang C interface too, by a phrase
   that NOTICES.md and mknotices' win64 form really write for each (check in tools/mknotices.py). Add one self-test plant per
   phrase that goes RED when the phrase is missing. Run the self-test before and after; quote both counts.
8. **Gate**, once: `python3 -I tools/docs_check.py; python3 -I tools/release_check.py --self-test; nice -n 10 .venv/bin/python -m pytest -q -m "not slow"
   tests/python > <MAIN>/runs/p17/docs16/fast.log 2>&1`, then `git grep -n "1\.5\.0\|[Nn]o release" -- README.md STATUS.md docs/USING.md docs/HOST-API.md
   docs/CI.md python pyproject.toml`. Expect rc 0, all self-test cases passed, 0 failed; every hit left is history (list them).

## Hand-back
Full report to `/tmp/libazahar-py-docs16-report.md`: commits, gate lines word for word, claims left out, lines to change at publish,
plants RED or SURVIVED. Reply in about 15 lines: verdict, gate lines, open items one line each, the report path.
