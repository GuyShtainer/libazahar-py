# Phase 24 plan, revision 2: what was done with each finding
Files: `docs/plans/phase-24.md` (183 lines), `docs/briefs/p24-lanes.md` (lanes T1, T2, D). Read at main 620f0476: phases 20, 22 and 23 are merged, 21 is not. Nothing was built, run on an emulator, pushed or committed. The rewrite was not rehearsed.

| Finding | Done |
|---|---|
| B1 | Applied: tag, predecessor and both host hashes move in step 7 only; 11 and 12 back to back; the core fallback and its test are cut (not free: comments and a new test case for minutes of cover). Plan sections 3 and 4. |
| B2 | Applied: fixture copied on every system, named per machine, pass = "passed, 0 skipped", gone from step 13. **Added:** a fixture of the other system also passes today, through the test's "refused" branch, so clone_check must refuse it (T2 step 1). |
| B3 | Applied: the v1.0.0 sentence is copied and checked, planted fault (f) in T1. |
| B4 | Applied: two word files, pre.ok, install.ok, audit.ok for one HEAD and digest; unknown arguments refused; a refusal test in the test plan. Section 7. |
| Rewrite | The smaller way, step 2 in section 3, "tell Guy" first. **Added:** three filter-repo flags (`--preserve-commit-hashes`, `--prune-empty never`, `--prune-degenerate never`), so that messages and commits stay as they are. If the shared ids are not equal: main and every branch holding 986afbdd go through one run together, at an agreed pause. |
| S1 | Applied: merge-list gate, tried on main (0 differences; 41 with p22 left out), and the `testapp` diff. It does not find a cherry-pick; the marks help there. |
| S2 | Applied, but one part is not needed: linking the released core as `build-core`. Only `keyblob_check` (`tools/release_check.py:282-285`) reads it and carry mode does not run it; the string checks take the core from the staged zip (`prepare_binary`, `:1577`). |
| S3 | Applied: `suite.sh` sets four cores, prints hashes, stops if one is missing. |
| S4 | Applied: every line is named in T1. `release_check.py:1227-1240` should need no change, it already takes the tag as an argument. |
| S5 | Applied: `--host-mac-local`. |
| S6 | Applied, a little differently: skips_check stays and gets `--must-run FILE`, on both systems, instead of being skipped. |
| S7 | Applied: D starts now with version, README and notes; STATUS and USING after phase 21. |
| S8 | Applied; phase 23 is on main now, so the clone_check part can start too. T is split into T1 and T2 (about 90 and 60 calls), no file in common. |
| S9 | Applied: apps built just before step 3, one sums file, checked in steps 3 and 9 and on the PC. |
| N1 to N6 | All applied (sections 7, 3 step 6, 1, 6, step 2 point 6, 6). |

## New, not in the review
- `tests/python/test_p20_live.py` needs `testapp-tone.3dsx`, which clone_check does not copy; `LAZ_REQUIRE_EMULATOR=1` makes that a failure, so step 9 would be red on both machines. T2 adds it (nine files). capstone is installed there too.
- The review's counts are old: 208 commits on main are unpushed, 168 follow the bad one and get new ids (it said 77 and 37). 26 are shared with p25.
- Idea, not applied: push the tag first, make the release public, push `main` last. Then `main` never points at a page that is not public. It changes the ruling "11 and 12 back to back", so it is the coordinator's choice.

## Open
- The equal ids of shared commits: concluded, to be proven by the rehearsal.
- `runs/p24/` scripts, audit briefs and test apps: main's work (plan section 9).
- Checks run on both files: docs_check and `status_check --strict-handoff` rc 0, 0 private words, no home path.
