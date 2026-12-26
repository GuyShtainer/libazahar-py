# Phase 32: release 1.10.0, faster rewind

The route is `docs/plans/phase-31.md` (and through it `phase-27.md` sections 3 to 8). This file holds only what differs.
Content: branch `p30-states` (35279b2a), patch 0037. It is built, tested and legally looked at; nothing is added to it.
Written from reading only, at main d32a88ab. No build or test ran for this plan.

## 1. Decisions
| # | Decision | Reason |
|---|---|---|
| 1 | **Packing level 1**, as the patch has it now | roadmap-3 4.2 (b): level 1 stays if it alone saves at least 0.05 s of the raw save in the large scene. It saves 0.070 s (0.356 against 0.286). Level 3 would be a changed patch: new build, new test, new legal look |
| 2 | **lazpy.8, version 1.10.0; ABI 13 and protocol 10 stay** | 0037 adds no export, struct or verb (still 44 names). The host is still a new file, because its list of accepted cores grows (`host/pins.h:11-13`): 1.9.0's host refuses lazpy.8 |
| 3 | **Findings 5 to 8 are closed, 18 stays open and is not in this release** | Section 2 |
| 4 | **Yes, copy the PC's v1.9.0 fixture first** | It exists only in `C:/lazpy/w/p31`, which `runs/p31/pc/job.sh` deletes at its start (`rm -rf $T`). Seen there today, `core_sha256` 5d4a0c94... = the shipped DLL |

**Level 1 and the rewind limit.** A rewind point is files on disk, not memory. `_rewind.py:340` adds up the sizes of the state files and `:345`
drops old points over `keep=20` or `max_mb=1024` (`:63-64`). 20 points of 13.7 MB are about 274 MB plus the SD copies, so `keep` still
limits first. With a small `max_mb` a script keeps up to about 9 % fewer points.

**Old cores read it.** The loader of lazpy.6 and lazpy.7 is Azahar's own (no patch on main touches `savestate.cpp` or
`zstd_compression.cpp`). It takes the unpacked size from the frame head, which `ZSTD_compress` writes at every level. Tried in phase 30 with
lazpy.6 on the Mac (row S3, on the patch's earlier form); lazpy.8 to lazpy.7 is from reading only and is not promised.

**"1.10" after "1.9".** Searched `tools/`, `tests/`, `.github/`, `host/`, `examples/`, the Makefile and `runs/p31`: nothing orders versions as
text in a way that breaks. `check_darwin_make.sh:14` sorts with `-v:refname`; the sort in `test_release_fixture.py:24` only sets the order of the
tests. For later: `-lazpy.1` is a prefix of `-lazpy.10`. What does break is in section 4 (names written into scripts).

## 2. Review findings on 35279b2a
| Finding | State |
|---|---|
| 5 | Closed: the kept-buffer code is cut |
| 6 | Closed for the PC's development build. GitHub's compiler builds 0037 for the first time in step 5 |
| 7 | Closed on the early returns (`DropState`). Accepted: if the size is asked for and the save never follows, the buffers stay until the next save or the end |
| 8 | Closed: second legal look |
| 18 | Open, only suspected, in the call log (0039), already in 1.9.0. `core/patches/0039` is the same on the branch. Keep it in the item's notes |

## 3. Every place that changes in commit C
| Place | Change |
|---|---|
| `core/PIN:8`, `core/PIN-nokeys:13`, `core/patches/0005-lazpy-version.patch:9`, `core/README.md:10,23,43` | lazpy.8 |
| `host/pins.h:11-13` | add `-lazpy.8` to the list, its text and the comment |
| `tools/release_check.py:85` | `RELEASE_REV = "8"` |
| `pyproject.toml:7`, `python/libazahar/__init__.py:22` | 1.10.0 |
| **`tests/data/allowed-skips/w7.txt`** | **missing on the branch:** add `test_p30_states_live.py::* => ^needs a core with the fault switches on \(a dev build\)`. The branch has it only in `linuxlive.txt` and `winlive.txt`; without it the PC's full suite ends red after half an hour |
| `docs/USING.md` "Lighter points" (branch :1455), `:2014` (the `LAZ_ANY_CORE` row), `:2119-2132`, `:2145`; `README.md:10,18`; `STATUS.md:3-31`; new `docs/release-notes/v1.10.0.md` | the texts of section 6, "in preparation" |
| `docs/storage/in-use.tsv`, `docs/map/runners.md` | rows for `runs/p32`, `rel32`, the PC fixture; the rows of `runs/p16`, `p25`, `p29`, `p30`, `p31` are freed only when 1.10.0 is public (old cores, scripts, evidence) |

Later, as in phase 31: `NOTICES.md` (made from the release build, 40 patch sums) in step 3; `tools/fetch.sh:28,31,59,67-69,73-74,76-77,228` in P2;
`docs/CI.md:58`, `examples/ci/macos.yml:27` in P3. Not to change: "lazpy.7" in `host/controls.c:479,502,520`, `_calls.py`, `_draws.py` and
`USING.md` 12u and 12v (it is the oldest core that has the call), and `test_abi.py`.

## 4. The scripts: `runs/p32` from `runs/p31`
`vars.sh` is not the only file with names in it. **Copy scripts only**: never `word-push`, `word-publish`, `*.ok`, `*.sha`, `*.at`, `pc.txt` or
any output, because the old words and marks would count as given.

| File | Fix |
|---|---|
| `vars.sh` | `V=v1.10.0 VER=1.10.0 PREV=v1.9.0 CARRIED=v1.9.0 BRANCH=release-1.10.0 CORE_TEXT=lazpy.8 PREV_CORE_TEXT=lazpy.7 LAZPY_REV=8`, `rel32`, `SRC_SUMS`, `FIXTURE_PREV`, `REL_DIR`, `STAGE1`, `WIN_FIXTURE=/d/lazpy/p32/fixture-v1.9.0`; `INH`, `ABI`, `PROTO` stay; `APPS` = a copy of p31's |
| `send-pc.sh:8` | It takes `$PREV`'s core for the lazpy.6 slot, which would now be lazpy.7. New variable `OLD6_ZIP_WIN` = v1.8.0's Windows zip |
| `lib.sh`, `after-ci.sh`, `pre.sh`, `stage.sh`, `clone-pc.sh`, `guard.ps1`, `pc/cenv.sh`, `pc/job.sh`, `quiet-f2.sh`, `send-pc.sh:11-15`, `test-dry.sh:7,12,33,65`, `push.sh:12`, `publish.sh:12` | `p31` paths to `p32`; the PC job's folder is `C:/lazpy/w/p32`; the variables `P31_ROOT` and `HERE31` become `P32_ROOT` and `HERE32` everywhere |
| `pc/job.sh` | fixture v1.8.0 as in line 20 and a new line for v1.9.0, `mkfixture.py v1.10.0`; first look = end to end, `test_release_fixture.py`, `test_state.py` (the other state files run in the full suite) |
| `gates-mac.sh` | the suite parts become the five state files, `test_release_fixture.py` and `test_state_cores_live.py` of section 7, with `LAZ_P30_RUN=runs/p32/s3`; its lock name |
| `clone-mac.sh:24-25` | `--tests` = `test_release_fixture.py`, `test_state.py`; its lock name |
| `p3.py` | the texts it replaces are 1.9.0's; each must stand exactly once |

Pass: `test-dry.sh` and `clone_check.sh --dry-run` end 0, and `grep -rn 'p31\|1\.8\.0\|lazpy\.6' runs/p32` shows only lines that mean the old thing.
Planted fault: `word-push` taken away, `push.sh p1` refuses.

## 5. Order
| Step | What | Who | Side by side |
|---|---|---|---|
| 0a | DONE 2026-12-26. On the PC: copy the v1.9.0 fixture to `D:/lazpy/p32/fixture-v1.9.0`; `diff -r` empty, `core_sha256` as above. Before any clean-up there | main | with 0b |
| 0b | `runs/p32` (section 4), draft texts (section 6), dry runs. No commits, no push | one sonnet lane | with 0a, 1 |
| 1 | Merge `p30-states` (trial merge clean: 6 files); section 3; `make check && make && make test-version && make test-host && make build/mic-gate` (test-host alone leaves an old `build/libazhost.dylib`, which refuses lazpy.8), fast tests, `docs_check`. This is **C** | main | - |
| 2 | Source audit `v1.9.0..C`: 0037 as merged, 0005, the texts | release-legal-audit | with 3 |
| 3 | Mac release core in worktree `rel32`, Mac gates, `NOTICES.md`, fixture v1.10.0. `rel32` gets its own `dl/azahar-src/build-src`. Commit = **P1**; pushcheck on P1 | main | with 2 |
| 4 | **Guy's word: push.** `push.sh p1`, branch `release-1.10.0`, not `main` | Guy, main | - |
| 5 | `core-win64` and `host-bin` on GitHub, then `after-ci.sh` | main | - |
| 6 | PC first look on GitHub's DLL | main | with first staging, pins |
| 7 | "Tested" texts and pins = **P2**; the text gate of `phase-31.md:39` with `v1.10.0.md` and `1\.9\.0\|lazpy\.7`; `tests/fetch_fallback.sh` by hand; second staging; `pre.sh`. No commit after this until the tag | main | - |
| 8 | Fresh installs, Mac and PC (the PC's one full suite) | main | both, with 9 |
| 9 | Audit of the staged files and C..P2 (`NOTICES.md` is made between C and P1) | release-legal-audit | with 8 |
| 10 | **Guy's word: publish.** `push.sh p2`, `publish.sh draft`, `publish.sh go`, `push.sh main` | Guy, main | - |
| 11 | Install from GitHub on both machines; P3; records; delete the branch; ClearCache for this project | main | - |

The two words can be asked for in one message, but each is written down only after Guy gave it. A core fix after step 3 voids 2, 3 and all later steps.

For scale, laz-3100's logged times: Mac core 9 minutes; Mac gates with a full suite 15 and 20 minutes; PC first look 2 minutes; PC fresh install
31 minutes; Mac fresh install 47 s; publishing to installs from GitHub 3 minutes.

## 6. Texts
**Speed sentence** (file saves, because a rewind point is one): "Saving a state is faster. On one quiet Windows PC, with development builds of the
core, saving a state to a file took 0.32 s instead of 0.65 s in a large 3D scene, and 0.21 s instead of 0.47 s in this project's 3D test app. The
state files were 9 % and 7 % larger. Loading changed little: 0.73 s instead of 0.81 s in the
large scene, no clear difference in the test app. Copying the SD folder, which is part of every rewind point, is unchanged.
Not measured on a Mac or with the released files."

Source: `runs/p30/states/s1.log` (2026-12-26, level 1, medians). Do not write "rewind is twice as fast": only the save was measured.

From the second legal look: write "A state is written into one buffer that starts at about the size of the last one and is packed in one piece,
with two copies less than before", never "one copy less" or "without a further copy". Say "The files are a little larger." The texts of
1823a9aa can be used again with these changes; "No measurement shows that yet" goes. The merge message names S1's result.
Upgrading: core and host go together; 1.9.0's host refuses lazpy.8; the live protocol is still 10.

## 7. Test plan
| Behaviour | Exact input | Tool, where | Pass | Planted fault |
|---|---|---|---|---|
| The core is a clean release build of C | the core of `rel32` | `gate_f2.py`, Mac | 0 FAIL, no `LAZPY_FAULT` in the file | carried: gate_f2's own |
| Old states load on lazpy.8 | fixtures of six releases (Mac), v1.8.0 and v1.9.0 (PC) | `test_release_fixture.py` | 0 failed, 0 skipped | carried: S2's cut states |
| States cross with lazpy.6 both ways, level 1 | test app, `LAZ_CORE_OLD6`, `LAZ_P30_RUN=runs/p32/s3` | `test_state_cores_live.py`, Mac | same frames and picture | its `LAZ_TEST_PLANT_RED=1`, carried |
| Save, load and rewind work, memory does not grow | test app | `test_state.py`, `test_state_3d.py`, `test_raw_state_live.py`, `test_p16_state_paths_live.py`, `test_p21_live.py`: Mac gates and the PC's full suite | 0 failed; `test_raw_cycles_do_not_leak` passed, not skipped | carried: 0037 changes no test |
| Nothing else moved | the recorded default run | `p11_e2e.py --phase 16`, both systems | 0 FAIL, golden equal | carried |
| A failed save leaves no file | needs a development core | S4, carried | - | - |
| The staged files install and run | the 14 files, fresh clone | `clone_check.sh`, both systems | quickstart ok; PC: full suite 0 failed, `skips_check` 0 problems | the `w7.txt` line left out: the list check names the test (seconds, on a small junit file) |
| 1.9.0's host refuses lazpy.8 | new core in the v1.9.0 clone | `clone-mac.sh` | "refused (accepted: ..." | - |
| The new fixture is of the shipped core | release test app | `mkfixture.py v1.10.0`, both systems | `core_sha256` = the shipped file | `gates-mac.sh --check-fixture` with another sum |

**Size.** Since v1.9.0 `host/`, `python/`, `testapp/`, `tests/` and `tools/` are unchanged on main, so the call log, draw list, live verbs, S1, S4 and
all planted faults carry. What runs again does so because the core file is new: `gate_f2` and end to end judge the file, the state tests judge the
one path that changed, on each compiler once. **One full suite, on the PC**, in the fresh install: it is the first run of GitHub's build of 0037 and the
only one that proves the staged files as a user gets them. **No full suite on the Mac**: same source, and the state path has its own files there. If a
Mac gate is red for a reason outside the state path, the Mac suite runs once. The speed run is not repeated; the notes say what it was measured on.

## 8. Risks
- GitHub's compiler (link-time optimisation) meets 0037 for the first time in step 5, after the push. Red there: fix, new C, new Mac core.
- The recorded start-up tick count moved in 1.9.0 because the test app grew. The app is unchanged now; if the end-to-end check is red on it, find out why, do not record it again.
- A second copy of the PC fixture is the only guard against losing it; the DLL itself is in `runs/release/v1.9.0`.
- Linux and a real 3DS: not tried, and the notes say so. GitHub's test machines get one retry, then "not run".
- PC and Mac are shared: every PC job takes `D:/lazpy/p8/pc.lock`, every Mac gate takes `tools/maclock.sh`.

## 9. What needs Guy
1. Push of `release-1.10.0` (step 4).
2. Publishing 1.10.0 (step 10). It also covers moving `main` on GitHub, the small commit after the release (P3) and deleting the branch there.

## 10. Review
Rev 1, 2026-12-26 14:47: the review (`docs/reviews/phase-32-review.md`, GO WITH CHANGES, 0 blockers, 7 SHOULD, 7 NIT) is worked in, all accepted.
