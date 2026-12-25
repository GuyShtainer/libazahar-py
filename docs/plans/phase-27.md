# Phase 27 plan: release v1.8.0 (phases 25 and 26 for users)
| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-24 | opus planner (laz-2700) | First draft, from reading only. Read at main d913cfd0, p25 f3499138, p26 891524c5. |
| 1 | 2026-12-24 | opus planner (laz-2700) | The one revision, from `docs/reviews/p27-review.md` (go with changes): B1, S1 to S14, N1 to N8. Read at main 8b61cb0d, p25 80c8fe32, p26 5fbb500d. |

**In short:** the first new core since v1.6.0: lazpy.6 for both systems, host ABI 12, live protocol 9. The Mac core is built on Guy's Mac, the Windows core by the `core-win64` workflow. The Windows core can only be tested after a first push, so that push goes to a branch, `release-1.8.0`; `main` on GitHub moves only once 1.8.0 is public. Nothing is published before it is proven. Guy is asked twice. **[NV]** = not verified in the repo. `runs/p27/...` does not exist yet (section 9). Line numbers are of p25 80c8fe32. Every commit this plan names (C, P1, P2, P3, a core's `head=`) is one made **after** the history rewrite of phase 24.

## 1. Exit gate
1. Through `runs/p27/pre.sh` (it gives the private word list on stdin and works in a fresh clone): `release_check.py runs/release/v1.8.0 --inherit v1.0.0 --gate-f2 runs/p27/win/gate_f2.txt --pre-push`: all PASS, except check 12 on the accepted history hits (v1.6.0 had 37; 1.7.0's list after its rewrite is the new base). Check 13 (key bytes in history): 0 hits. 14 files.
2. Both cores come from the published source (section 4, checked by `runs/p27/source-check.sh`), and each has passed its own gates (steps 3, 4 and 8).
3. The full suite is green once per machine **on the core that ships**, `test_p25_live.py` and `test_p26_live.py` in it. A state of v1.6.0 loads on both systems: passed, 0 skipped.
4. `release-legal-audit` says SHIPPABLE twice: the source before the push, the staged files before publishing.
5. The downloaded draft equals the staged files. After publishing, install and quickstart from GitHub work on both machines.

## 2. What phases 25 and 26 prove, and when it carries over
A result belongs to one core file (its sha256) and one source tree. With `T` = the commit it was taken at and `C` = the release candidate of step 2:

| Result | Carried when | Void when |
|---|---|---|
| The Mac release core of phase 25 itself | the whole `build-core` folder is kept; `runs/p27/source-check.sh` passes for it: `head=` is an ancestor of C, `clean=yes`, the Mac list of section 4 is unchanged; it is no fault build and no dev build | `head=` is an id from before the history rewrite; one patch changed; a rebuild (another file, so another binary) |
| Its gate_f2 and old states | same sha256, and `git diff --name-only T C -- core host Makefile testapp tests/gate_f2.py tests/gate_c.py` names at most phase 26's `view=1` files in `testapp/` (ignored without the key) | another core file or host |
| Its end-to-end run | as above and `python/` unchanged. Phase 26 changes `python/`, so it runs again in step 4 | any change in `python/` |
| Host C tests, rows H and P, the fault runs, state crossing both ways (L6), drain | the tested files are the same: they judge source, not a binary | a change in those files |
| Phase 26's last full suite on the Mac | it ran **on that release core**, and `git diff --name-only T C -- core host Makefile testapp python tests` names only the two version files | it ran on the dev core, as `phase-26.md` section 5 says now |
| Every PC result on the PC's own core | never for the shipped DLL. `tools/pc/devcore-win64.sh` says "A dev helper, never a release path": other compiler set, no LTO, other OpenSSL | always |

**Request to phases 25 and 26, in this order:**
1. Lane N's sweep reports 0 gaps at the commit to build from, and the legal look at `core/patches` (section 7, first two points) is done. A licence line added later changes a patch sum and voids the core. The sweep at p25 80c8fe32: 36 patches, 0 gaps.
2. The history rewrite.
3. The Mac **release** core, from a rewritten commit that will be pushed. The lazpy.6 core that exists now is a dev build and is not it.
4. Keep the whole `build-core` folder, moved or copied with `cp -Rp`: `tests/gate_f2.py:198-231` reads `build.exit`, `CMakeCache.txt` (older than the core), the `.o.d` files and `link.txt`, and a plain copy gives new file times. Keep the OpenSSL keg at 3.6.5 (no `brew upgrade`) and the patched tree `dl/azahar-src/build-src` until 1.8.0 is public; build no other patch set on this `dl`. One row in `docs/storage/in-use.tsv`.
5. Phase 26's last Mac suite runs on that core. `test_p26_live.py` finds its test apps as lane T2 makes `test_p25_live.py` do it (reason "the source-built test app: ...", fixture name `source_app`); otherwise GitHub's live runs fail.

Then step 3 is a check, and step 4 is the end-to-end run, the fixture and NOTICES.md. `phase-25.md` also plans a "PC release build": the repo has no such route except CI, so that build is the dev one and is not needed for the release.

## 3. Order, who, command, gate
Main = the main session. Mac runs take `sh tools/maclock.sh wait <lane>`, PC runs the lock `D:/lazpy/p8/pc.lock`. The rows stand in the order they run; the numbers are those of rev 0, which the review uses. The Windows build comes early because the release compiler (mingw with LTO, in the Ubuntu container) has never compiled lazpy.6, and a fix in `core/` voids the Mac's gates too.

| # | What | Who | Command | Gate |
|---|---|---|---|---|
| 0 | Lanes N, T1, S, T2, D (section 9) | sonnet, 5 | `docs/briefs/p27-lanes.md` | planted faults RED; docs_check rc 0 |
| 1 | Preconditions: 1.7.0 is published and its last texts (its P3) are pushed; the branches of 25 and 26 are rewritten (`phase-24.md`, step 2) and merged; both as-built reviews closed; lanes merged. **From this merge until step 14 nobody pushes `main`**; the handoff says so | main | `git merge-base --is-ancestor 986afbdd main` must fail | items 2500 and 2600 closed |
| 2 | Version and texts (section 5). Test apps built from main, copied to `runs/p27/apps` with `sums.txt`. This commit is **C** | main | `make testapp testapp-tone testapp-probe testapp-camnfc testapp-uds testapp-sdopen testapp-files testapp-connect`; `make check && make && make test-version && make test-host && make build/mic-gate` | 0 failed |
| 5 | Source audit, `v1.7.0..HEAD`; for `core/patches` only what is new since the look of section 2 | release-legal-audit (opus) | `runs/p27/audit-source.md` | SHIPPABLE |
| 6 | **Guy's first word: push.** P1 = HEAD goes to the branch, not to main | Guy, main | `bash runs/p27/push.sh p1` = key scan, `pushcheck.py --needles -`, `git push origin HEAD:refs/heads/release-1.8.0` | 0 hits, no FAIL |
| 7 | The Windows core and both host zips from P1. `core-win64` reads only the font texts of NOTICES.md and `host-bin` writes its own, so neither waits for step 4 | main, GitHub | `gh workflow run core-win64.yml --ref release-1.8.0`; the same for `host-bin.yml`; `gh run download <id>` into `runs/p27/{win,host-win,host-mac}` | green; `source-check.sh` and the attestation (section 4) pass for the DLL |
| 3 | Beside 5 to 7. The Mac core: carry it (section 2) or build it in a worktree at C | main | `git worktree add .claude/worktrees/rel27 C`, link `dl` and `vendor`, there `sh tools/build-core.sh --detach` (18 minutes last time) | `source-check.sh`; `build.exit` 0; 39 exports; the text `-lazpy.6` |
| 4 | Beside 5 to 7. Mac gates on that core, only what is not carried, with `LAZ_CORE` = that core and `LAZ_HOST` = the host of C. Then `NOTICES.md` made again (`docs/map/runners.md:102`) and the fixture. NOTICES.md is committed after P1 is pushed, so that the audited commit is the pushed one; step 12 audits it, step 13 pushes it | main | `bash runs/p27/gates-mac.sh`: `tests/gate_f2.py --ours <core> --stock dl/azahar/azahar_libretro.dylib --build-dir <..> --tree <..>` (it runs gate_c too), `tests/p11_e2e.py --phase 16 --core <core> --out runs/p27/e2e`, full suite in parallel parts, `tools/mkfixture.py v1.8.0 --app runs/release/v1.0.0/testapp.3dsx` | "gate_f2: 0 FAIL, gate_c.failed 0"; e2e 0 FAIL, golden equal; suite 0 failed and its log starts with the core's sha256; the fixture gate below |
| 8 | First look at the DLL on the PC, before anything is staged, with **GitHub's** host: unpack step 7's host zip, `LAZ_CORE` and `LAZ_HOST` name the two. Then its fixture | sonnet | brief like `docs/briefs/p17-pc.md`, but its step 1 (building the host on the PC) goes: `test_p25_live.py`, test_p25_connect_live.py (Winsock through the CI-built DLL; its app testapp-connect goes into the payload), `tests/p11_e2e.py --phase 16`, `mkfixture.py v1.8.0` | 0 failed; golden equal; the fixture gate below |
| 9a | First staging: it makes the two core zips (`mkrelease.sh:189-207`), whose sums the pins need | main | `runs/p27/stage.sh runs/p27/stage1/v1.8.0` = `LAZ_REL_CORE=.. LAZ_REL_INPUTS=.. LAZ_REL_BUILD=.. sh tools/mkrelease.sh --inherit v1.0.0 --win-artifact runs/p27/win --host-artifact-win runs/p27/host-win --host-artifact-mac runs/p27/host-mac --out <folder>` | 14 files |
| 9b | Pins: `REL_TAG=v1.8.0`, `REL_TAG_PREV=v1.0.0`, both core zips and their sums, both host sums. "Tested" lines in the notes and STATUS. This commit is **P2** | main | `python3 -I runs/p27/pins.py` (reads the first staging's `SHA256SUMS`) | `git diff --quiet P1 HEAD -- core host Makefile python testapp` |
| 10 | Stage again at P2, check before a push | main | `runs/p27/stage.sh runs/release/v1.8.0`; `sh runs/p27/pre.sh` | a `diff` of the two `SHA256SUMS` shows only `libazahar-py-core-build-v1.8.0.tar.gz` (so it was for v1.6.0); exit gate 1; `pre.ok` |
| 11 | Fresh installs from the staged files; the way back | main, sonnet (PC) | section 8 | exit gate 3; `install.ok` has both machines |
| 12 | Audit of the staged files and of P1..P2, beside 11 | release-legal-audit (opus) | `runs/p27/audit-assets.md` | SHIPPABLE; `audit.ok` |
| 13 | **Guy's second word: publish.** P2 to the branch, tag, draft, download, compare | Guy, main | `bash runs/p27/push.sh p2 && bash runs/p27/publish.sh draft` | "draft ok: 14 files equal" |
| 14 | Public, then `main` moves to it at once | main | `bash runs/p27/publish.sh go && bash runs/p27/push.sh main` | `v1.8.0 false false 14`; origin/main = the tag's commit |
| 15 | Install from GitHub on both machines | main | section 8 | quickstart ok |
| 16 | "Published" texts (P3), push, read `test-windows-live`, delete the branch on GitHub, close item 2700, clean up with ClearCache | main | `runs/p27/p3.py`, `push.sh p3` | docs_check rc 0 |

**The fixture gate:** `tools/mkfixture.py` has no core option; without `LAZ_CORE` it takes the fetched core in `dl/lazpy-core/`, which is lazpy.5. So `fixture.json` must have `core_sha256` = the sha256 of the core that ships and a `core_version` that ends in `-lazpy.6`. The tool does not overwrite: after a core fix delete the old fixture first. One made in a worktree is copied to `runs/release-fixtures/` of the main checkout.

**A fix after step 6.** In `core/`: both cores are new, so 7 and 3, then 4 and 8 to 12. In the Windows build files only: a new DLL (7, 8), then 9 to 12; the Mac core stays. In `host/` or the Makefile: a new P1, host-bin, 8 to 12. In Python: the tests of the changed files, then 9 to 12, with the PC's full run again. No commit between 10 and the tag: the build archive carries the commit id, and `pre.ok`, `install.ok` and `audit.ok` name it.

**Why a branch.** README installs from `main`, and `fetch.sh --host` gives the last release's host. With P1 on `main` until step 14, each prebuilt install from `main` would stop with "host abi 11, Python abi 12". 1.7.0 did not have this: its ABI stayed the same. The needed workflows start by hand on any branch (`core-win64.yml`'s head comment says "on main", but no condition enforces it). The attestation then names `refs/heads/release-1.8.0`; that `gh attestation verify` accepts it is **[NV]**; step 7 shows it early enough. An ordinary push of `main` before step 14 would cause the same stop, hence the rule in step 1 and the mark in section 9.

**GitHub's machines.** Needed: `core-win64` and `host-bin`. Optional, one retry, then "not run" in the item: `test-windows` (runs by itself), `test-linux` at P1 (it builds lazpy.6 on Linux; if it does not run, STATUS says that Linux was not tried with lazpy.6), `test-windows-live` (it starts by itself when `main` moves in step 14; read it in step 16, start none by hand). `macos-live` is left out: Guy's Mac did it. If host-bin's Mac job does not start after one retry, the zip is built here with that job's steps and staged with `--host-mac-local`; the `SOURCE.md` inside that zip must then not say "GitHub-hosted runner" (`host-bin.yml:140`). **Today `mkrelease.sh` refuses that option with a new core** (:73); without lane T1, SOURCE.md would claim an attestation that is not there. If a needed Windows or Ubuntu job fails twice, the release waits. The same build script in the same pinned container on the Mac (`docs/briefs/p16-l4.md` has the colima rules) would be the way without GitHub; it was never tried **[NV]** and has no attestation.

## 4. What proves that a build is the source we publish
Points 1 and 2 are run by `runs/p27/source-check.sh` (lane S), called in steps 3 and 7 and by `pre.sh`: `release_check.py` prints the Mac core's `head=` only as a NOTE (:300). For each core, from its `build.inputs`:
1. `head=` is an ancestor of the tag, `clean=yes`, and between `head=` and the tag nothing changed in the files that make this core:
   - Mac: `core ':!core/README.md' tools/build-core.sh tools/untar_checked.py`
   - DLL: `core ':!core/README.md' tools/build-core-win64.sh tools/toolchain-win64.cmake tools/core_exports.py tools/untar_checked.py .github/workflows/core-win64.yml`

   The Mac script never calls `core_exports.py`, so a change there must not void the Mac core. `untar_checked.py` only unpacks: a change in it stops the check until main has read it and names it on the command line (v1.6.0's Mac core was in this case).
2. Its 36 `patch` lines equal the sha256 of `core/patches/*` at the tag, and the patch lines of both cores are equal. `tarball=` equals the Azahar source file in the release. Other lines differ by system.
3. The Mac core has `openssl_version=3.6.5` from the pinned keg; the DLL has `image=ubuntu:26.04@sha256:d66b366d...` (release_check looks at both).
4. The DLL: `gh attestation verify <dll> -R GuyShtainer/libazahar-py --signer-workflow GuyShtainer/libazahar-py/.github/workflows/core-win64.yml --source-digest <P1's full id>`: with that flag the command itself proves the commit. The same for the host zips with `host-bin.yml`.
5. Exactly the names of `core/EXPORTS` (39), no key bytes, no fault switch: gate_f2 on the Mac, `gate_f2_pe.py` in the workflow, release_check for both.

The Mac core has no attestation, as before; points 1 to 3 rest on our own record. Nobody claims that a second build gives the same bytes.
**Source asset for the GPL:** `libazahar-py-core-build-v1.8.0.tar.gz` (`git archive` of `tools/build-files.txt`: `core/` with the patches and `core/EXPORTS`, build scripts, workflows), beside the unchanged Azahar, OpenSSL and system-archive files of v1.0.0 and the mingw runtime source from the CI run. Gate: `tar tzf` lists 36 patches and `core/EXPORTS`; release_check compares the archive with a fresh one.
**The test app** stays v1.0.0's file; SOURCE.md names the tag v1.0.0 as its source. It ignores the new keys `sys=`, `cube=1` and `view=1`, so an example that uses one must say that it needs the app built from source.

## 5. Every place that names a version, ABI or protocol
| File | Change | When |
|---|---|---|
| `pyproject.toml:7`, `python/libazahar/__init__.py` (`__version__`) | 1.8.0 | 2 |
| `core/PIN:8`, `core/PIN-nokeys:13`, `core/patches/0005-lazpy-version.patch`, `host/pins.h:10-13`, `host/controls.c:173`, `tools/release_check.py` `RELEASE_REV` | lazpy.6: done on p25, only checked | 1 |
| `host/azhost.h:10`, `python/libazahar/_abi.py:68` | ABI 12: done on p25. `AZH_STATE_META_ABI` stays 3 | 1 |
| `tests/python/test_abi.py` | 11 is in the list of old hosts and the text comes from the constant: done on p25 | 1 |
| `python/libazahar/_live_proto.py` `LIVE_PROTOCOL` | 9: done on p26 | 1 |
| `tools/fetch.sh` :59, :61, :67-68, :73-74, :76-77; comments :28, :31, :60, :69, about :227 ("lazpy.5 cores exist only in this release") | the pins together. `REL_TAG_PREV` goes back from v1.6.0 to **v1.0.0**: release_check wants the `--inherit` page there | **9b only** |
| `tools/mkrelease.sh` SOURCE.md text (:394) | add `docs/commit-map-g24.tsv` to the list of maps; the same in `release_check.py:300` | T1 |
| `core/README.md:10, :23, :43` | lazpy.6: done on p25 | 1 |
| `README.md` :10-31 and the core table (about :180 on p25), `STATUS.md` :3, :42 | "in preparation", then "latest"; "not run yet" becomes what ran | 2, 9, P3 |
| `docs/USING.md` :20-27, 12a, 12o, 12p, 14a, 16, 17, the error table ("needs live protocol 8": keep, add 9) | "from 1.8.0"; "not released yet" goes. p26 :1662, :1771 and :1789 speak of lazpy.5 as the released core; :1410 is history and stays | 2 |
| `STATUS.md` :63, :282; `docs/map/runners.md:160` | read once: "needs core lazpy.5" stays true as a minimum and stays; "the released core" does not | 2 |
| `docs/HOST-API.md` | an ABI 12 section, as ABI 10 and 11 have: p25 has none today | phase 25, or 2 |
| `docs/release-notes/v1.8.0.md` | does not exist | D, 9 |
| `docs/CI.md:57`, `examples/ci/macos.yml:27` | v1.8.0; the tag must exist first | P3 |
| `docs/CI.md:53`, three workflows' `LAZ_OPTIONAL_INPUTS` | `old5_core` is missing, in the docs `files_app` too (section 9, T2) | T2 |
| `NOTICES.md`; `docs/storage/in-use.tsv` | made again; rows for `runs/p27`, the worktree, the release | 4; 0 |

Gate: `git grep -niE "not released yet|in no release|no release carries|not run (on it )?yet|has run on it yet" -- README.md STATUS.md docs/USING.md core/README.md docs/release-notes/v1.8.0.md` is empty at P2, and `git grep -nE "1\.7\.0|lazpy\.5"` in the same files leaves history lines only. The notes need the sections of v1.6.0's (Windows, macOS, Assets, Licence and source, Homebrew only, Install) and the sentences release_check asks for (`WIN_PIECES`, "macOS 15 or later"); they say "button", never "key".

## 6. States and clients of 1.6.0 and 1.7.0 (both have the same lazpy.5 core, ABI 11, protocol 8)
| Pair | Must | Proof |
|---|---|---|
| A state of 1.6.0 or 1.7.0 on 1.8.0, same system | load and run 300 frames | `test_release_fixture.py`, v1.6.0's fixtures, steps 4 and 11. One fixture stands for both |
| A state of 1.8.0 on 1.7.0 | load; saved **asleep** it loads but cannot be woken (USING says so; read from the code, no test pairs it with lazpy.5 [NV]); "may not load across core versions" stays | phase 25 row L6, carried |
| A state of the other system | refused | the same test file |
| Core lazpy.5 or Azahar's own with 1.8.0 | old calls work; new ones raise `NeedsLazpyCore` "... needs core lazpy.6" | phase 25, carried |
| Core lazpy.6 with 1.7.0's host | refused: "core version 2126.2-lazpy.6 refused (accepted: ...)" | once, step 11, seconds |
| ABI 11 host with 1.8.0's Python | `HostError` "host abi 11, Python abi 12" | `test_abi.py` |
| A 1.8.0 client on a session started by 1.7.0 | old verbs work; new ones: "`<verb>` needs live protocol 9: restart the session: it runs older code", exit code 2 | `test_p26_live_verbs.py`, carried |
| A 1.7.0 client on a 1.8.0 session | works | the same file (simulated older client) |

## 7. Legal audit: what is new since 1.7.0
- **Core** (this and the next point before the Mac release core is built): patches 0026 to 0041. Files of our own carry "Copyright 2026 libazahar-py" and "GPLv2 or any later version"; changed Azahar files carry a dated change notice; NOTICES.md is made from the build that ships.
- **Textures (26):** the decoder is written from Azahar's source, so it carries that notice and is never called "clean room". Words of `docs/research/legal-phase-23-26.md` sections 4 and 6: "save them from your own app"; no pack is shipped or linked; no "rip".
- **Pictures and sounds** in docs and tests come from our own test apps. **Cheats:** no code list, no title id. **Sleep, lid, battery:** "what the app is told", not console behaviour.
- **Encrypted files:** the one sentence, exactly, from host and Python; the core's own text never reaches a user.
- **Assets:** no home path in cores or host zips; no key bytes; SOURCE.md names the right commits, and says which zips have no attestation.
- The auditor reads only, never opens the key headers under `dl/azahar-src/`, prints no core bytes and no private word. A BLOCKER stops the release and goes to Guy.

## 8. Fresh install, Guy's two words, the way back
| Machine | Step | Command | Pass |
|---|---|---|---|
| PC | 11 | `clone_check.sh --no-build --release-base file://... --fixture <win32 v1.6.0> --app-dir <apps> --probe-app <apps> --p16-apps <apps> --stock-core .. --old-core .. --old4-core .. --old5-core .. --deselect` (the two three-copy pool tests), as `runs/p17/pc13/clone.sh` (its `--repo` and `--branch` become the bundle): **the PC's one full suite** | rc 0, 0 failed, skips_check 0 problems (last time 30 minutes) |
| Mac | 11 | the same with `--fixture runs/release-fixtures/v1.6.0` and `--tests` for `test_p25_live.py` (the new ABI on GitHub's Mac host) and `test_release_fixture.py` | 0 failed, each file has a pass, the fixture 0 skipped |
| Mac | 11, last, same clone | `LAZ_RELEASE_BASE` unset: `git checkout v1.7.0 && sh tools/fetch.sh --lazpy-core --host --testapp --force && .venv/bin/python examples/quickstart.py`; then quickstart once more with `LAZ_CORE` = the core unpacked from the staged v1.8.0 macOS zip | quickstart ok; then "core version 2126.2-lazpy.6 refused (accepted: ..." (`host/core.c:78`) and an exit code other than 0 |
| Mac | 11, scratch clone, no push | the restore commit of "Taking it back" below | the tree equals v1.7.0's, the records apart; seconds |
| Both | 15 | `clone_check.sh --no-build --until quickstart --repo https://github.com/GuyShtainer/libazahar-py.git --branch v1.8.0` | quickstart ok |

The bundle that `pre.sh` makes for these clones holds the branch **and** the tag v1.7.0. The PC runs at most two emulator copies, with 5 GB RAM and 8 GB commit free. Its shared install is not touched and nothing is restarted. Whether v1.7.0's build steps still fit a clone made for 1.8.0 is tried here for the first time.

1. **Push** (step 6): "The audit is clean. May I push the 1.8.0 branch to GitHub?" It covers P1 and its fixes on `release-1.8.0`; no tag, no release, not `main`.
2. **Publish** (step 13): "The files are ready and tested. May I publish 1.8.0? `main` on GitHub then moves to it, and the branch is deleted." It covers P2, the tag, the release, `main`, P3 and deleting the branch on GitHub.

The scripts refuse without `runs/p27/word-push` and `word-publish`, which main writes only after Guy's own answer in the main session; a yes passed on by an agent does not count. `publish.sh` also needs the three ok files, all for the same HEAD.
**After publishing** no file is swapped and the tag never moves.
- **A fault:** on Guy's word `gh release edit v1.7.0 -R GuyShtainer/libazahar-py --latest` and a warning as the first line of 1.8.0's notes; the fix is 1.8.1. If it cannot wait, take `main` back too, as below.
- **Users go back** with the command above. The core and the host both change back; states made awake go back too, sleeping ones do not wake. A live session is stopped first.
- **A legal or privacy find:** ask Guy at once; on his word `gh release edit v1.8.0 -R GuyShtainer/libazahar-py --draft=true`, and at once `main` as below, because its pins would then give 404. What was downloaded or pushed stays out.
- **Taking `main` back** (the README installs from it, `--latest` changes only the release page): one ordinary commit that restores v1.7.0's tree without the work records, then a normal push, never a forced one: `git restore --source=v1.7.0 --staged --worktree . ':!docs/status' ':!docs/plans' ':!docs/briefs' ':!docs/reviews' ':!docs/hours.tsv' ':!docs/progress.html'`.
- **Before step 14** the draft can be deleted; the pushed tag and branch only on Guy's word.

## 9. Apart (a): what a cheap agent can prepare now
The work, the tests and the planted faults of each lane are in `docs/briefs/p27-lanes.md`. All sonnet. T1 and T2 have an own worktree **from p25** (main's copies of these files differ and would clash), D one from p26; they are merged back there before those branches' history is rewritten. N and S write only to `runs/p27/`. No emulator, no build. No two lanes share a file.

| Lane | What | Start |
|---|---|---|
| N | `runs/p27/licence-sweep.py`: licence lines and dated notices of all patches. 0 gaps today; it runs again at the commit the release core is built from | **now, first** (minutes) |
| T1 | `mkrelease.sh`, `release_check.py`: `--host-mac-local` with a new core, the sentence about the missing attestation, 1.7.0's commit map | **now** |
| S | `runs/p27/` (git-ignored): the `runs/p17/` scripts for a branch release, and `source-check.sh` | **now**; read `runs/p24/` again when 1.7.0 is out |
| T2 | `clone_check.sh --old5-core`, the tenth app file, the optional inputs and allowed skips, `test_p25_live.py`'s missing-app reason | **now**: `p25-i` is merged (80c8fe32) |
| D | `docs/release-notes/v1.8.0.md` | after phase 26's texts |

If 1.7.0's staging needs a fix in `mkrelease.sh` or `release_check.py` on main, or its last texts change `docs/CI.md`, merge main into p25 at that moment: T1 and T2 change the same places.

Marks inside `push.sh` and `publish.sh`: `AZH_ABI_VERSION 12`, `LAZPY_REV=6`, `LIVE_PROTOCOL = 9`, version 1.8.0, `git merge-base --is-ancestor v1.7.0 HEAD`, and in `p1`, `p2` and `publish.sh go` also `git fetch origin && git merge-base --is-ancestor origin/main HEAD`: otherwise step 14's push could be refused with the release already public. Not now: STATUS, README and USING (phases 25 and 26 are writing them), `tools/fetch.sh`, both audit briefs (main writes them from section 7).

## 10. Apart (b): if a droppable core part is cut
Cut order of phase 25: cheats (0038), cycles (0035), steps (0034), sleep (0040). GPU registers, code writes, lighter states and the service log are already out (laz-2590): nothing changes, and no text may promise them.

| Cut | Exports left | Goes with it |
|---|---|---|
| cheats 0038 | 36 | host row `cheat`, `emu.cheats`, `test_l1_cheat`, USING 14a's switches, phase 26's `set cheat:` |
| cycles 0035 | 38 | `emu.cycles`, `test_l1_cycles`, its USING text, phase 26's field |
| steps 0034 | 38 | `emu.set_steps`, `test_l1_steps`, its USING text, phase 26's `set steps` |
| sleep 0040 | 39 | no call goes; `test_l1_sleep`, `test_l2_asleep_state`, `test_l2_allow_again`, `test_l4_after_sleep`; USING: the lid only sets the flag; the "asleep" lines of sections 6 and 8 |

For each: the patch file and its `core/EXPORTS` lines, the patch count (36) in section 4, NOTICES, notes, README, STATUS, an item in `4-not-started/`; how: `core/README.md`, "Leaving a part of lazpy.6 out".
**Before step 3** a cut costs those edits. **After it** both cores are built again and steps 3, 4 and 6 to 12 run again.

## 11. Test plan
| Behaviour | Input | Tool | Pass |
|---|---|---|---|
| Each core is the published source, clean of key bytes and faults | `build.inputs`, the binary, the attestation | `source-check.sh`, gate_f2, `gate_f2_pe.py`, release_check | all equal; 0 hits |
| lazpy.6 on the Mac runs old and new features | the core of step 3, full suite, e2e golden | step 4 (or carried) | 0 failed; golden equal |
| The CI-built DLL does too: another compiler with LTO, never run before | attested DLL; GitHub's host; states and apps of `test_p25_live.py`; e2e | step 8 | 0 failed; golden equal |
| The staged files work for a new user | staged v1.8.0 | step 11, full on the PC, two files on the Mac | 0 failed |
| Old and new parts meet safely | section 6 | carried rows, fixture, one refusal | text as quoted |
| No push or publishing without word and ok files | each missing once; one for another HEAD | lane S, `DRY=1` | each refused |
| A user can go back; the public page has the same files | the Mac clone; the draft's download | steps 11, 13, 15 | quickstart ok; equal |

**Size.** Quickest state: `test_p25_live.py` starts each part from an in-memory state of the ready app, the fixtures are saved states, the full suites boot what they always do. **Not too narrow:** both shipped cores and the Windows host run the whole suite once; GitHub's Mac host runs quickstart and two files.
**Left out as overkill:** `test_release_fixture.py` in step 8 (step 11 runs it with the same core and fixture); `test_p26_live.py` in the Mac clone (Python on the same core as step 4); a hand-started `test-windows-live`; gate_c alone (gate_f2 runs it) and gate_p16_c (the suite covers cameras and tags); separate camera, tag, wireless and audio rounds; phase 25's fault builds, host rows and L6 again; the full suite in the Mac clone; the build-route clone (`pre.sh` runs `make` in a fresh one); imitations of GitHub's runners; soak and leak runs (nothing in the plans of 25 or 26 asks for one; Guy may flip it). **Edge cases** are four refusal texts, all but one without a boot. A timing test that fails on a busy Mac is repeated alone at load under 10; no bound is loosened.

## 12. Hours
Basis: the 22 rows laz-1700 in `docs/hours.tsv` add up to 6.1 h, over about 5 hours of clock time, for a release of the same kind. **Estimates, not measured:** 6 to 8 h for steps 1 to 16, plus 1 to 1.5 h for the lanes. One failure costs about: a fix in `core/` 3 h (both builds, both gates, staging, clones), in the host 2 h, in Python 1.5 h (mostly the PC's full run). A Mac core carried from phase 25 saves the build and its gate.
