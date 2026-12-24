# Phase 24 plan: release v1.7.0 (phases 20 to 23 for users)

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-24 | opus planner (laz-2400) | First draft. Read at main e5906fa5 and the branch tips of that hour. |
| 2 | 2026-12-24 | the same planner | The one revision, from `docs/reviews/p24-review.md` (4 blockers, 9 should, 6 nits, all applied). Read at main 620f0476: phases 20, 22 and 23 are merged, 21 is not. |

**In short:** the core is the one v1.6.0 shipped, so its files are carried over byte for byte and nothing about it is built or
gated again. New are the two host zips, SOURCE.md, SHA256SUMS and the Python layer. ABI stays 11. Guy is asked twice: once for
the push, once for publishing. The files named `runs/p24/...` do not exist yet; section 9 makes them from `runs/p17/`.

## 1. Exit gate
1. `release_check.py runs/release/v1.7.0 --inherit v1.6.0 --pre-push`: every check PASS except check 12, which may fail only on
   the accepted history hits. They were 37 before the rewrite of step 2; they are listed again after it (`runs/p24/accepted-12.txt`),
   and a hit that is not one of the 37 is read, not counted in. Check 13 (key bytes in history) has 0 hits.
2. The full suite is green once on the Mac and once on the PC, both on the released core (steps 3 and 9).
3. The state fixture of v1.6.0 **passed, 0 skipped**, on the Mac and on the PC, each with its own system's fixture (step 9).
4. `release-legal-audit` says SHIPPABLE twice: the source before the push, the staged files before publishing.
5. The downloaded draft equals the staged 14 files. After publishing, install and quickstart from GitHub work on the Mac and the PC.
6. Nothing of phase 25 or 26 is in the tag (section 8).

## 2. What is re-used from v1.6.0, and the proof
Ten files go into `runs/release/v1.7.0` unchanged: both core zips, `NOTICES.md`, `NOTICES-windows-x64.md`,
`libazahar-py-core-build-v1.6.0.tar.gz`, the Azahar, OpenSSL, system-archive and mingw source archives, `testapp.3dsx`.

| Proof | Command | Pass |
|---|---|---|
| v1.6.0's list is the published one | `shasum -a 256 runs/release/v1.6.0/SHA256SUMS` | `fa67c53c...e0b6ce` (pinned whole in the tools) |
| The files are the listed ones | `cd runs/release/v1.6.0 && shasum -a 256 -c --quiet SHA256SUMS` | rc 0 (it was, today) |
| The core inside the zips | `unzip -p <zip> <core file> \| shasum -a 256` | Mac `0451569e...b55c44`, Windows `ffc7e9fd...439490` |
| The source still matches the binary | `git diff --quiet v1.6.0 HEAD -- core NOTICES.md $(cat tools/build-files.txt) ':!.github/workflows/test-linux.yml'` | rc 0 (it is, on main) |
| The build archive is the tag's | `git archive --format=tar.gz --prefix=libazahar-py-core-build/ v1.6.0 $(cat tools/build-files.txt) \| shasum -a 256` | `777b23f7...f2bae9c0` (it is, today) |

`test-linux.yml` is left out because phase 23 added a word to its list of optional inputs; it builds no released file.
**The test app** is v1.0.0's file, so SOURCE.md keeps v1.6.0's sentence: its source is `testapp/` at the tag **v1.0.0**, never v1.7.0.
**Trap:** `build-core/azahar_lazpy_libretro.dylib` in the main checkout is a dev build (`35053e45...`), not the released core, and
tests take it by default. Every run of this plan sets `LAZ_CORE` to `runs/p24/core/azahar_lazpy_libretro.dylib`, unpacked from the zip.
Zipping the cores again, as before, would give the same binary new hashes and a SOURCE.md that calls it new.

## 3. Order, who, command, gate
Main = the main session. Every Mac run takes `sh tools/maclock.sh wait <lane>`, every PC run `D:/lazpy/p8/pc.lock`.

| # | What | Who | Command | Gate |
|---|---|---|---|---|
| 0 | Lanes T1, T2 (tools) and D (texts) | sonnet, 3 | brief `docs/briefs/p24-lanes.md` | planted faults RED, self-tests pass, docs_check rc 0 |
| 1 | Phase 21 on main after its as-built review; T1, T2, D merged; test apps built and summed (section 9) | main | handoff; `runs/p24/merged.txt` holds the tip of each merge | items 2000, 2100, 2200, 2300 closed; the merge-list gate of section 8 |
| 2 | **Tell Guy, then take a private word out of unpushed history** (below) | main, no lane on `main` writing | `bash runs/p24/rewrite.sh` | `git diff <old> <new>` is that one line; `pushcheck.py`: no FAIL line |
| 3 | The one full suite on the joined main, in parallel parts; `make && make build/mic-gate` first | main | `bash runs/p24/suite.sh` (sets all four cores and prints their hashes) | 0 failed; skips only for listed reasons. A timing test that fails on a busy Mac is repeated alone at load under 10; never loosen a bound |
| 4 | Source audit, `v1.6.0..HEAD` | release-legal-audit (opus) | brief `runs/p24/audit-source.md` | SHIPPABLE |
| 5 | **Guy's first word: push.** Then P1 | Guy, main | `bash runs/p24/push.sh p1` (needs `word-push`; key scan, push check and push in one command) | 0 hits, no FAIL, origin/main = HEAD |
| 6 | Host zips from P1's commit, as soon as P1 is up | main, GitHub | `gh workflow run host-bin.yml --ref main`, then `gh run download <id> -D runs/p24/host` | both zips there; each zip's SOURCE.md names P1; `gh attestation verify <zip> -R GuyShtainer/libazahar-py --signer-workflow GuyShtainer/libazahar-py/.github/workflows/host-bin.yml` passes |
| 7 | `REL_TAG`, `REL_TAG_PREV` and both host hashes move together in `tools/fetch.sh`; "tested" in the notes and STATUS from step 3. This commit is P2, not pushed yet | main | `python3 -I runs/p24/pins.py` | `git diff --quiet <P1> HEAD -- host Makefile` rc 0 |
| 8 | Stage, then the release check in a fresh clone | main | `sh tools/mkrelease.sh --inherit v1.6.0 --host-artifact-win runs/p24/host/host-win64 --host-artifact-mac runs/p24/host/host-macos --out runs/release/v1.7.0`; `sh runs/p24/pre.sh` | exit gate 1; 14 files; `pre.ok` written |
| 9 | Fresh installs from the staged files, and the way back once | main | section 6 | exit gates 2 and 3; `install.ok` has both machines |
| 10 | Audit of the staged files and the diff P1..P2 | release-legal-audit (opus) | brief `runs/p24/audit-assets.md` | SHIPPABLE; main writes `audit.ok` |
| 11 | **Guy's second word: publish.** Push P2, tag, draft, download, compare | Guy, main | `bash runs/p24/push.sh p2 && bash runs/p24/publish.sh draft` | "draft ok: 14 files equal" |
| 12 | Make it public, **at once after 11** | main | `bash runs/p24/publish.sh go` | `v1.7.0 false false 14` |
| 13 | Install and quickstart from GitHub on both machines | main | section 6 | quickstart ok |
| 14 | "Published" texts (P3), push, tell the users, close item 2400, clean up with ClearCache | main | `runs/p24/p3.py`, `push.sh p3` | docs_check rc 0; test-windows green |

Steps 3 and 4 run side by side, and so do 9 and 10. Step 3 may also run before step 2: the trees differ by one line of one report.
A fix in `host/` or the Makefile after step 6 repeats 6 to 10. A fix in Python repeats the tests of the changed files, 8, the PC run
of 9 and a look at the diff by the auditor. No commit between 8 and the tag: it would void the three ok files.
**Why 7 moves the tag and nothing earlier does:** README installs from `main`. With `REL_TAG=v1.7.0` in P1, `fetch.sh` would ask for a page that is
not public until step 12. Between P1 and P2 a user of `main` gets the new Python with v1.6.0's prebuilt host. That works: ABI 11, and since v1.6.0 only
the Makefile, `azh_pure.h`, `memtype.c` and `vk.c` changed under the host (the faster pictures on Windows). From `push.sh p2` to `go`, minutes, `fetch.sh`
from `main` finds no core and no host; there is no fallback for it, on purpose (a new fallback and its test would cover those minutes only).

### Step 2: the rewrite
`pushcheck.py` over `origin/main..main` fails on one commit, 986afbdd: line 2 of `docs/reviews/p20-s0-report.md` holds a home path and a private word.
The file is one blob (`a5b75330...`) with one commit in all history, in no tag and on no remote. 208 commits on main are unpushed; the 168 after it get new ids.
1. **When:** after step 1, before the audit, with nothing of phase 21 to 24 open. **Guy is told before it runs**; it needs no push and can be undone.
2. **Refuse first** unless: the tree is clean, the blob is that id, the gates of section 8 pass.
3. **What:** a scratch clone (`git clone --no-local`, as `runs/p9/p1-rewrite.sh`), `git branch -f pushedbase 20920c5b`, then `git filter-repo --force --preserve-commit-hashes
   --prune-empty never --prune-degenerate never --refs main ^pushedbase` with a blob callback that acts on that one original id and replaces **line 2, by number**, by a neutral
   line. No word list; the word is never typed or printed. The three extra flags stop filter-repo from editing messages or dropping commits, which could make ids differ between runs.
4. **Install:** `git update-ref refs/backup/p24/main main`, fetch the new tip, `git reset --keep <new tip>`. Then commit the map, `docs/commit-map-g24.tsv`. The about 65 files
   that name an unpushed id are not edited; the map covers them. New ids in `runs/p24/merged.txt` come from the map.
5. **Undo:** `git reset --keep refs/backup/p24/main`, until step 5's push. Never push with `--all` or `--mirror`: `refs/backup/` holds the word.
6. **From then on** `pushcheck.py` runs at every merge and record commit on main, so a new private word does not cost a second rewrite.

**The branches of phases 25 and 26** (p25, p25-b, p25-e, p26-d, p26-s, p26-t today) were made from the old history and keep working on it. Until they are rewritten nothing
of them is merged or cherry-picked into main, nor main into them; a slip brings 986afbdd back and the push check fails again. They are rewritten once, when phase 25's lanes
are in p25 and before p25 meets main: all branches that still live in one run, same script, **same fixed base 20920c5b** even though origin/main has moved.
**Rehearsal, before step 2,** in a scratch clone: rewrite main alone and p25 alone, and compare the new ids of **all** shared commits after 986afbdd (26 today). Equal: go.
**Not equal:** main is not rewritten alone. All branches of `git branch --contains 986afbdd` go through one filter-repo run together with main, at a moment when every lane has
committed and none is writing; each gets a backup ref, then `git reset --keep` in each worktree. That needs a pause of phases 25 and 26, so it is agreed with them first.
Also changed by the rewrite: ancestor checks (new ids from the map), ids in `runs/` logs and old briefs, trees on the PC made from an old id.

## 4. Version bump: every place
Lane D changes them, except those marked. Line numbers are of main 620f0476 and will move, so the gate is the grep below.

| File | Change | When |
|---|---|---|
| `pyproject.toml:7`, `python/libazahar/__init__.py:18` | 1.7.0 | D |
| `tools/fetch.sh` :59, :61, :76-77; comments :28, :31, :60, :69 | `REL_TAG=v1.7.0`, `REL_TAG_PREV=v1.6.0`, two host hashes, together. The core pins :67-68, :73-74 do not move | **step 7 only** |
| `README.md` :10, :13, :26 | "1.7.0 in preparation", then "latest" (P3) | D, P3 |
| `STATUS.md` :3, :12, :277 and the Windows speed line | "New on `main`, not released" becomes "New in 1.7.0"; the published line | D, P3 |
| `docs/USING.md` :20-25, each "not released yet", each "on `main`" | "new in 1.7.0"; sections 12h to 12n | D |
| `docs/release-notes/v1.7.0.md` | drop "(not yet released)"; see below | D, step 7 |
| `docs/CI.md:57`, `examples/ci/macos.yml:27` | v1.7.0: the tag must exist first | P3 |
| `docs/storage/in-use.tsv` | rows for `runs/p24` and `runs/release/v1.7.0`; `runs/p17` may go at the end | main |

Not changed: `host/azhost.h` and `python/libazahar/_abi.py` (ABI 11), `core/PIN` (`LAZPY_REV=5`), history lines about v1.6.0.
Gate: `git grep -n "1\.6\.0" -- README.md STATUS.md docs/USING.md docs/CI.md examples pyproject.toml python tools/fetch.sh` leaves history
lines and the core's origin only, and `git grep -n "not released\|not yet released" -- README.md STATUS.md docs/USING.md docs/release-notes/v1.7.0.md` leaves none.

**The notes as drafted fail release_check.** They lack the debugger and v1.6.0's sections Windows, macOS, Assets, Licence and source, Homebrew only, Install. They say "key" for a
button, which check 15 refuses: write "button". The check's sentence "No Windows speed figures." becomes "No Windows speed figures except the cost of pictures." in the tool,
STATUS.md and the notes, because 1.7.0 does give that one.

## 5. Legal audit: what is new
- **Files (phase 23):** the refusal is exactly "`<file>` is encrypted. libazahar runs unencrypted homebrew only."; the core's own text never reaches a
  user; the ticket is stepped over, not parsed; the words of `docs/research/legal-phase-23-26.md` section 6 in help, errors, docs and notes; STATUS.md's
  `.cia` line; patches and examples made from our own test app only; "written from public format descriptions", never "clean room"; no `.cia` in git.
- **Debugger (22):** capstone is an optional extra, named, never shipped; the GDB server listens on 127.0.0.1 only; `tests/data/gdb-next.txt` holds no path.
- **Recording and rewind (20, 21):** the user's own ffmpeg, never fetched or shipped; rewind files stay in the work folder.
- **Assets:** ten files equal to v1.6.0's; SOURCE.md names v1.0.0 as the test app's source; no home path in the host zips; the credits still cover them.
- The auditor reads only, never opens the key headers under `dl/azahar-src/`, prints no core bytes and no private word. Any BLOCKER stops the release and goes to Guy.

## 6. Fresh install, on Guy's machines first
| Machine | When | Command | Pass |
|---|---|---|---|
| PC | step 9 | `clone_check.sh --no-build --release-base file://...` with v1.7.0 staged, as `runs/p17/pc13/clone.sh`; full suite, the two three-copy pool tests deselected; `--fixture` = the PC's own win32 fixture of v1.6.0; `--p16-apps` holds nine files; `runs/p24/apps/sums.txt` checked first | rc 0, 0 failed, skips_check 0 problems, `test_release_fixture.py` passed (v1.6.0: 26 minutes) |
| Mac | step 9 | the same with `--fixture runs/release-fixtures/v1.6.0` and `--tests` for `test_p20_live.py`, `test_p20_split_live.py`, `test_p21_live.py`, `test_p22_live.py`, `test_p23_live.py`, `test_release_fixture.py` | rc 0, 0 failed, every named file has a pass, the fixture 0 skipped |
| Mac | step 9, last, in that clone | the way back, `LAZ_RELEASE_BASE` unset: `git checkout v1.6.0 && sh tools/fetch.sh --host --force && .venv/bin/python examples/quickstart.py` | quickstart ok |
| Both | step 13 | `clone_check.sh --no-build --until quickstart --repo https://github.com/GuyShtainer/libazahar-py.git --branch v1.7.0` | quickstart ok |

The PC's shared install is not touched (Guy: leave it). The PC runs two emulator copies at most, with 5 GB RAM and 8 GB commit free; no restart without asking.
**GitHub's machines are optional:** test-windows, test-windows-live and one dispatch each of macos-live and test-linux run at P1. One retry, then "not run" goes into
the item. Read the summary line: these jobs are green even when a test fails. Only `host-bin.yml` is needed. If its Mac runner does not start after one retry, the Mac zip is
built here, from P1 in a fresh clone with that job's steps, and staged with `--host-mac-local`: SOURCE.md and the notes then say it has no attestation, and Guy hears it with the second question.

## 7. Guy's two words, and the way back
1. **Push** (step 5): "The audit is clean. May I push main to GitHub?" It covers P1 and fixes to P1: no tag and no release.
2. **Publish** (step 11): "The files are ready and tested. May I publish 1.7.0?" It covers P2, the tag, the release and P3.

**The scripts refuse without them.** `runs/p24/word-push` and `runs/p24/word-publish` hold Guy's words, date and time. Main writes each only after his own answer in the main session;
a yes passed on by another session or agent does not count. `push.sh p1` needs the first; `push.sh p2`, `p3` and both `publish.sh` commands need the second; any other argument is refused.
The files stop a slip; they are no proof of the word. `publish.sh draft` and `go` also need `pre.ok`, `install.ok` (a line for the Mac and one for the PC) and `audit.ok`,
all three for the same HEAD and the same digest of SHA256SUMS. `pre.sh` writes `pre.ok` only when exit gate 1 holds, and removes an old one first.

After publishing, files are never swapped and the tag never moves.
- **A fault:** `gh release edit v1.6.0 -R GuyShtainer/libazahar-py --latest` and a warning as the first line of 1.7.0's notes, both on Guy's word; the fix is 1.7.1.
- **Users go back** with the command of section 6. The core is the same, so nothing else is fetched. States: same core and ABI.
- **A legal or privacy find:** ask Guy at once; on his word `gh release edit v1.7.0 -R GuyShtainer/libazahar-py --draft=true`. What was downloaded or pushed stays out.
- **Before step 12** the draft can simply be deleted; the pushed tag only on Guy's word.

## 8. Apart: what 1.7.0 must not carry
- **p25:** ABI 12, new host files (`controls.c`, `controls.h`, `controlsev.c`), a changed test app; the next core (`core/PIN`, `core/EXPORTS`, new patches, build scripts), and its own
  edits of `mkrelease.sh` and `release_check.py`. Those clash with lane T1; p25 solves it when it meets main, after the release.
- **Phase 26:** Python and the test app, so no mark of phase 25 would show it. Its docs, and phase 25's, on main are text and may stay.
- **Merge-list gate, before step 2:** with `T` = the tips in `runs/p24/merged.txt` (p20 a9d95c22, p22 7ef21f06, p23 8222c7a1, then p21, T1, T2, D), `git rev-list 20920c5b..main --not $T` and the same
  with `--first-parent` give the same list. Tried today: 0 differences; 41 when p22 was left out. It finds an unlisted merge, not a cherry-pick; the marks below help there.
- **Marks, inside `rewrite.sh`, `push.sh` and `publish.sh`:** `grep -q "AZH_ABI_VERSION 11" host/azhost.h`, `grep -qx LAZPY_REV=5 core/PIN`, no `host/controls.c`, no `core/EXPORTS`,
  `git diff --quiet v1.6.0 HEAD -- testapp`, and section 2's source diff is empty.

## 9. What is made beforehand
1. **Lanes T1, T2 and D:** `docs/briefs/p24-lanes.md`. T1 and T2 can start now. D starts now with the version files, README and notes; STATUS.md and USING.md after phase 21 is on main.
2. **Main, `runs/p24/`,** with the version in one variable: `rewrite.sh` and its rehearsal, `suite.sh`, `push.sh`, `pins.py`, `pre.sh`, `publish.sh`, `p3.py`, both audit briefs, the clone wrappers that write `install.ok`.
   - `suite.sh`: `LAZ_CORE` = `runs/p24/core/...`, `LAZ_CORE_OLD` = `runs/p9/core-lazpy2/...`, `LAZ_CORE_OLD4` = `runs/p16/core-lazpy4/...`, `LAZ_STOCK_CORE` = `dl/azahar/azahar_libretro.dylib`; it stops if one is missing.
   - `pre.sh`: its clone's bundle holds main **and the tag v1.6.0**; the private words go in from their file on stdin, unprinted; it still runs `make`. No `build-core` is linked: in carry mode the check reads the core from the staged zip.
3. **Test apps, just before step 3,** from main's tree only: `make testapp testapp-tone testapp-probe testapp-camnfc testapp-uds testapp-sdopen testapp-files`, copied to `runs/p24/apps/` with one `sums.txt`.
   Steps 3 and 9 check it, the PC too. An app built on p25 is wrong and looks the same.

## 10. Test plan
| Behaviour | Input | Tool | Pass |
|---|---|---|---|
| The core is v1.6.0's, the test app's source v1.0.0 | the staged files | release_check | hashes equal section 2; the sentence is there |
| The new checks can fail | stand-in files with one fault each (brief, T1) | release_check `--self-test` | each RED |
| A clone run cannot be green with nothing tested | junit files with a named test missing or skipped; a fixture of the other system | `skips_check.py --self-test`, `test_clone_check.py` | each RED |
| The rewrite moves nothing else | rehearsal clones of main and p25 | `rewrite.sh` | one line differs; shared ids equal |
| No push or publishing without word and ok files | each file missing once, one ok file with another HEAD, argument `p4` | `push.sh`, `publish.sh` with `DRY=1` (checks only, runs no git push and no gh) | each refused |
| The joined code works | full suite, released core, Mac | step 3 | 0 failed |
| The released host works on Windows, from the README; v1.6.0's states load | staged files, full suite, win32 fixture, PC | step 9 | 0 failed, the fixture passed |
| The released host works on the Mac; v1.6.0's states load | staged files, live tests of 20 to 23, darwin fixture | step 9 | 0 failed, the fixture passed |
| A user can go back | the Mac clone of step 9 | section 6 | quickstart ok |
| The public page gives the same files | the draft's download; one install per machine | `publish.sh`, step 13 | equal; quickstart ok |

**Size.** One full run per machine, since Windows runs a different host build; the Mac's second run is short because its Python and source were just tested in full. **v1.6.0 ran these and 1.7.0 does not:**
both core builds, gate_f2, gate_c, gate_p16_c, the 40-row end-to-end run, separate camera, tag and wireless rounds, a new state fixture, the soak and leak runs (all judge the core,
which is the same file, and the full suite still boots it); the Mac build-route clone (`pre.sh` runs `make` in a fresh clone); both imitations of GitHub's runners (they serve optional
machines); the second full PC run from GitHub (same bytes as the draft). The common path, install and run, is tested most; the planted faults are cheap and need no emulator.
