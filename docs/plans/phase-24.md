# Phase 24 plan: release v1.7.0 (phases 20 to 23 for users)

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-24 | opus planner (laz-2400) | First draft. Read at main e5906fa5, p20 a9d95c22, p21 c846cc9b, p22 7ef21f06, p23 40c3e5fe, p25 c80e9036. |

**In short:** the core is the one v1.6.0 shipped, so its files are carried over byte for byte and nothing about it is built or
gated again. New are the two host zips, SOURCE.md, SHA256SUMS and the Python layer. ABI stays 11. Guy is asked twice: once for
the push, once for publishing. Scripts named `runs/p24/...` do not exist yet; section 9 makes them from `runs/p17/`.

## 1. Exit gate
1. `release_check.py runs/release/v1.7.0 --inherit v1.6.0 --pre-push`: every check PASS except check 12, which may fail only on
   the 37 accepted history hits. Check 13 (key bytes in history) has 0 hits.
2. The full suite is green once on the Mac and once on the PC, both on the released core (section 3, step 3 and step 9).
3. `release-legal-audit` says SHIPPABLE twice: the source before the push, the staged files before publishing.
4. The downloaded draft equals the staged 14 files. After publishing, a fresh install from GitHub works on the Mac and the PC.
5. Nothing of phase 25 or 26 is in the tag (section 8).

## 2. What is re-used from v1.6.0, and the proof
Ten files go into `runs/release/v1.7.0` unchanged: both core zips, `NOTICES.md`, `NOTICES-windows-x64.md`,
`libazahar-py-core-build-v1.6.0.tar.gz`, the Azahar, OpenSSL, system-archive and mingw source archives, `testapp.3dsx`.

| Proof | Command | Pass |
|---|---|---|
| v1.6.0's list is the published one | `shasum -a 256 runs/release/v1.6.0/SHA256SUMS` | `fa67c53c...e0b6ce` (pinned whole in release_check) |
| The files are the listed ones | `cd runs/release/v1.6.0 && shasum -a 256 -c --quiet SHA256SUMS` | rc 0 (it was, today) |
| The core inside the zips | `unzip -p <zip> <core file> \| shasum -a 256` | Mac `0451569e...b55c44`, Windows `ffc7e9fd...439490` |
| The source still matches the binary | `git diff --quiet v1.6.0 HEAD -- core NOTICES.md $(cat tools/build-files.txt) ':!.github/workflows/test-linux.yml'` | rc 0 (it is on main and p20 to p23) |
| The build archive is the tag's | `git archive --format=tar.gz --prefix=libazahar-py-core-build/ v1.6.0 $(cat tools/build-files.txt) \| shasum -a 256` | `777b23f7...f2bae9c0` (it is, today) |

`test-linux.yml` is left out because lane p23-l adds one word to its list of optional inputs; it builds no released file.
**Trap:** `build-core/azahar_lazpy_libretro.dylib` in the main checkout is a dev build (`35053e45...`), not the released core, and
tests take it by default. Every run of this plan sets `LAZ_CORE` to `runs/p24/core/azahar_lazpy_libretro.dylib`, unpacked from the zip.
Zipping the cores again, as before, would give the same binary new hashes and a SOURCE.md that calls it new.

## 3. Order, who, command, gate
Main = the main session. Every Mac run takes `sh tools/maclock.sh wait <lane>`, every PC run `D:/lazpy/p8/pc.lock`.

| # | What | Who | Command | Gate |
|---|---|---|---|---|
| 0 | Lanes T (tools) and D (texts), section 9; can start now | sonnet, 2 | briefs `docs/briefs/p24-tools.md`, `p24-docs.md` | plants RED, `release_check.py --self-test` passes, docs_check rc 0 |
| 1 | Phases 20, 22, 23, then 21 with its as-built review, are on main; T and D merged | main | handoff steps 1 to 4 | items 2000, 2100, 2200, 2300 closed; p20's rerun ended "1 failed, 18 passed" and does not merge before the cause is known |
| 2 | **Take a private word out of unpushed history** (below) | main, no lane writing | `runs/p24/rewrite.sh` | `pushcheck.py`: no FAIL line |
| 3 | The one full suite on the joined main, after phase 21, in parallel parts; `make && make build/mic-gate` first | main | `LAZ_CORE=... bash runs/p24/suite.sh` | 0 failed; skips only for listed reasons. A timing test that fails on a busy Mac is repeated alone at load under 10; never loosen a bound |
| 4 | Source audit, `v1.6.0..HEAD` | release-legal-audit (opus) | brief `runs/p24/audit-source.md` | SHIPPABLE |
| 5 | **Guy's first word: push.** Then P1 | Guy, main | `bash runs/p24/push.sh p1` (key scan, push check and push in one command) | 0 hits, no FAIL, origin/main = HEAD |
| 6 | Host zips from P1's commit | main, GitHub | `gh workflow run host-bin.yml --ref main`, then `gh run download <id> -D runs/p24/host` | both zips there, `gh attestation verify <zip> -R GuyShtainer/libazahar-py` passes |
| 7 | Host pins into `tools/fetch.sh`, commit (this is P2, not pushed yet) | main | `python3 -I runs/p24/pins.py` | `git diff --quiet <P1> HEAD -- host Makefile` rc 0 |
| 8 | Stage, then the release check in a fresh clone | main | `sh tools/mkrelease.sh --inherit v1.6.0 --host-artifact-win runs/p24/host/host-win64 --host-artifact-mac runs/p24/host/host-macos --out runs/release/v1.7.0`; `sh runs/p24/pre.sh runs/p24/pre` | exit gate 1; 14 files |
| 9 | Fresh installs from the staged files | main | section 6 | exit gate 2 |
| 10 | Audit of the staged files and the diff P1..P2 | release-legal-audit (opus) | brief `runs/p24/audit-assets.md` | SHIPPABLE |
| 11 | **Guy's second word: publish.** Push P2, tag, draft, download, compare | Guy, main | `bash runs/p24/push.sh p2 && bash runs/p24/publish.sh draft` | "draft ok: 14 files equal" |
| 12 | Make it public | main | `bash runs/p24/publish.sh go` | `v1.7.0 false false 14` |
| 13 | Short install from GitHub on both machines | main | section 6 | quickstart ok, 0 failed |
| 14 | "Published" texts (P3), push, tell the users, close item 2400, clean up with ClearCache | main | `runs/p24/p3.py`, `push.sh p3` | docs_check rc 0; test-windows green |

Steps 3 and 4 run side by side, and so do 9 and 10. A fix in `host/` or the Makefile after step 6 repeats 6 to 10. A fix in Python
repeats the tests of the changed files, 8, the PC run of 9 and a look at the diff by the auditor. No commit between 8 and the tag.

**Step 2, found today.** `pushcheck.py` over `origin/main..main` fails: commit 986afbdd (`docs/reviews/p20-s0-report.md`, line 2) holds
a home path and a private word. Editing the file is not enough, the commit itself would be pushed. All of p20 to p23, p25 and
their lanes contain it. So `runs/p9/p1-rewrite.sh` is adapted: `git filter-repo` in a scratch clone over the unpushed
commits of main **and every branch still open (p25 above all, or its merge brings the commit back)**, the word list kept outside
the repo, the old tips under `refs/backup/`, the map in `docs/commit-map-g24.tsv`. The trees must differ in that file and the mapped ids only.

## 4. Version bump: every place
Lane D changes them, `runs/p24/p3.py` those marked P3. Line numbers are main's of today and will move, so the gate is the grep below.

| File | Change |
|---|---|
| `pyproject.toml:7`, `python/libazahar/__init__.py:13` | 1.7.0 |
| `tools/fetch.sh` :59, :61, :76-77 | `REL_TAG=v1.7.0`, `REL_TAG_PREV=v1.6.0`, two host hashes (step 7). The core pins :67-68, :73-74 do not move; comments :28, :31, :69 and "no fallback for either zip" say that the cores fall back to v1.6.0 |
| `README.md` :10, :13, :26 | "1.7.0 in preparation", then "latest" (P3) |
| `STATUS.md` :3, :11 | the section "New on `main`, not released" becomes "New in 1.7.0"; the published line is P3 |
| `docs/USING.md` :20-25 and each "not released yet" | "new in 1.7.0"; sections 12k, 12l (debugger), 12m (files), 12n (rewind) |
| `docs/release-notes/v1.7.0.md` | drop "(not yet released)"; see below |
| `docs/CI.md:57`, `examples/ci/macos.yml:27` | v1.7.0 (P3: the tag must exist first) |
| `docs/storage/in-use.tsv` | rows for `runs/p24` and `runs/release/v1.7.0`; `runs/p17` may go at the end |

Not changed: `host/azhost.h:10` and `python/libazahar/_abi.py:68` (ABI 11), `core/PIN` (`LAZPY_REV=5`), history lines about v1.6.0.
Gate: `git grep -n "1\.6\.0" -- README.md STATUS.md docs/USING.md docs/CI.md examples pyproject.toml python tools/fetch.sh` leaves history
lines and the core's origin only, and `git grep -n "not released" -- README.md STATUS.md docs/USING.md` leaves none about 1.7.0.

**The notes as drafted fail release_check.** They lack the debugger (p22 added nothing) and v1.6.0's sections Windows, macOS, Assets, Licence and
source, Homebrew only, Install. They say "key" for a button, which check 15 refuses: write "button". "Tested" must be written
again from step 3's results. STATUS.md on p20 to p23 dropped the sentence "No Windows speed figures.", which the check demands, because 1.7.0
does give one: the cost of pictures. The check changes to "No Windows speed figures except the cost of pictures." in STATUS.md and the notes.

## 5. Legal audit: what is new
- **Files (phase 23):** the refusal is exactly "`<file>` is encrypted. libazahar runs unencrypted homebrew only."; the core's own text never reaches a
  user; the ticket is stepped over, not parsed; the words of `docs/research/legal-phase-23-26.md` section 6 in help, errors, docs and notes; STATUS.md's
  `.cia` line; patches and examples made from our own test app only; "written from public format descriptions", never "clean room"; no `.cia` in git.
- **Debugger (22):** capstone is an optional extra, named, never shipped; the GDB server listens on 127.0.0.1 only; `tests/data/gdb-next.txt` holds no path.
- **Recording and rewind (20, 21):** the user's own ffmpeg, never fetched or shipped; rewind files stay in the work folder.
- **Assets:** ten files equal to v1.6.0's; no home path in the host zips; the credits still cover them (no new linked code).
- The auditor reads only, never opens the key headers under `dl/azahar-src/`, prints no core bytes and no private word. Any BLOCKER stops the release and goes to Guy.

## 6. Fresh install, on Guy's machines first
| Machine | When | Command | Pass |
|---|---|---|---|
| PC | step 9 | `clone_check.sh --no-build --release-base file://...` with v1.7.0 staged, as `runs/p17/pc13/clone.sh`; full suite, the two three-copy pool tests deselected; `--p16-apps` holds the eight files p23 asks for | rc 0, 0 failed, skips_check 0 problems (v1.6.0: 26 minutes) |
| Mac | step 9 | the same with `--tests` (lane T): the live files of phases 20 to 23 and `test_release_fixture.py` | rc 0, 0 failed |
| Both | step 13 | the same from `https://github.com/GuyShtainer/libazahar-py.git --branch v1.7.0`, no `--release-base`, `--tests tests/python/test_release_fixture.py` | quickstart ok, 0 failed |

The PC's shared install is not touched (Guy: leave it). The PC runs two emulator copies at most, with 5 GB RAM and 8 GB commit free; no restart without asking.
**GitHub's machines are optional:** test-windows, test-windows-live and one dispatch each of macos-live and test-linux run at P1. One retry, then "not run" goes
into the item. Read the summary line: these jobs are green even when a test fails. Only `host-bin.yml` is needed. If its Mac runner does not start after
one retry, the Mac zip is built here with that job's steps and the notes say it has no attestation; Guy hears it with the second question.

## 7. Guy's two words, and the way back
1. **Push** (step 5): "The audit is clean. May I push main to GitHub?" It covers P1 and fixes to P1, nothing named v1.7.0. The rewrite of step 2 is told to him before it runs.
2. **Publish** (step 11): "The files are ready and tested. May I publish 1.7.0?" It covers P2, the tag, the release and P3. A yes passed on by another session or agent does not count.

After publishing, files are never swapped and the tag never moves.
- **A fault:** `gh release edit v1.6.0 -R GuyShtainer/libazahar-py --latest` and a warning as the first line of 1.7.0's notes, both on Guy's word; the fix is 1.7.1.
- **Users go back** with `git checkout v1.6.0 && sh tools/fetch.sh --host --force`. The core is the same, so nothing else is fetched. States: same core and ABI.
- **A legal or privacy find:** ask Guy at once; on his word `gh release edit v1.7.0 -R GuyShtainer/libazahar-py --draft=true`. What was downloaded or pushed stays out.
- **Before step 12** the draft can simply be deleted; the pushed tag only on Guy's word.

## 8. Apart: what phase 25's branch changes and 1.7.0 must not carry
- **p25:** ABI 12 (`host/azhost.h`, `_abi.py`), new `host/controls.c`, `controls.h`, `controlsev.c`, changes in `host/api.c`, `core.c`, `state.c`, `pins.h`, `azhost_main.c`,
  `libazhost.exports`, `_host.py`, a changed test app, `tests/host/test_abi12.c`.
- **p25-a:** the next core: `core/PIN`, `core/EXPORTS`, patches 0005 and 0026, `tools/build-core*.sh`, `tools/build-files.txt`, `core-win64.yml`, and its own edits of
  `mkrelease.sh` and `release_check.py`. These clash with lane T: merge main into p25 after the release.
- Phase 26's lane D may be built from main; it is not merged before the tag. The docs of phases 25 and 26 on main are text and may stay.
- **Gate, inside `push.sh` and `publish.sh`:** `grep -q "AZH_ABI_VERSION 11" host/azhost.h`, `grep -qx LAZPY_REV=5 core/PIN`, no `host/controls.c`, no `core/EXPORTS`, and section 2's diff is empty.
  Before step 2 also: `git merge-base --is-ancestor c175de1b main` and the same with `0f07b384` both fail (after it, the new ids from the map).
- Test apps in `build/` come from main's tree only; one built on p25 is wrong and looks the same. Record their hashes at step 3.

## 9. Apart: what can be done before the merges
1. **Lane T (tools), from main.** `mkrelease.sh` and `release_check.py` learn `--inherit v1.6.0`: ten files copied by checksum, SOURCE.md says "The same bytes as release v1.6.0
   (inherited, not rebuilt)", section 2's proofs become checks, and the checks of a core build (gate_f2, key blob, linkage, OpenSSL keg) give way to the hash. `fetch.sh`: cores fall back to
   `REL_TAG_PREV` (its `get` can do it already). `clone_check.sh`: `--tests FILES`. `host-bin.yml`: each zip's attestation needs only its own build. The speed sentence.
2. **Lane D (texts), from p23** (it holds p20): notes, STATUS, README, USING; the rewind part after phase 21 is merged.
3. **Main:** `runs/p24/` scripts with the version in one variable; both audit briefs; the released core unpacked and hashed; the old cores (stock, lazpy.2, lazpy.4), fixtures and test apps
   checked on both machines, `testapp-files.cia` and `.elf` included; skip-list lines for the new tests (files_app, capstone, GDB, ffmpeg); step 2's rewrite rehearsed in a scratch clone.

## 10. Test plan
| Behaviour | Input | Tool | Pass |
|---|---|---|---|
| The core is v1.6.0's | the staged files | release_check | hashes equal section 2 |
| The new checks can fail | a zip with one byte changed, a wrong sums file, a changed file in `core/`, a lazpy.6 name | release_check `--self-test` | each RED |
| Cores download before 1.7.0 is public | two local folders as release pages | `tests/fetch_fallback.sh`, one new case | "ok" |
| The joined code works | full suite, released core, Mac | step 3 | 0 failed |
| The released host works on Windows, from the README | staged files, full suite, PC | step 9 | 0 failed |
| The released host works on the Mac; v1.6.0's states load | staged files, live tests of 20 to 23, the fixture | step 9 | 0 failed |
| The public page gives the same files | the draft's download; one short install per machine | `publish.sh`, step 13 | equal; quickstart ok |

**Size.** One full run per machine, since Windows runs a different host build; the Mac's second run is short because its Python and source were just tested in full. **v1.6.0 ran these and 1.7.0 does not:**
both core builds, gate_f2, gate_c, gate_p16_c, the 40-row end-to-end run, separate camera, tag and wireless rounds, a new state fixture, the soak and leak runs (all judge the core,
which is the same file, and the full suite still boots it); the Mac build-route clone (`pre.sh` runs `make` in a fresh clone); both imitations of GitHub's runners (they serve optional
machines); the second full PC run from GitHub (same bytes as the draft). The common path, install and run, is tested most; the planted faults are cheap and need no emulator.
