# Phase 27 plan: release v1.8.0 (phases 25 and 26 for users)
| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-24 | opus planner (laz-2700) | First draft, from reading only. Read at main d913cfd0, p25 f3499138, p26 891524c5. |

**In short:** the first new core since v1.6.0: lazpy.6 for both systems, host ABI 12, live protocol 9. The Mac core is built on Guy's Mac, the Windows core by the `core-win64` workflow. Everything that can be proven on the Mac is proven **before** the push. The push goes to a branch, `release-1.8.0`; `main` on GitHub moves only once 1.8.0 is public. Guy is asked twice. **[NV]** = not verified in the repo. `runs/p27/...` does not exist yet (section 9). Line numbers are of the commits above.

## 1. Exit gate
1. `python3 -I tools/release_check.py runs/release/v1.8.0 --inherit v1.0.0 --gate-f2 runs/p27/win/gate_f2.txt --pre-push`: all PASS, except check 12 on the accepted history hits (v1.6.0 had 37; 1.7.0's list after its rewrite is the new base). Check 13 (key bytes in history): 0 hits. 14 files.
2. Both cores come from the published source (section 4), and each has passed its own gates (steps 3, 4 and 8).
3. The full suite is green once per machine **on the core that ships**, `test_p25_live.py` and `test_p26_live.py` in it. A state of v1.6.0 loads on both systems: passed, 0 skipped.
4. `release-legal-audit` says SHIPPABLE twice: the source before the push, the staged files before publishing.
5. The downloaded draft equals the staged files. After publishing, install and quickstart from GitHub work on both machines.

## 2. What phases 25 and 26 prove, and when it carries over
A result belongs to one core file (its sha256) and one source tree. With `T` = the commit it was taken at and `C` = the release candidate of step 2:

| Result | Carried when | Void when |
|---|---|---|
| The Mac release core of phase 25 itself | the files are kept (`.dylib`, `build.inputs`, the `build/` folder); its `head=` is an ancestor of C; `git diff --quiet <head> C -- core tools/build-core.sh tools/core_exports.py tools/untar_checked.py`; `clean=yes`; it is no fault build | `head=` is an id from before the history rewrite; one patch changed; a rebuild (another file, so another binary) |
| Its gate_f2 and old states | same sha256, and `git diff --name-only T C -- core host Makefile testapp tests/gate_f2.py tests/gate_c.py` names at most phase 26's `view=1` files in `testapp/` (ignored without the key) | another core file or host |
| Its end-to-end run | as above and `python/` unchanged. Phase 26 changes `python/`, so it runs again in step 4 | any change in `python/` |
| Host C tests, rows H and P, the fault runs, state crossing both ways (L6), drain | the tested files are the same: they judge source, not a binary | a change in those files |
| Phase 26's last full suite on the Mac | it ran **on that release core**, and `git diff --name-only T C -- core host Makefile testapp python tests` names only the two version files | it ran on the dev core, as `phase-26.md` section 5 says now |
| Every PC result on the PC's own core | never for the shipped DLL. `tools/pc/devcore-win64.sh` says "A dev helper, never a release path": other compiler set, no LTO, other OpenSSL | always |

So one request to phases 25 and 26 **now**: build the Mac release core after the history rewrite, from a commit that will be pushed; keep the three things above (a row in `docs/storage/in-use.tsv`); run phase 26's last Mac suite on it. Then step 3 is a check and step 4 is the end-to-end run, the fixture and NOTICES.md. `phase-25.md` also plans a "PC release build": the repo has no such route except CI, so that build is the dev one and is not needed for the release.

## 3. Order, who, command, gate
Main = the main session. Mac runs take `sh tools/maclock.sh wait <lane>`, PC runs the lock `D:/lazpy/p8/pc.lock`.

| # | What | Who | Command | Gate |
|---|---|---|---|---|
| 0 | Lanes T1, T2, D, N, S (section 9) | sonnet, 5 | brief to write: `docs/briefs/p27-lanes.md` | planted faults RED; docs_check rc 0 |
| 1 | Preconditions: 1.7.0 is published; the branches of 25 and 26 are rewritten (`phase-24.md`, step 2) and merged; both as-built reviews closed; lanes merged | main | `git merge-base --is-ancestor 986afbdd main` must fail; `tools/pushcheck.py` | no FAIL; items 2500 and 2600 closed |
| 2 | Version and texts (section 5). Test apps built from main, copied to `runs/p27/apps` with `sums.txt`. This commit is **C** | main | `make testapp testapp-tone testapp-probe testapp-camnfc testapp-uds testapp-sdopen testapp-files`; `make check && make && make test-version && make test-host && make build/mic-gate` | 0 failed |
| 3 | The Mac core: carry it (section 2) or build it in a worktree at C | main | `git worktree add .claude/worktrees/rel27 C`, link `dl` and `vendor`, there `sh tools/build-core.sh --detach` (18 minutes last time) | `build.exit` 0; 39 exports; the text `-lazpy.6` |
| 4 | Mac gates on that core, only what is not carried. Then `NOTICES.md` made again (`docs/map/runners.md:102`) and committed, and the fixture | main | `bash runs/p27/gates-mac.sh`: `tests/gate_f2.py --ours <core> --stock dl/azahar/azahar_libretro.dylib --build-dir <..> --tree <..>` (it runs gate_c too), `tests/p11_e2e.py --phase 16 --core <core> --out runs/p27/e2e`, full suite in parallel parts, `tools/mkfixture.py v1.8.0 --app runs/release/v1.0.0/testapp.3dsx` | "gate_f2: 0 FAIL, gate_c.failed 0"; e2e 0 FAIL, golden equal; suite 0 failed |
| 5 | Source audit, `v1.7.0..HEAD` | release-legal-audit (opus) | `runs/p27/audit-source.md` | SHIPPABLE |
| 6 | **Guy's first word: push.** P1 = HEAD goes to the branch, not to main | Guy, main | `bash runs/p27/push.sh p1` = key scan, `pushcheck.py`, `git push origin HEAD:refs/heads/release-1.8.0` | 0 hits, no FAIL |
| 7 | The Windows core and both host zips from P1 | main, GitHub | `gh workflow run core-win64.yml --ref release-1.8.0`; the same for `host-bin.yml`; `gh run download <id>`; files laid out as `runs/p17/{attested,host-win,host-mac}` | green; section 4 passes for the DLL |
| 8 | First look at the DLL on the PC, before anything is staged; then its fixture | sonnet | brief like `docs/briefs/p17-pc.md`: `test_p25_live.py`, `test_release_fixture.py` with the PC's v1.6.0 fixture, `tests/p11_e2e.py --phase 16`, `mkfixture.py v1.8.0` | 0 failed; golden equal |
| 9 | Pins: `REL_TAG=v1.8.0`, `REL_TAG_PREV=v1.0.0`, both core zips and their sums, both host sums. "Tested" lines in the notes and STATUS. This commit is **P2** | main | `python3 -I runs/p27/pins.py` | `git diff --quiet P1 HEAD -- core host Makefile python testapp` |
| 10 | Stage at P2, check before a push | main | `LAZ_REL_CORE=.. LAZ_REL_INPUTS=.. LAZ_REL_BUILD=.. sh tools/mkrelease.sh --inherit v1.0.0 --win-artifact runs/p27/win --host-artifact-win .. --host-artifact-mac .. --out runs/release/v1.8.0`; `sh runs/p27/pre.sh` | exit gate 1; `pre.ok` |
| 11 | Fresh installs from the staged files; the way back | main, sonnet (PC) | section 8 | exit gate 3; `install.ok` has both machines |
| 12 | Audit of the staged files and of P1..P2, beside 11 | release-legal-audit (opus) | `runs/p27/audit-assets.md` | SHIPPABLE; `audit.ok` |
| 13 | **Guy's second word: publish.** P2 to the branch, tag, draft, download, compare | Guy, main | `bash runs/p27/push.sh p2 && bash runs/p27/publish.sh draft` | "draft ok: 14 files equal" |
| 14 | Public, then `main` moves to it at once | main | `bash runs/p27/publish.sh go && bash runs/p27/push.sh main` | `v1.8.0 false false 14`; origin/main = the tag's commit |
| 15 | Install from GitHub on both machines | main | section 8 | quickstart ok |
| 16 | "Published" texts (P3), push, close item 2700, clean up with ClearCache | main | `runs/p27/p3.py`, `push.sh p3` | docs_check rc 0 |

**A fix after step 6:** in `core/`: back to 3, and both cores are new. In `host/` or the Makefile: a new P1, host-bin, 8 to 12. In Python: the tests of the changed files, then 9 to 12, with the PC's full run again. No commit between 10 and the tag: the build archive carries the commit id, and `pre.ok`, `install.ok` and `audit.ok` name it.

**Why a branch.** README installs from `main`, and `fetch.sh --host` gives the last release's host. With P1 on `main` until step 14, each prebuilt install from `main` would stop with "host abi 11, Python abi 12". 1.7.0 did not have this: its ABI stayed the same. The needed workflows start by hand on any branch (`core-win64.yml`'s head comment says "on main", but no condition enforces it). The attestation then names `refs/heads/release-1.8.0`; that `gh attestation verify` accepts it without more flags is **[NV]**.

**GitHub's machines.** Needed: `core-win64` and `host-bin`. Optional, one retry, then "not run" in the item: `test-windows` (runs by itself), `test-linux` at P1 (it builds lazpy.6 on Linux; if it does not run, STATUS says that Linux was not tried with lazpy.6), `test-windows-live` on the tag after step 14 (before that its fetch finds no release, as with v1.6.0). `macos-live` is left out: Guy's Mac did it. If host-bin's Mac job does not start after one retry, the zip is built here with that job's steps and staged with `--host-mac-local`. **Today `mkrelease.sh` refuses that option with a new core** (:73); without lane T1, SOURCE.md would claim an attestation that is not there. If a needed Windows or Ubuntu job fails twice, the release waits. The same build script in the same pinned container on the Mac (`docs/briefs/p16-l4.md` has the colima rules) would be the way without GitHub; it was never tried **[NV]** and has no attestation.

## 4. What proves that a build is the source we publish
For each core, from its `build.inputs`:
1. `head=` is an ancestor of the tag, `clean=yes`, and `git diff --quiet <head> v1.8.0 -- core $(cat tools/build-files.txt)` is rc 0. A difference in a workflow file that builds nothing shipped is read and noted.
2. Its 36 `patch` lines equal the sha256 of `core/patches/*` at the tag, and the patch lines of both cores are equal. `tarball=` equals the Azahar source file in the release. Other lines differ by system.
3. The Mac core has `openssl_version=3.6.5` from the pinned keg; the DLL has `image=ubuntu:26.04@sha256:d66b366d...` (release_check looks at both).
4. The DLL: `gh attestation verify <dll> -R GuyShtainer/libazahar-py --signer-workflow GuyShtainer/libazahar-py/.github/workflows/core-win64.yml`, naming P1. The same for the host zips with `host-bin.yml`.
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
| `tests/python/test_abi.py:86-90` | on p25 it still expects "Python abi 11", and 11 is not in the list of old hosts. By reading, it is red there; ask phase 25 to fix it | before 1 |
| `python/libazahar/_live_proto.py` `LIVE_PROTOCOL` | 9: done on p26 | 1 |
| `tools/fetch.sh` :59, :61, :67-68, :73-74, :76-77; comments :28, :31, :60, :69, about :227 ("lazpy.5 cores exist only in this release") | the pins together. `REL_TAG_PREV` goes back from v1.6.0 to **v1.0.0**: release_check wants the `--inherit` page there | **9 only** |
| `tools/mkrelease.sh` SOURCE.md text (:394) | add 1.7.0's commit map to the list of maps | T1 |
| `core/README.md:10, :23, :43` | lazpy.6: done on p25 | 1 |
| `README.md` :10-31 and the core table (about :180 on p25), `STATUS.md` :3, :42 | "in preparation", then "latest"; "not run yet" becomes what ran | 2, 9, P3 |
| `docs/USING.md` :20-27, 12a, 12o, 12p, 14a, 16, 17, the error table ("needs live protocol 8": keep, add 9) | "from 1.8.0"; "not released yet" goes | 2 |
| `docs/HOST-API.md` | an ABI 12 section, as ABI 10 and 11 have: p25 has none today | phase 25, or 2 |
| `docs/release-notes/v1.8.0.md` | does not exist | D, 9 |
| `docs/CI.md:57`, `examples/ci/macos.yml:27` | v1.8.0; the tag must exist first | P3 |
| `docs/CI.md:53`, three workflows' `LAZ_OPTIONAL_INPUTS` | `old5_core` is missing (section 9, T2) | T2 |
| `NOTICES.md`; `docs/storage/in-use.tsv` | made again; rows for `runs/p27`, the worktree, the release | 4; 0 |

Gate: `git grep -niE "not released yet|in no release|no release carries|not run (on it )?yet|has run on it yet" -- README.md STATUS.md docs/USING.md core/README.md docs/release-notes/v1.8.0.md` is empty at P2, and `git grep -nE "1\.7\.0|lazpy\.5"` in the same files leaves history lines only. The notes need the sections of v1.6.0's (Windows, macOS, Assets, Licence and source, Homebrew only, Install) and the sentences release_check asks for (`WIN_PIECES`, "macOS 15 or later"); they say "button", never "key".

## 6. States and clients of 1.6.0 and 1.7.0 (both have the same lazpy.5 core, ABI 11, protocol 8)
| Pair | Must | Proof |
|---|---|---|
| A state of 1.6.0 or 1.7.0 on 1.8.0, same system | load and run 300 frames | `test_release_fixture.py`, v1.6.0's fixtures, steps 4 and 8. One fixture stands for both |
| A state of 1.8.0 on 1.7.0 | load; saved **asleep** it loads but cannot be woken (USING says so; read from the code, no test pairs it with lazpy.5 [NV]); "may not load across core versions" stays | phase 25 row L6, carried |
| A state of the other system | refused | the same test file |
| Core lazpy.5 or Azahar's own with 1.8.0 | old calls work; new ones raise `NeedsLazpyCore` "... needs core lazpy.6" | phase 25, carried |
| Core lazpy.6 with 1.7.0's host | refused: "core version 2126.2-lazpy.6 refused (accepted: ...)" | once, step 11, seconds |
| ABI 11 host with 1.8.0's Python | `HostError` "host abi 11, Python abi 12" | `test_abi.py`, once fixed |
| A 1.8.0 client on a session started by 1.7.0 | old verbs work; new ones: "`<verb>` needs live protocol 9: restart the session: it runs older code" | `test_p26_live_verbs.py`, carried |
| A 1.7.0 client on a 1.8.0 session | works | the same file (simulated older client) |

## 7. Legal audit: what is new since 1.7.0
- **Core:** patches 0026 to 0040. Files of our own carry "Copyright 2026 libazahar-py" and "GPLv2 or any later version"; changed Azahar files carry a dated change notice; NOTICES.md is made from the build that ships.
- **Textures (26):** the decoder is written from Azahar's source, so it carries that notice and is never called "clean room". Words of `docs/research/legal-phase-23-26.md` sections 4 and 6: "save them from your own app"; no pack is shipped or linked; no "rip".
- **Pictures and sounds** in docs and tests come from our own test apps. **Cheats:** no code list, no title id. **Sleep, lid, battery:** "what the app is told", not console behaviour.
- **Encrypted files:** the one sentence, exactly, from host and Python; the core's own text never reaches a user.
- **Assets:** no home path in cores or host zips; no key bytes; SOURCE.md names the right commits, and says which zips have no attestation.
- The auditor reads only, never opens the key headers under `dl/azahar-src/`, prints no core bytes and no private word. A BLOCKER stops the release and goes to Guy.

## 8. Fresh install, Guy's two words, the way back
| Machine | Step | Command | Pass |
|---|---|---|---|
| PC | 11 | `clone_check.sh --no-build --release-base file://... --fixture <win32 v1.6.0> --app-dir <apps> --probe-app <apps> --p16-apps <apps> --stock-core .. --old-core .. --old4-core .. --old5-core .. --deselect` (the two three-copy pool tests), as `runs/p17/pc9b/clone.sh`: **the PC's one full suite** | rc 0, 0 failed, skips_check 0 problems (last time 30 minutes) |
| Mac | 11 | the same with `--fixture runs/release-fixtures/v1.6.0` and `--tests` for `test_p25_live.py`, `test_p26_live.py`, `test_release_fixture.py` | 0 failed, each file has a pass, the fixture 0 skipped |
| Mac | 11, last, same clone | `LAZ_RELEASE_BASE` unset: `git checkout v1.7.0 && sh tools/fetch.sh --lazpy-core --host --force && .venv/bin/python examples/quickstart.py`; then once more with `LAZ_CORE` = the new core | quickstart ok; then the refusal of section 6 |
| Both | 15 | `clone_check.sh --no-build --until quickstart --repo https://github.com/GuyShtainer/libazahar-py.git --branch v1.8.0` | quickstart ok |

The PC runs at most two emulator copies, with 5 GB RAM and 8 GB commit free. Its shared install is not touched and nothing is restarted. Whether v1.7.0's build steps still fit a clone made for 1.8.0 is tried here for the first time.

1. **Push** (step 6): "The audit is clean. May I push the 1.8.0 branch to GitHub?" It covers P1 and its fixes on `release-1.8.0`; no tag, no release, not `main`.
2. **Publish** (step 13): "The files are ready and tested. May I publish 1.8.0?" It covers P2, the tag, the release, `main`, P3 and deleting the branch on GitHub.

The scripts refuse without `runs/p27/word-push` and `word-publish`, which main writes only after Guy's own answer in the main session; a yes passed on by an agent does not count. `publish.sh` also needs the three ok files, all for the same HEAD.
**After publishing** no file is swapped and the tag never moves.
- **A fault:** on Guy's word `gh release edit v1.7.0 -R GuyShtainer/libazahar-py --latest` and a warning as the first line of 1.8.0's notes; the fix is 1.8.1. `main` stays: a rewind of it would need a forced push.
- **Users go back** with the command above. The core and the host both change back; states made awake go back too, sleeping ones do not wake. A live session is stopped first.
- **A legal or privacy find:** ask Guy at once; on his word `gh release edit v1.8.0 -R GuyShtainer/libazahar-py --draft=true`. What was downloaded or pushed stays out.
- **Before step 14** the draft can be deleted; the pushed tag and branch only on Guy's word.

## 9. Apart (a): what a cheap agent can prepare now
All sonnet, own worktree **from p25** (main's copies of these files differ and would clash), merged into p25 before its history is rewritten. No emulator, no build.

| Lane | Files | Work | Proof |
|---|---|---|---|
| T1 | `tools/mkrelease.sh`, `tools/release_check.py` | `--host-mac-local` also with `--inherit v1.0.0` (:73, :310); the check wants the "no attestation" sentence then and refuses it otherwise; 1.7.0's commit map in :394 | `--self-test`; planted: the option given and the sentence missing → RED |
| T2 | `tools/clone_check.sh`, `tests/python/test_clone_check.py`, `docs/CI.md:53`, `test-linux.yml`, `test-windows-live.yml`, `macos-live.yml`, `tests/data/allowed-skips/` | `--old5-core PATH` sets `LAZ_CORE_OLD5`, like `--old4-core`; `old5_core` joins the optional inputs. Without it, a clone under `LAZ_REQUIRE_EMULATOR=1` **fails** the lazpy.5 state test (the same gap was the blocker of v1.6.0's plan). `--p16-apps` also has to copy `testapp-tone.elf`: `test_p25_live.py` takes an app only with its `.elf` beside it, and today the clone gets the `.3dsx` alone | `test_clone_check.py`; planted: the variable left out → RED |
| D | `docs/release-notes/v1.8.0.md` | the draft with "(not yet released)" and gaps for figures, from USING 12a, 12o, 12p, 14a and `phase-26.md` section 6 | the notes part of release_check; docs_check rc 0 |
| N | none, report only | from the patches: each new file has our two licence lines, each changed Azahar file its dated notice, `tools/mknotices.py:93` matches them; each patch in the table of `core/README.md` | a list with file and line, 0 gaps or the gaps |
| S | `runs/p27/` (git-ignored) | copies of the `runs/p17/` scripts with the version in one variable: `gates-mac.sh`, `push.sh p1\|p2\|main\|p3`, `pins.py`, `pre.sh`, `publish.sh`, `p3.py`, clone wrappers. If `runs/p24/` has them by then, start from those. `publish.sh` compares with the **branch**, not main | `DRY=1`: each missing word, wrong HEAD and unknown argument refused |

Marks inside `push.sh` and `publish.sh`: `AZH_ABI_VERSION 12`, `LAZPY_REV=6`, `LIVE_PROTOCOL = 9`, version 1.8.0, `git merge-base --is-ancestor v1.7.0 HEAD`. Not now: STATUS, README and USING (phases 25 and 26 are writing them), `tools/fetch.sh`, both audit briefs (main writes them from section 7).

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
| Each core is the published source, clean of key bytes and faults | `build.inputs`, the binary, the attestation | section 4, gate_f2, `gate_f2_pe.py`, release_check | all equal; 0 hits |
| lazpy.6 on the Mac runs old and new features | the core of step 3, full suite, e2e golden | step 4 (or carried) | 0 failed; golden equal |
| The CI-built DLL does too: another compiler with LTO, never run before | attested DLL; states and apps of `test_p25_live.py`; win32 v1.6.0 fixture; e2e | step 8 | 0 failed; golden equal |
| The staged files work for a new user | staged v1.8.0 | step 11, full on the PC, three files on the Mac | 0 failed |
| Old and new parts meet safely | section 6 | carried rows, fixture, one refusal | text as quoted |
| No push or publishing without word and ok files | each missing once; one for another HEAD | lane S, `DRY=1` | each refused |
| A user can go back; the public page has the same files | the Mac clone; the draft's download | steps 11, 13, 15 | quickstart ok; equal |

**Size.** Quickest state: `test_p25_live.py` starts each part from an in-memory state of the ready app, the fixtures are saved states, the full suites boot what they always do. **Not too narrow:** both shipped cores and both hosts run the whole suite once.
**Left out as overkill:** gate_c alone (gate_f2 runs it) and gate_p16_c (the suite covers cameras and tags); separate camera, tag, wireless and audio rounds; phase 25's fault builds, host rows and L6 again; the full suite in the Mac clone; the build-route clone (`pre.sh` runs `make` in a fresh one); imitations of GitHub's runners; soak and leak runs (nothing in the plans of 25 or 26 asks for one; Guy may flip it). **Edge cases** are four refusal texts, all but one without a boot. A timing test that fails on a busy Mac is repeated alone at load under 10; no bound is loosened.
