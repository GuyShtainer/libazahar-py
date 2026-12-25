---
id: laz-2400
title: lazpy
order: 2400
kind: phase
page: Release 1.7.0
hours: phase-24
---
# Phase 24: release 1.7.0

## What it is
Phases 20 to 23 reach users before the long core rebuild. Same core (lazpy.5), new host.

## Exit gate
The gates of `docs/plans/phase-17.md`, with the new version.

## Evidence
- 2026-12-24 22:23 the planner started (opus, ad1fc5148cd77aece) on `docs/briefs/p24-plan.md`. Nothing is released or pushed.
- 2026-12-24 22:32 the plan is written (`docs/plans/phase-24.md` rev 0, report `docs/reviews/p24-plan-report.md`): ten core-side files carried over from v1.6.0 byte for byte, two new host zips, one full suite per machine, two separate words from Guy. Lanes T (tools) and D (texts) can start before the merges. The fresh review runs (opus, a62cb93ce829cd374, `docs/briefs/p24-review.md`). Found: the push check fails on unpushed local history (commit 986afbdd), so nothing can be pushed before it is cleaned; build-core/ holds a dev build, so the joined suite must set LAZ_CORE to the core of v1.6.0's zip.
- 2026-12-24 22:43 the review is back: go with changes, 4 blockers, 9 SHOULD, 6 NIT, all accepted (`docs/reviews/p24-review.md`). The carry-over proofs of section 2 were run again and pass. Next: the one revision by the planner.
- 2026-12-24 22:48 the one revision is being written by the planner.
- 2026-12-24 22:56 the plan is revised (rev 2) and the briefs of lanes T1, T2 and D are written (docs/reviews/p24-rev2-report.md): green light to build
- 2026-12-24 22:59 lane D, first half: version 1.7.0, README and release notes on `main`, wording checks clean, its fault red (`docs/reviews/p24-d-report.md`). STATUS and USING follow after phase 21.
- 2026-12-24 23:05 lane T2 is merged (`4e2878dd`): the clone check refuses a fixture of another system, takes `--tests` and `--until quickstart`, and asks for nine app files; 37 passed on `main`, four faults red (`docs/reviews/p24-t2-report.md`). A real clone run is still to come (step 9).
- 2026-12-24 23:06 lane T1 is built and read (`p24-t1` bc08cc77): carry mode in `mkrelease.sh` and `release_check.py`, self-test 86 of 86, ten faults red (`docs/reviews/p24-t1-report.md`). Not merged yet.
- 2026-12-24 23:09 lane T1 is merged (`9d77093b`), self-test on `main` "86 of 86 cases passed".
- 2026-12-24 23:14 the joined suite of phases 20 to 23 runs on `main` fc16d45b, Mac (whole suite, released core) and PC (host built from the clone, live files of phases 20 to 23, fast suite). Lane D's second half (STATUS, USING, rewind paragraph) started.
- 2026-12-24 23:15 lane D's second half is built and read (`p24-d2` 6655b261): STATUS, USING, README and the notes say 1.7.0; both faults red (`docs/reviews/p24-d2-report.md`). Its Windows sentences wait for the PC run.
- 2026-12-24 23:26 joined `main` fc16d45b on the PC: host built, its own tests green; live files of phases 20 to 23 and sound 13 passed in 37.60 s on the released core; fast tests 1608 passed, 62 skipped, 0 failed in 706.90 s, every skip on the allowed list, no other emulator beside it (`runs/p24/pc.out`). The Mac suite is still running.
- 2026-12-24 23:30 the Mac suite is at 56 %; three tests failed so far, all in `tests/python/test_p12_mic_host.py`: `test_ramp_rate_slope_and_repeat`, `test_loads_restart_at_sample_zero`, `test_no_feed_means_no_interface` (named by their place in the run). Cause not known yet; the PC's fast tests had no failure.
- 2026-12-24 23:44 joined suite on the Mac (`main` fc16d45b, released core): "3 failed, 1890 passed, 34 skipped" in 1913 s; the three are microphone tests whose helper was older than the host library, and all three pass with it rebuilt (`runs/p24/mac.log`). `test_p22_live.py` with capstone: 3 passed. Results are in the notes and STATUS. Next: the history clean-up (plan, step 2).
- 2026-12-24 23:51 the history clean-up is rehearsed on two throwaway clones with `runs/p24/rewrite.sh` (23:46; the real repo untouched): `main` 257 commits before and after, 217 renamed, the tree differs only in line 2 of the one named file; `p25` 290 of 290, 250 renamed; the 200 rewritten commits both share got the same new ids, so `main` may be rewritten alone. `tools/pushcheck.py` on both clones and on the commits only `p26` has: 0 FAIL. Five local branches hold 986afbdd, no tag and no remote branch does.
- 2026-12-24 23:56 the release scripts and both audit briefs are being written (sonnet afb695f9dceb27bd6, brief `docs/briefs/p24-scripts.md`), dry runs only; nothing is pushed or published by it.
- 2026-12-25 00:15 the release scripts and both audit briefs are read and filed (sonnet afb695f9dceb27bd6, `docs/reviews/p24-scripts-report.md`): "test-scripts: 100 passed, 0 failed", dry runs on a throwaway clone. Not run: the suite, the clone checks, the PC job, any push or upload. Its six order notes are in the report; first `runs/p24/merged.txt`, then `gates.sh`, then `rewrite.sh`.
- 2026-12-25 00:18 `runs/p24/merged.txt` holds the 15 merges on main's own line since 20920c5b; `gates.sh`: "gates ok: marks and merge list, main da77aa5d". Next is the rewrite, plan step 2 (rehearsal, backup ref, reset, map).
- 2026-12-25 00:20 the history clean-up of `main` is done (plan step 2). Rehearsal: main and p25 rewritten apart give the same new ids for all 200 shared commits. Installed: tree differs in one line of docs/reviews/p20-s0-report.md, 269 commits ahead before and after, `origin/main` still an ancestor; 229 new ids in `docs/commit-map-g24.tsv`; `gates.sh map` 9 ids, gates pass. Undo until the push: `git reset --keep refs/backup/p24/main`. Never push `--all` or `--mirror`.
- 2026-12-25 00:20 from now on nothing is merged between `main`, `p25` and `p26` until those two are rewritten in one run with the same script and base 20920c5b.
- 2026-12-25 00:23 plan step 3 is settled without a second full run: between the tested fc16d45b and `main` 29648474 only README.md and STATUS.md differ outside docs. The rows that run had left out: the disassembly file with capstone, 3 passed; the three microphone rows passed at 23:44. Not run: the 2 rows that need a lazpy.1 core and the 1 nice-level row. The source audit runs (opus, a5eb52b95ddcd631d, brief runs/p24/audit-source.md).
- 2026-12-25 00:28 plan step 4, the source audit, is back (opus a5eb52b95ddcd631d, `docs/reviews/release-legal-audit-v1.7.0-source.md`): SHIPPABLE at 29648474 plus the docs commit 46b9a17d; 0 blockers, 5 notes. Its one gate, the key-byte history scan, runs inside runs/p24/push.sh at the commit being pushed. Notes: the C tool still passes on the core's own refusal text (planned in item 2500); Windows picture figures stay as a choice of Guy's; the status page now says "patched files"; delete the backup ref after the push; licence lines in host/memtype.c and older tools at leisure. Next: Guy's word for the push.
- 2026-12-25 00:29 push rehearsed at 6d1be6e0, nothing pushed: gates ok, key-byte history scan 7268 blobs and 0 hits, pushcheck rc 0 with 0 FAIL lines.
- 2026-12-25 08:10 Guy, in this project's chat: "Push (Recommended)" for 1.7.0's main; the progress page "Replace it"; old test runs of November and early December "Move to Trash". Publishing the release needs his second word.
- 2026-12-25 08:14 main pushed to GitHub at 08:13 with Guy's word: 20920c5b to 88382dc3, key scan 0 hits, push check 0 FAIL. The host zips build there (run 51737800699).
- 2026-12-25 08:21 plan steps 6 and 7 are done: GitHub run 51737800699 green (both hosts built and attested); each zip's SOURCE.md names 88382dc3 and `gh attestation verify` passes; `tools/fetch.sh` names v1.7.0 with both hashes (win 6e84acd7, mac bbcd88aa). 13 test apps built from a fresh clone with one sums file. The five backup refs of the history clean-up are deleted: each differed from its new tip by the one intended line.
- 2026-12-25 08:28 staged: 14 files (SHA256SUMS 8777a10a), release check passed (20 PASS, 37 history hits, 0 new). 08:32 Mac, fresh install from the staged files: 13 live tests in 2:00, the way back to v1.6.0 ok. 08:33 asset audit (opus a4c9a8eece8e5fb0c): SHIPPABLE, 0 blockers, 6 notes. 09:16 PC, fresh install and full suite passed in 2475 s, at most 2 copies, the two three-copy tests left out; its first start had stopped because a clean-up had removed the v1.6.0 state fixture.
- 2026-12-25 10:01 Guy, question box in this project's session: "Publish (Recommended)"; the dated speed figures stay in the notes.
- 2026-12-25 10:03 published: main 82f097e7 pushed, tag v1.7.0 on it, the draft's 14 files equal to the staged ones, then public (`gh release view`: "libazahar-py 1.7.0 v1.7.0 false false 14").
- 2026-12-25 10:05 installed from GitHub as a new user, up to the quickstart: Mac 15 s, PC 29 s, both at 82f097e7 (`runs/p24/pub-mac.out`, `pub-pc.out`). GitHub's own Windows live tests passed on main; its slower Windows job was still running at 10:06.
- 2026-12-25 10:07 the "published" texts and the audit's notes 2 to 5 are in the files; closed. The release text on GitHub's page keeps the wording that was audited: the small additions are only in docs/release-notes/v1.7.0.md.

## Pointers
- Plan section: `docs/plans/roadmap-2.md:241`
- Review: `docs/reviews/p24-review.md`; audit: `runs/reviews/release-legal-audit-v1.7.0.md`

## Lessons and notes
- From Guy: the word to push and the word to publish, each on its own. Without them phase 25 starts anyway.
