# p27 lane S report (laz-2700): release scripts for 1.8.0, practice mode only

Folder: runs/p27/ (git-ignored, nothing committed).
Nothing reached GitHub. No word-push / word-publish file exists. runs/p24 was only read.

## Files
vars.sh, lib.sh (my addition: shared guards), source-check.sh, push.sh, publish.sh, stage.sh, pre.sh, gates-mac.sh,
split.py, clone-mac.sh, clone-pc.sh, count.ps1, guard.ps1, pins.py, p3.py, test-dry.sh

## source-check, four runs on the real v1.6.0 build.inputs, ref v1.6.0
1. no --read: rc 1, one FAIL: `FAIL Mac: changed between head= and v1.6.0: tools/untar_checked.py` (25 patch lines, both cores).
2. --read tools/untar_checked.py: rc 0, `READ Mac: tools/untar_checked.py differs between head= and v1.6.0 (named on the command line)`,
   `PASS Mac: 25 patch lines, as many as core/patches at v1.6.0`.
3. planted head= tip of p25: rc 1, `FAIL Mac: head=1b2443577c8532d7d62e9f08adff8a62300a9506 is no ancestor of v1.6.0` (plus a diff FAIL).
4. planted one digit in the patch 0020 sum (both copies): rc 1, `FAIL Mac: patch sum differs from the file at v1.6.0: 0020-lazpy-debug.patch`, same for the DLL.

## test-dry.sh
`test-dry: 18 cases, BAD=0` rc 0 (stand-in checkout, local bare origin, fake gh that must not be called).
Green lines: `DRY: git push origin HEAD:refs/heads/release-1.8.0` (p1, p2), `DRY: git push origin refs/tags/v1.8.0` (draft),
`DRY: gh release edit v1.8.0 -R GuyShtainer/libazahar-py --draft=false --latest` (go), `DRY: git push origin HEAD:refs/heads/main`
(main, p3), `DRY: git push origin :refs/heads/release-1.8.0` (p3 delete).
Refusals, each with its own words: no word-push; no word-publish; no audit.ok; pre.ok of another commit; install.ok without
`pc <HEAD>`; usage; P27_ROOT without DRY=1; origin/main not an ancestor.

## Planted fault
Scratch copy with the origin/main ancestor line removed from push.sh:
`RED  origin/main not an ancestor (push): rc 0` + `DRY: git push origin HEAD:refs/heads/release-1.8.0`, `test-dry: 18 cases, BAD=1`.
Restored: BAD=0. The real push.sh was never altered.

## Other checks
- gates-mac.sh --check-fixture on the v1.6.0 fixture: `fixture RED: core_version 2126.2-lazpy.5 does not end in -lazpy.6` rc 1; wrong sha: RED.
- pins.py --check: all edits match in the p25 worktree, on today's fetch.sh, and on fetch.sh as runs/p24/pins.py will leave it.
  FIXED after reading p24: 1.7.0 rewords the two "lazpy.5 cores" comments, so the first pins.py would have refused.
  A real write with made-up sums on that copy gave REL_TAG=v1.8.0, REL_TAG_PREV=v1.0.0 and the lazpy.6 comments.
- bash -n / sh -n / py_compile ok. shellcheck is NOT clean: info/warning items only (intentional word splitting SC2086/SC2046,
  SC2015, SC2034/SC2148 on the sourced files, SC2012).
- pre.sh's accept filter on made-up lines: the history-needles line with another blob total accepted, another FAIL kept.

## NOT run / unproven
gates-mac.sh full run; stage.sh (diff rule too); pre.sh; clone-mac.sh (needs T2 in main, --old5-core); clone-pc.sh (PC paths and
the file:///D:/ release base unverified); publish.sh non-DRY paths and its sum/14-file checks; pins.py real write from a real stage1.
HOST_MAC_LOCAL=1 needs lane T1. check12 acceptance compares only the hit count.

## Read again against runs/p24/ once 1.7.0 is out
- p3.py EDITS, every line. After a scratch run of p24's p3.py: README `v1.7.0 is the latest published release` and STATUS
  `v1.7.0 is the published release` match mine. GUESSES, set by whoever writes the 1.8.0 texts: README `1.8.0 is in preparation: it adds`;
  STATUS `v1.8.0 is in preparation, not published yet` (p24's precedent form is `1.7.0 is in preparation.`, so this likely will not match);
  notes title ` (not yet released)`; a "New in 1.8.0, not published yet:" sentence would need its own edit. CI.md / macos.yml match p24's result.
  p3.py ends in a traceback if the notes file is missing (nothing written).
- publish.sh gives gh the notes at P2, while "(not yet released)" is only removed at p3; main decides whether to drop it at P2
  (the plan's grep gate does not match "not yet released").
- pins.py: rerun --check after 1.7.0 step 7 lands.
- vars.sh: CARRIED, SRC_SUMS, BUILD_DIR (assumed .claude/worktrees/rel27/build-core), PC paths.
- pre.sh check12.accepted: p24 has a better way (hits12.py lists each hit by blob/commit/tag); worth taking.
- publish.sh / ok files: p24 also binds every ok file to the SHA256SUMS digest; mine bind to HEAD only, as the brief says.
- gates-mac.sh suite timings (runs/p24/mac.xml if present) and split.py ALONE (new p25/p26 timing tests may need adding).
- clone-pc.sh PC paths.

## For main
docs/storage/in-use.tsv needs rows for runs/p27 and this report.
