# laz-1400 step 3: version 1.5.0 and the release docs (lane docs15, worktree .claude/worktrees/docs15, branch docs15 from main ec10e3e)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Python touched:
two version lines only, so the golden rules are not needed.
Commands: `docs/map/runners.md`. Plan: `docs/plans/phase-14.md` section 5 L2, D3, and Revision 1.
Item: `docs/status/lazpy/1-in-progress/1400-release-v1-5-0.md`. Review it answers: `docs/reviews/p14-review.md` (N6).
Stop rule: if a claim you want to write has no item Evidence line, no USING section and no review report behind it,
leave it out and list it in the report. Never commit on main; commit in the lane. The main checkout is read-only.
Write repo-relative paths only, never a home-folder path. Never write the names of Guy's other private projects (the
push check's private list) into any file. The users named in the repo already (Gen3D, 3DS-MCP) are fine where they
already appear; add no new sibling names.
Machines: Mac, fast tests only. No emulator, no build, no push, no CI. This lane runs beside lane rel15, which edits
tools/, tests/, workflows and the one USING line about LAZ_OPTIONAL_INPUTS (~:899). Do not touch those.
Disk: no run output beyond one fast-suite log in <MAIN>/runs/p14/docs15/ (add its row to docs/storage/in-use.tsv).
Setup: `git worktree add -b docs15 .claude/worktrees/docs15 ec10e3e`, then `ln -s <MAIN>/vendor vendor; ln -s <MAIN>/dl dl`
and `python3 -m venv .venv && .venv/bin/pip install -e . pytest numpy`.

Sources to read for facts (read only the lines you need): the Evidence sections of
docs/status/lazpy/5-done/1000-*.md, 1100-*.md, 1200-*.md, 1300-*.md and their step items; docs/USING.md (sections 2b,
12d and the phase 11-13 sections); docs/HOST-API.md; docs/release-notes/v1.4.0.md (the model); the draft
docs/release-notes/v1.5.0.md.

## Steps

1. **Version.** `pyproject.toml:7` and `python/libazahar/__init__.py:11` become `1.5.0`. Check that no test pins
   1.4.0 (`git grep -n '1\.4\.0' tests/`); if one does, report it, do not edit tests (lane rel15 owns them).
2. **Release notes.** Rewrite `docs/release-notes/v1.5.0.md` on v1.4.0's layout: intro, What is new, Upgrading,
   Windows, macOS, Assets, History, Licence and source, Homebrew only, Install.
   - Intro: as v1.4.0's, keeping "macOS 15 or later" and the 1.0 promise sentence word for word; the "Unofficial" and
     Nintendo lines word for word.
   - What is new, grouped by phase:
     - live sessions (protocol 6);
     - phase 11 feature parity;
     - phase 12: HOME, right eye, mic WAV feed, host ABI 9;
     - phase 13: registers, single step, breakpoints, exact watchpoints, gyro pin, mic read 1024, stereo touch, host
       ABI 10, core `2126.2-lazpy.4`.
     Each bullet names its USING section. Measured numbers only as USING 12d and the items give them (for example
     546.25 mic samples per frame, the watch cost ranges), with the machine.
   - Upgrading: host ABI 6 → 10; the state meta ABI (check USING) and the fact that v1.0.0 and v1.4.0 states load on
     lazpy.4 (release fixtures, items 1300 M2 and F3); v1.4.0's Python refuses a lazpy.4 core, and the 1.5.0 Python
     needs lazpy.4 for the new calls only (check USING / the item before saying more).
   - D3 note (review N6): examples/debug_break.py and the tests that use the test app's hooks need the source-built
     test app (`make testapp`, devkitARM). The release carries v1.0.0's test app, so they do not run on the
     no-compiler or Windows routes. Name the `source_app` optional input in one sentence.
   - Windows: keep every phrase release_check checks word for word. These are `WIN_PIECES` at tools/release_check.py:904-907:
     "Windows 11 and AMD and Intel GPUs are untested.", "CI adds Windows Server 2025 for the build, the fast tests and
     the core load test.", "No Windows speed figures.", "Windows 10 Pro 22H2", "RTX 3060", "Python 3.10.11", "A GPU
     driver with Vulkan is required". Do not use the `WIN_REJECT` phrases (:908) or any placeholder (:909). Add the
     live-route note: GitHub's Windows runners forbid breakaway, so CI uses live route b (USING says so).
   - macOS: what ran on the Mac. Write only runs that have happened (phases 10-13 on the dev cores). The release-core
     runs come later: write "the release runs are listed in STATUS.md" and never "not yet run" (912 could not fix that
     text on the release page afterwards).
   - Assets: v1.4.0's list with lazpy.4 zip names and host zips `libazahar-py-host-1.5.0-*`. The four inherited
     v1.0.0 assets are named as such.
   - History: one short paragraph: the phase 10-13 commits were rewritten before their first push (home-folder paths
     taken out); old ids in records resolve through docs/commit-map-g13.tsv; no published commit changed.
   - Licence and source, Homebrew only, Install: v1.4.0's text with versions moved; keep its sentences.
3. **README.md.** :10-13 gets a v1.5.0 sentence (what it adds, in one line, like v1.4.0's). :87 moves to name v1.5.0
   once published. For now write it so it stays true before publishing, and list the line for step 13. The feature
   list gains the phase 10-13 features if it lacks them. Keep "macOS 15 or later", "proven on one PC" and "A GPU
   driver with Vulkan is required".
4. **STATUS.md.** Header (:3): "As of 2026-12-18. v1.5.0 is staged, not published yet" (step 13 makes it "published").
   It must still hold the WIN_PIECES. Add "New in 1.5.0" lines, one per feature, each naming its proving item and run
   (from the Evidence: the item id plus the gate line). Keep the 1.4.0 lines.
5. **docs/USING.md.** Promises "from 1.5.0" where phase 10-13 features are covered (:15 says "from 1.4.0"). Where a
   feature needs lazpy.4, say so. Do not edit the LAZ_OPTIONAL_INPUTS line (~:899, lane rel15).
6. **docs/HOST-API.md.** ABI 10 throughout (:121's lazpy.3 sentence stays true for the lazpy.3 calls; add the lazpy.4
   calls where missing, from host/azhost.h:10's history).
7. **docs/CI.md.** Note that the live workflows use route b on Windows, and LAZ_OPTIONAL_INPUTS
   `probe_app old_core source_app`. examples/ci/macos.yml stays at v1.4.0 (it moves at publish, step 13).
8. **Gate**, once: `python3 -I tools/docs_check.py; nice -n 10 .venv/bin/python -m pytest -q -m "not slow" tests/python
   > <MAIN>/runs/p14/docs15/fast.log 2>&1; git grep -n '1\.4\.0' -- README.md STATUS.md docs/USING.md docs/HOST-API.md
   docs/CI.md python pyproject.toml`. Expect: docs_check rc 0, all PASS; fast 0 failed; every 1.4.0 hit left is a
   history line (list them).

## Hand-back
Write the full report to `/tmp/libazahar-py-docs15-report.md`. It holds: the commits; the gate lines word for word;
the claims left out for lack of evidence; the lines step 13 must change at publish; and any WIN_PIECES or
check-16 sentence you were unsure about. Reply in about 15 lines: verdict, gate lines, open items one line each, and
the report path.
