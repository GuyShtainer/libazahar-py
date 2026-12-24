# Phase 24 plan (release 1.7.0): adversarial review

Plan: `docs/plans/phase-24.md` rev 0; `P:n` is a line of it. Read at main 65988a6f and the branch tips of 2026-12-24, about 22:40.
**[C]** = read in the code, **[R]** = a read-only command was run, **[I]** = concluded, not tried.
No build, test, emulator, PC, push or fetch. The `runs/p24/` scripts do not exist yet, so their `runs/p17/` templates were judged.

**Verdict: go with changes.** Four blockers, all cheap changes to the plan or to lane T's brief. The main choice, carrying the ten
core-side files over by checksum, is right and its proofs hold. Lane T can start once B2, B3, S4, S5 and S6 are in its brief. Lane D waits (S7).

## Blockers

**B1. The release tag in `fetch.sh` moves too early and breaks the install for everybody on `main`.** P:67, 72, 46-53.
- Lane D sets `REL_TAG=v1.7.0`, so it is in P1, pushed at step 5. README's install clones `main`, not a tag (`README.md:69`, `:121`) [C].
- From step 5 to step 12, which includes a wait for Guy, `fetch.sh --host` looks for a 1.7.0 host zip on a page that does not exist, with
  1.6.0's hash (`tools/fetch.sh:59, 76-77, 254-285`) [C]. The no-compiler route is dead for that time [I].
- 1.6.0 moved the tag in the pins commit (`runs/p17/pins.py:16`) [C].
- **Change:** `REL_TAG`, `REL_TAG_PREV` and the two host hashes all move in step 7 (P2), none in P1. P2 still goes out minutes before `go`, so
  run steps 11 and 12 back to back. The new core fallback (P:72, 133, 143) then covers those minutes only: keep it if cheap, else cut it and its test.

**B2. The saved-state proof can be green with nothing tested.** P:102, 103, 146, 147.
- `tools/clone_check.sh` copies `--fixture` only inside `if [ "$WIN" -eq 1 ]` (:239-242); on the Mac it is dropped without a word [C].
- `tests/python/test_release_fixture.py:30` skips when no fixture is there [C]. "0 failed" is then true. The skip-list check runs on Windows only (:253-256) [C].
- Step 13's command names no fixture on either machine.
- **Change:** lane T copies `--fixture` on every system. Step 9 names `runs/release-fixtures/v1.6.0` (and the PC's own win32 fixture). The pass is
  "the fixture test **passed**, 0 skipped", not "0 failed". Drop the fixture from step 13 (N4).

**B3. SOURCE.md would name the wrong source for the test app.** P:20-21, 131.
- `tools/mkrelease.sh:143` picks the new tag when `testapp/` is unchanged since the inherited tag, else the inherited tag [C]. With
  `--inherit v1.6.0` it is unchanged on main [R], so the page would say "source: tag v1.7.0".
- The file is v1.0.0's bytes, and v1.6.0's SOURCE.md line 15 says its source is `testapp/` at **v1.0.0** [C]. The app is GPL, so this line matters.
- **Change:** with `--inherit v1.6.0` the test app's source tag stays v1.0.0 (copy the line), and `release_check.py` checks it, with a planted fault.

**B4. No script refuses without Guy's word, and publishing does not ask whether the release check passed.** P:46, 52, 53, 111-112.
- `runs/p17/push.sh` has no word check. In `publish.sh` the word is a comment on line 3 [C]. `push.sh p1`, `p2` and `p3` are the same command.
- `publish.sh draft` checks tree, commit, sums and file count, but not the result of `pre.sh`, an audit or a fresh install [C]. `pre.sh` prints its
  result and stops nothing [C]. A red release check can be overlooked and published.
- **Change:** two files, `runs/p24/word-push` and `runs/p24/word-publish`, each with Guy's words, date and time, written only after his own answer.
  `push.sh p1` needs the first; `push.sh p2`, `p3` and `publish.sh` need the second; an unknown argument is refused. The file is a stop against a slip, not proof of the word.
- `pre.sh` writes `pre.ok` (HEAD + the digest of SHA256SUMS) only when every check passes and check 12 has exactly the accepted count.
  `publish.sh draft` needs `pre.ok`, `install.ok` (both machines) and `audit.ok`, all for the same HEAD and digest.

## Question 3: is there a smaller safe rewrite?

**Yes. Rewrite `main` only, one line of one file, once, right after step 1. Phase 25's branches are done later, with the same command.**

Facts:
- The bad text is in one file that has one commit in its whole history, 986afbdd. The file is the same blob, `a5b75330`, in every branch [R].
- That commit is in main, p20 to p23, p25 and p25-b to p25-e; in no tag and no remote branch [R]. It is the only FAIL of the push check on the branches tried [R].
- 77 commits on main are unpushed: 40 end at 986afbdd (39 before it keep their ids), 37 follow it and get new ones [R].

How:
1. **When:** after step 1's merges and lanes T and D, before the audit. By then p20 to p23 are merged and their worktrees and branches removed, so
   nothing but main has to move. Doing it now would mean rewriting every open lane as well.
2. **What:** a scratch clone; `git filter-repo --refs main ^20920c5b` (origin/main) with a blob callback that acts on blob `a5b75330` only and replaces
   **line 2 by number**. No word list is needed, no other file can change, and the word is never typed or printed. The commit message is clean.
3. **p25 and its lanes keep working on old history.** They are rewritten once, when phase 25's lanes are merged into p25, before main and p25 meet (P:124). Use the same
   command with the same fixed base. Shared commits should then get the same new ids, since an id depends only on content and parents **[I]**.
   Prove it in the rehearsal: rewrite main alone and p25 alone, and compare the new id of a shared commit. If they differ, rewrite p25 together with main.
4. **Until then nothing from p25 or p26 is merged or cherry-picked into main**, and main is not merged into them. A slip is caught: the push check over
   `origin/main..main` fails again.
5. **Install:** save `refs/backup/p24/main`, then `git reset --keep <new tip>` in the main checkout with a clean tree (`git branch -f` refuses a branch that is checked
   out; `--keep` refuses to lose edits). Gate: `git diff <old> <new>` shows that one line only; then the map commit.
6. **Undo:** `git reset --keep refs/backup/p24/main`. It works until step 5's push; after that there is nothing left to undo.

What breaks: commit ids named in text. About 65 files on main name an unpushed id [R]; not all of them change. `docs/commit-map-g24.tsv` covers them, as seven
earlier maps do; do not edit the 65 files. Also: the ancestor checks at P:127, ids in `runs/` logs and briefs, PC trees made from an old id. Tags: none.
In-use rows name paths, not ids, so they stay [I]. Never push with `--all` or `--mirror`: `refs/backup/` holds the word.
P:63's list of "every branch still open" was out of date within the hour (p25-a gone, p25-b to p25-e new), which is a reason not to depend on it.

## Should

**S1. Phase 26 and later p25 work have no gate.** P:17, 125-127. The gate looks for phase 25's marks only (ABI 12, `LAZPY_REV=6`, `controls.c`, `EXPORTS`; all correct [R]).
Phase 26 is Python plus the test app, so none of them would fire [I]. Change: before the rewrite also refuse any commit of p25 or a p26 lane that is not in the merge list of
step 1; and add `git diff --quiet v1.6.0 HEAD -- testapp` (rc 0 on main today; p25 changes 16 files there [R]).

**S2. `pre.sh` as copied cannot prove section 2.** P:49. It bundles `main` only, so tag v1.6.0 is not in the clone, but section 2's checks and the build archive check need it. It links
`build-core` from a worktree that is gone. The command in P:49 passes no private words on stdin; checks 7 and 12 then SKIP, which `--pre-push` fails: red, not falsely green [C].
Change: bundle the tag too, link `runs/p24/core`, feed the words from their file without printing them.

**S3. Step 3 must set all four cores.** P:33, 44. `old_core` falls back to `build-core/` when `LAZ_CORE_OLD` is unset (`tests/python/conftest.py:163-170`), which is the dev build; the
test then fails loudly [C]. The stock-core tests skip without `LAZ_STOCK_CORE` (:111-115) [C]. Change: `suite.sh` sets `LAZ_CORE`, `LAZ_CORE_OLD`, `LAZ_CORE_OLD4` and
`LAZ_STOCK_CORE`, and prints the hash of each.

**S4. Lane T's list is too short.** P:131. These places also assume a new core or v1.0.0 [C]: `mkrelease.sh:246, :250` ("written for this release's macOS core"), the pinned v1.0.0 sums;
`release_check.py:902` (inherit tag), `:1020-1030` (SOURCE.md must say "new in this release"), `:1141-1156` (build archive compared with HEAD, must be tag v1.6.0),
`:1227-1240` (`REL_TAG_PREV` equals the inherit tag), `:1243-1330` (core checks SKIP without `build-core`, which `--pre-push` fails). Name them in the brief.

**S5. A Mac host zip built here would carry a false claim.** P:107-108. `mkrelease.sh:256` writes "Built by the `host-bin` workflow and attested there" for every host zip [C].
Change: a flag for a locally built zip changes that line in SOURCE.md and the notes; it is built from P1 in a fresh clone.

**S6. `skips_check.py` will refuse a short PC run.** P:103, 133. List `w7` needs a pass from both `test_release_fixture.py` and `test_profile_format.py` (`tools/skips_check.py:25`) [C],
so `--tests` with one file is red on the PC. Change: with `--tests`, clone_check skips that step and instead requires that every named file has a pass and no unlisted skip, on both systems.

**S7. Lane D from p23 now buys conflicts.** P:134. Merging p21 with p23 already conflicts in STATUS.md, USING.md, the 1.7.0 notes and `emulator.py`; p22 with p23 in USING.md and
`emulator.py`; p21 with p22 in USING.md and two more [R]. A lane that rewrites the same texts makes each worse. Change: D starts from main when 22 and 23 are merged,
and adds rewind after 21. Only the notes' new sections can be drafted now, in a file of their own.

**S8. Lane T starts now, except for one file.** P:131-133. p23 edits `tools/clone_check.sh` (9 lines), so do that part from p23 or after its merge. p25 edits `mkrelease.sh` (2 lines) and
`release_check.py` (67 lines) [R]; that conflict is p25's to solve after the release, as P:124 says. p21 and p22 touch no file of lane T [R].

**S9. Test apps: record is not enough.** P:101, 128. Hashes are recorded at step 3 but nothing compares them later, and the PC gets its eight files separately. Change: build them from main
just before step 3, keep one sums file, and check it on the PC before the clone run (`runs/p17/pc13/clone.sh` already does this with its payload).

## Nits
- **N1.** P:111 "nothing named v1.7.0" is not true: P1 holds version 1.7.0 and its notes. Say "no tag and no release".
- **N2.** P:47: add `--signer-workflow GuyShtainer/libazahar-py/.github/workflows/host-bin.yml` to the attestation check, and check that each zip's SOURCE.md names P1.
- **N3.** P:13: measure the 37 again after the rewrite, before it is used as a gate.
- **N4.** P:54, 103: the draft was compared byte for byte, so step 13 needs only install and quickstart.
- **N5.** After the rewrite, run the push check at each merge and record commit, so that a new private word does not cost a second rewrite.
- **N6.** P:116: step 9 could run the way back once on the Mac (`git checkout v1.6.0 && sh tools/fetch.sh --host --force`, then quickstart). It is the only promised path nobody has tried.

## The seven questions
1. **Wrong but green?** *Wrong core:* no, hash pins catch it; the risk is testing on the dev core (S3). *Phase 25:* caught by P:126; phase 26 is not (S1). *Private word:* the push check covers
   it, and it is red today. *Stale test apps:* possible (S9). *Old host zip:* no, `release_check.py:199-216` compares the zip's commit with `host/` and the Makefile [C].
   The real false greens are B2 (skipped fixture) and B3 (wrong source line); B4 lets a red result pass unseen.
2. **Carry-over.** Enough. All five proofs in section 2 were run again and pass [R]; the source diff is empty on main and p20 to p22, and only `test-linux.yml` on p23. That exception is sound. Files found before
   publishing: only with B1's change. After a step back to 1.6.0: yes, every file is on that page and `--host --force` replaces the host [C], not tried (N6).
3. See above.
4. **Order.** Nothing is repeated once `REL_TAG` moves in step 7. Step 3 may also run before step 2: the trees differ by one line of one report. 3 beside 4 and 9 beside 10 are right. Step 6
   may start as soon as P1 is pushed.
5. **Lanes.** T yes, but for one file (S8); D not yet (S7).
6. **Tests.** Sized well. Overkill: the fixture in step 13, and the fallback case if the fallback goes. Unproven: the fixture on the Mac (B2), the step back (N6), an install from `main` between the push and publishing (B1).
7. **Guy's words.** Asked at the right moments, and telling him before the rewrite is right. The scripts do not enforce either (B4).

## Not checked
The PC and GitHub (origin/main is as last fetched). Check 13's key-byte scan. That the rewrite gives equal ids for shared commits: a conclusion, for the rehearsal to prove.
