# Phase 31: release 1.9.0, the changed numbers

The route is `docs/plans/phase-27.md`, step for step (roadmap-3 section 5). This file holds only what differs.
Written on branch `p31` (from `p30`, 2690d90b) by laz-3100 preparation. Scripts: `runs/p31/` (git-ignored), names in `vars.sh`.

## 1. The numbers
| Name | 1.8.0 | 1.9.0 |
|---|---|---|
| Version, tag, branch | 1.8.0, `v1.8.0`, `release-1.8.0` | 1.9.0, `v1.9.0`, `release-1.9.0` |
| Previous release / release that built the previous cores | v1.7.0 / v1.6.0 | v1.8.0 / v1.8.0 |
| Core text, host ABI, live protocol | lazpy.6, 12, 9 | lazpy.7, 13, 10 |
| Patches, exports | 36, 39 | 39, 44 |
| Source tar's sums (`SRC_SUMS`) | `runs/release/v1.6.0/SHA256SUMS` | `runs/release/v1.8.0/SHA256SUMS` |
| Test app and its source tag (`INH`) | v1.0.0 | v1.0.0, unchanged |
| Kept old cores | lazpy.2, 4, 5 | lazpy.2, 4, 5 and lazpy.6 (`runs/p30/core-lazpy6/`, `LAZ_CORE_OLD6`) |
| Saved-state fixture that must load | v1.6.0 | v1.8.0 (Mac `runs/release-fixtures/v1.8.0`, PC `D:/lazpy/p29/fixture-v1.8.0`) |
| Files in the release | 14 | 14 |

The Mac core is **built new**: phase 30 changed patches, so nothing of 1.8.0's core carries. The release core has no fault switch and is not the dev core of phase 30.

## 2. Every place that names a version, ABI or protocol
Lines as on `p31`. "Done" = already right on the branch; "wait" = only with the real files or the tag.

| Place | What | State |
|---|---|---|
| `pyproject.toml:7`, `python/libazahar/__init__.py:22` | 1.9.0 | in the texts commit of this preparation |
| `core/PIN:8`, `core/PIN-nokeys:13`, `core/patches/0005-lazpy-version.patch`, `host/pins.h:11-13`, `host/controls.c:479,502,520`, `tools/release_check.py:85` (`RELEASE_REV`) | lazpy.7 / "7" | done |
| `host/azhost.h:10`, `python/libazahar/_abi.py:68` | ABI 13 (`AZH_STATE_META_ABI` stays 3) | done |
| `tests/python/test_abi.py:86` | the list of old hosts ends at 11; add 12 | open |
| `python/libazahar/_live_proto.py:33` | protocol 10 | done |
| `core/EXPORTS`, `core/README.md` | 44 names; lazpy.7 | done |
| `.github/workflows/*`, `docs/CI.md:53`, `tools/clone_check.sh`, `tests/data/allowed-skips/` | `old6_core`, `--old6-core`; the PC's `objdump` skip (`w7.txt:77`) | done |
| `README.md`, `STATUS.md`, `docs/HOST-API.md` (ABI 13 section), `docs/USING.md`, `docs/release-notes/v1.9.0.md` | "in preparation"; "from 1.9.0" | in the texts commit of this preparation |
| `tools/fetch.sh:59` (`REL_TAG`), `:67-68`, `:73-74`, `:76-77`; comments `:28`, `:31`, `:69`, `:228` | the pins together (`runs/p31/pins.py`); `:61` stays v1.0.0 | wait (step 9b) |
| `docs/CI.md:56-58`, `examples/ci/macos.yml:27` | v1.9.0; the tag must exist first | wait (P3, `p3.py`) |
| `NOTICES.md` | made from the build that ships (`tools/mknotices.py`): 39 patch sums, `lazpy/calls.cpp`, `lazpy/draws.cpp` | wait (step 4) |
| `docs/storage/in-use.tsv`, `docs/map/runners.md` | rows for `runs/p31`, the build worktree, the release | open (step 0, main) |

Gate at P2: `git grep -niE "not released yet|in no release|no release carries|not run (on it )?yet|has run on it yet" -- README.md STATUS.md docs/USING.md core/README.md docs/release-notes/v1.9.0.md` is empty, and `git grep -nE "1\.8\.0|lazpy\.6"` in the same files leaves history lines and "older than" lines only. The words "in preparation" go with P3.

## 3. Old against new (roadmap-3 section 6)
| Pair | Must | Proof |
|---|---|---|
| A state of lazpy.5 or lazpy.6 on lazpy.7, same system | loads | `test_release_fixture.py` with the v1.8.0 fixtures, both machines |
| A state of lazpy.7 on lazpy.6 | loads; not promised | `test_state_cores_live.py`, carried from phase 30 while the files are unchanged |
| Core lazpy.6 with 1.9.0 | old calls work; new ones "needs core lazpy.7" | the same file |
| Core lazpy.7 with 1.8.0's host | refused by its version list | once, step 11 (`clone-mac.sh`) |
| ABI 12 host with 1.9.0's Python | "host abi 12, Python abi 13" | `test_abi.py` (the open row above) |
| 1.9.0 client on a 1.8.0 session, and the other way | old verbs work; new ones name protocol 10 | `test_p30_verbs_live.py` |

## 4. Tests (roadmap-3 section 5: only what belongs to the shipped files)
| What | Where | Pass |
|---|---|---|
| The gates on the release core: `gate_f2`, end to end, `mkfixture.py v1.9.0` | Mac, `gates-mac.sh` | 0 FAIL; the fixture names the shipped core |
| `test_p30_calls_live.py`, `test_p30_draws_live.py`, `test_p30_verbs_live.py`, `test_release_fixture.py` from a fresh clone | Mac, `clone-mac.sh` | 0 failed, each file has a pass, fixture 0 skipped |
| The one full suite | PC, `clone-pc.sh` | 0 failed, `skips_check` 0 problems |
| Fixtures of v1.9.0 | **both** systems, kept | `core_sha256` is the shipped core's |
| Quickstart from GitHub | both, step 15 | ok |

Nothing of phase 30 runs again on an unchanged file ("carried when", `phase-27.md` section 2). The Mac's full suite of step 4 is run only as far as it is not carried. Not tried and said so in the notes: Linux, a real 3DS, an app that restarts itself, calls Azahar does not implement, geometry-shader draws.

## 5. Lessons of 1.8.0 (roadmap-3 section 5 and the run's notes)
- `tools/skips_check.py` reads each machine's own result file **before staging**.
- `tests/fetch_fallback.sh` runs by hand after the pins (step 9b): no suite holds it.
- GitHub's test machines get one retry, then "not run".
- `pre.sh` links the build worktree's `build-src`, not the main folder's (check 8 read old patched source).
- Copy a state fixture out of a release clone before the clone is deleted (phase 29).

## 6. Legal audit and Guy's two words
**Lighter states (patch 0037, branch `p30-0037`) are not decided.** This note and the sentences about them in the guide,
the README, STATUS and the release notes are one commit. If 0037 stays out, drop it. If it comes in: one more patch in
the table above and in `NOTICES.md`, its own test rows, the part that keeps the buffers cut first, and a Windows build
of it before the release.

New since `v1.8.0` for `release-legal-audit`: patches 0039 (call log) and 0042 (draw list), the changes to 0005 and 0026, and the wording. The log is a debugging tool for the user's own app; the privacy warning of `docs/USING.md` section 12u stands in the release notes too. Push of `release-1.9.0` (not `main`) and publishing each need Guy's own word; the main session writes `runs/p31/word-push` and `word-publish`.
