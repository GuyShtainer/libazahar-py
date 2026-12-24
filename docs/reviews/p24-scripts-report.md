# laz-2400: the release scripts of 1.7.0 (lane p24-scripts)

Folder: runs/p24/

## Files
- core/: both core files from v1.6.0's zips; hashes match plan section 2 (dylib 0451569e..., dll ffc7e9fd...).
- lib.sh (shared checks; P24_REPO/DIR/REL), gates.sh [check|map], push.sh p1|p2|p3, publish.sh draft|go.
- pre.sh [list] with hits12.py, gate1.py. pins.py [--check], p3.py MAC PC | --check.
- suite.sh with suite_split.py, suite_sum.py. clone-mac.sh, clone-pc.sh, pc/{job.sh,guard.ps1,count.ps1}.
- audit-source.md, audit-assets.md (under 60 lines each). test-scripts.sh. rewrite.sh is untouched.

## Tests: bash runs/p24/test-scripts.sh -> "test-scripts: 100 passed, 0 failed" (scratch clone, removed after)
- sh -n / bash -n on every shell script, compile of every .py.
- Refused: each of word-push, word-publish, pre.ok, install.ok, audit.ok, merged.txt missing; other HEAD; other digest;
  no PC line; p4; unlisted merge; empty list; changed staged file or app; no accepted-12.txt; a new history hit.
- Dry pass: gates, push p1/p2/p3 (real key scan and push check), publish draft/go, pre.sh, pins.py, p3.py, suite
  (split: 160 files, parts 50/51/53, alone 6), clone-mac, clone-pc. No word or ok file in the real folder.
- NOT run: pre.sh past the checks (clone, make, release check), the suite itself, clone_check on either machine,
  clone-mac's way back to v1.6.0, the PC job and guard, any git push or gh call.

## Order for the main session
1. Write merged.txt first: one line per merge, the second-parent tip (any line's first 7-40 hex word counts).
2. Run `sh runs/p24/gates.sh` BEFORE rewrite.sh (rewrite.sh does not run it; left unchanged). After the rewrite:
   `sh runs/p24/gates.sh map`, then gates.sh again.
3. make testapp testapp-tone testapp-probe testapp-camnfc testapp-uds testapp-sdopen testapp-files; copy the 13 files
   named in suite.sh to runs/p24/apps/ with `shasum -a 256 testapp* > sums.txt`. Then suite.sh.
4. Before pre.sh: `sh runs/p24/pre.sh list > runs/p24/accepted-12.txt`, and read it.
5. Host zips go to runs/p24/host/host-win64 and host-macos; p1.at is written by push.sh p1.
6. audit.ok is the line `audit <HEAD> <sha256 of SHA256SUMS>`, written only from a SHIPPABLE report.

## Where the plan was unclear, and what I chose
- Gates "inside rewrite.sh": rewrite.sh has none; see 2.
- push.sh p2 also needs pre/install/audit ok, the staged files and p1.at (stricter than section 7).
- A real (not DRY) push.sh or publish.sh refuses any P24_ folder variable. Any DRY value but empty/0 is dry.
- publish needs HEAD = origin/main = the tag; go also needs draft.ok from a clean download compare of that HEAD.
- DRY pre.sh and suite.sh clone and build nothing; DRY suite.sh still writes its split under runs/p24/suite/.
- suite.sh uses runs/p22/venv (system python3 lacks capstone). Skips have no allowed list: the summary prints each
  reason with a count for the main session to judge; test_release_fixture must pass unskipped.
- p3.py takes the two fresh-install result phrases as arguments for STATUS.md and dates the "As of" line today.

## Note on the run
The permission layer twice returned one large Bash heredoc unrun ("not a judgement against Bash"); I made those files
with the Write tool instead.
