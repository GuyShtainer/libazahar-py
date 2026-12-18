# docs15 report (lane tip 68e1451, branch docs15, base 727f833)
Steps 1-8 done in one commit. Gate: docs_check rc 0, 8 PASS lines (numbers forbidden gated quickstart steps links first-paragraph images).
Fast: "2 failed, 1021 passed, 53 skipped, 193 deselected in 153.35s" (runs/p14/docs15/fast.log). Both failures
(test_arguments::test_missing_core_names_the_fix, test_errors::test_constructor_turns_a_missing_profile_into_host_error)
fail only because the worktree has no build/libazhost.dylib (no build allowed); not caused by the docs.
1.4.0 grep hits left: README 10,13,87 (history/latest-published), STATUS 3,4,33,83-97,117 (history), CI.md 56, USING 15,18 (history/Python refusal).
No test pins 1.4.0.
Left out / unverified: HOME is placed under phase 13 (item 1300 C1 delivered it, 1108 was parked from phase 12; brief said phase 12);
"v1.4.0 Python accepts up to lazpy.3" from an item note; mingw runtime tar listed without "same members" claim; NOTICES assets
listed without "new"; no release-core run numbers written; Windows release-DLL runs left to STATUS.
Step 13 must change: README :10 ("v1.4.0 is the latest published ... staged") and :13 ("v1.5.0 (staged)"), :87 add v1.5.0; STATUS :3 "staged" -> "published";
STATUS "New in 1.5.0 (staged, not published)" heading; docs/CI.md last line + examples/ci/macos.yml; release notes macOS/Windows release-run lines.
WIN_PIECES all present in release notes and STATUS Windows section (not run through release_check; unsure only of check-16 sentences).
Storage: runs/p14 row already existed in in-use.tsv, no new row added. (I briefly appended a row to main's file by mistake and reverted it; main is clean.)
