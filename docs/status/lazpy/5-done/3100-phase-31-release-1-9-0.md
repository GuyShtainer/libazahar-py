---
id: laz-3100
title: lazpy
order: 3100
kind: phase
page: Release version 1.9.0
hours: phase-31
---
# Phase 31: the release of 1.9.0

## What it is
The route of phase 27 with 1.9.0's numbers. The push of the branch and the publishing need Guy's own word each.

## Exit gate
1.9.0 is public, and it installs from GitHub on the Mac and the PC.

## Evidence
- 2026-12-25 23:54 Guy's yes to the push of the branch `release-1.9.0`, once review, full tests and legal check have passed (item 3000 has the words). Publishing is asked again.
- 2026-12-26 00:15 preparation started on branch `p31` (from p30, 2690d90b): changed numbers, texts, scripts in `runs/p31`; brief `runs/p31/brief-prep.md`. It pushes, stages and builds nothing.
- 2026-12-26 00:23 preparation done on `p31` (0d9eb103..1823a9aa, report /tmp/libazahar-py-p31-prep-report.md): the plan file of phase 31 (in docs/plans on that branch), texts, release notes, scripts in runs/p31. Text tests 82 passed, 24 skipped; scripts' dry run 20 cases, none bad. 1823a9aa holds every sentence on lighter states and is dropped if 0037 stays out.
  Open for the release: BUILD_DIR (.claude/worktrees/rel31/build-core), WIN_FIXTURE and the PC's old core paths in `runs/p31/vars.sh` are unchecked; test_abi.py:86 needs 12 in its list of old hosts; NOTICES.md, pins, CI version and the "Tested" lines wait for the files.
- 2026-12-26 00:37 `p31` joined with the fixed `p30` (c1086333). Legal audit of the source done (opus, report /tmp/libazahar-py-p31-audit-source.md): no blocker for the branch push, 6 notes on texts. Two notes fixed in 037dadec (which tests ran on the Mac only, which Windows build was tested). Before the push: decide 0037 and drop or keep 1823a9aa. Before the tag: NOTICES.md from the release build, "in preparation" wording, pins, the audit of the files.
- 2026-12-26 00:37 The audit's look at 0037: it must add its change notice in savestate.cpp itself, needs a licence line in its header and its row in core/README.md. Handed to the agent on `p30-states`; the final patch gets one more legal look before the release core is built.
- 2026-12-26 02:14 Second legal look (same report, "Second look"): the final 0037 (35279b2a) may be merged and pushed, no blocker. If it goes in: "two copies less" instead of "one copy less", files a little larger (packing level 1), and only speed numbers of this form. `p31` texts now say the new tests passed on both machines (63d1dd62). Test apps of 1.9.0 built from `p31` into runs/p31/apps (16 files, sums checked). The PC has the v1.8.0 fixture and the old cores 2 and 4.
- 2026-12-26 04:02 `main` holds everything of 1.9.0 (2384c84a). Order for the push: Guy's yes needs review, full tests AND legal check first, so the Mac core, the gates and the full suite come before the push, not beside it as in phase 27. The legal look also covers the commits of `main` that the audit did not see.
- 2026-12-26 04:04 C = d188d0ea. The Mac release core builds in `.claude/worktrees/rel31` (started 04:02, own `dl/azahar-src`, the other `dl` folders linked). Host of C: make, check, test-version, test-host, mic-gate all pass. runs/p31/gates-mac.sh now takes the patched tree of rel31 and the venv in runs/p22 (the system Python has no capstone).
- 2026-12-26 04:06 Third legal look (d188d0ea and e2342283): SHIPPABLE for the branch push, no blocker, three text notes, all fixed in the next commit (STATUS on the Mac core with the build's result). `core`, `host`, `python` and `testapp` equal the audited c1086333. Still open: key scan and pushcheck on the final head (push.sh runs both).
- 2026-12-26 04:13 Mac release core of C built (exit 0 at 04:11, 44 exports, -lazpy.7, sha256 f7dd9a4d6e3570a16abf9ee13b01ad0c018e7cce0854c1fc8a8dbb9456034bec). NOTICES.md made from its build: 39 patches, calls.cpp and draws.cpp listed, no local paths. core_exports --check passes. The last text note of the legal look (STATUS, release core) is fixed. Next: runs/p31/gates-mac.sh with the full suite.
- 2026-12-26 04:48 Mac gates on the release core, first run (04:13 to 04:28): f2 0 failures, e2e 39 of 40 and 1 skip, suite 5 failed, all in test_p30_calls_live.py. Cause: `build/` of the main folder still held the test apps of 2026-12-25 10:12, without `badcall=`, `busy=` and `hang=`. The apps of runs/p31/apps copied to `build/`; gates-mac.sh now stops when their sums differ. Lesson: a merge that touches `testapp/` needs the apps built again in the main folder before the suite.
- 2026-12-26 04:48 Second run, whole, with the current apps (04:28 to 04:48): f2 0 failures; the five pass; suite 2060 passed, 1 failed; e2e 38 of 40, 1 skip, 1 failed. Both failures are the golden default run: only `s=` of frame 1 moved (4764910 to 4764944), the start-up tick count, which moves whenever the test app grows. Golden recorded again, golden_diff: 0 forbidden differences, 1 of 600 lines; test_p11_golden and e2e check 8 pass on it. Fixture v1.9.0 made on this core.
- 2026-12-26 04:48 One skip more in the second run (test_lazpy_profile.py:70, the run was started at a lower priority); it passed in the first run on the same core. Guy's three conditions for the branch push are met: as-built review with its fix round, full tests, legal check. Next: push of `release-1.9.0` only, then the two GitHub builds.
- 2026-12-26 05:23 P1 = ca468f8f pushed to GitHub as `release-1.9.0` (key scan 0 hits, pushcheck 0 FAIL); `main` there did not move. GitHub: core-win64, host-bin and test-windows all succeeded (05:22). after-ci.sh: three attestations and 13 source checks pass; DLL sha256 5d4a0c943cdca74bf8f6d40e78ac4260e707fac9477cd9737aa30259521ad678.
- 2026-12-26 05:23 First staging done (runs/p31/stage1/v1.9.0, 14 files), pins written into tools/fetch.sh (not committed yet), fetch_fallback 15 cases pass. The PC tests GitHub's files (runs/p31/pc/job.sh, output runs/p31/pc-look.run). Then: "Tested" texts in STATUS.md, docs/release-notes/v1.9.0.md (P2, together with the pins), second staging `stage.sh runs/release/v1.9.0`, `pre.sh`, clone-mac.sh and send-pc.sh, audit of the files, then stop for Guy's word.
- 2026-12-26 05:26 PC, GitHub's DLL and host (05:23 to 05:25): calls 7, draws 4, verbs 4 passed; e2e 39 of 40, 1 skip, golden equal; fixture v1.9.0 made (C:/lazpy/w/p31/runs/release-fixtures/v1.9.0, to be kept); v1.8.0's state loads; BAD=0. Results are in STATUS.md and the notes; pins and texts are P2.
- 2026-12-26 05:28 second staging at P2 (4d21ffb9): runs/release/v1.9.0, 14 files, pre.sh ok; check 12's 37 history hits are the ones already public. The first start of both fresh installs stopped at once: the scripts in runs/p31 passed `--old5-core`, which clone_check.sh no longer has; taken out of the two scripts.
- 2026-12-26 05:33 audit of the staged files SHIPPABLE, 0 blockers, 6 notes (`runs/p31/audit-assets.md`); its text notes are in the commit after the release. No log was kept of the Mac's golden check after the new record; the PC passed the same check.
- 2026-12-26 05:33 Mac fresh install: quickstart, four test files 16 passed, back to v1.8.0 works, v1.8.0 refuses the new core, the restore commit gives v1.8.0's tree.
- 2026-12-26 06:01 PC fresh install: 2010 passed, 0 failed, 76 skipped (0 problems on list w7), 2 deselected, 1805 s.
- 2026-12-26 Guy, asked with these results and that faster rewind is left out: "Publish (Recommended)".
- 2026-12-26 09:31 the tag v1.9.0 is on 4d21ffb9, 14 files downloaded back equal, public, `main` moved to it.
- 2026-12-26 09:34 installs from GitHub: quickstart ok on the Mac and on the PC.

## Pointers
- Plan section: `docs/plans/roadmap-3.md` section 5
- Review: `docs/reviews/roadmap-3-review.md` (of the plan)

## Lessons and notes
- Lesson of phase 29: copy a state fixture out of a release clone before the clone is deleted.
- Run an install script's checker with `--dry-run` before the long run: an option that was dropped stops it only then.
- clone-mac.sh takes the Mac lock itself; do not take it around the script.
- The Mac line of install.ok and audit.ok are written by hand after reading the results; send-pc.sh writes the PC line.
