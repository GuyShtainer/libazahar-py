# Phase 43: pip install (first public package with 1.14.0)

Rev 1, 2026-12-29, opus planner, after one opus review (`docs/reviews/p41-47-review.md`). Nothing was run. [C] checked at the place or page named, [A] assumed. `py/` = `python/libazahar/`.

## 1. What and why
`pip install libazahar-py`, then `python -m libazahar fetch`, and scripts work, without cloning the repo. Today the package only works from a checkout: `_paths.py` finds the
host, core, MoltenVK and option profiles from the repo's root (`py/_paths.py:21-92` [C]), and the downloads are a shell script (`tools/fetch.sh` [C]).

## 2. Decisions
| Question | Answer | Why |
|---|---|---|
| Name | `libazahar-py` | the repo's name. Free on 2026-12-29: `pypi.org` and `test.pypi.org` answer 404 for it, and for `libazahar`, `azahar-py`, `lazahar` [C]. Import name stays `libazahar` |
| What is in the wheel | our Python, `LICENSE`, the two option profiles, the list of pins. No binary | small, one file for all systems; core, host, licences and source stay on the audited GitHub release |
| Tag | one `py3-none-any` wheel and an sdist | right for a wheel without binaries [C, packaging.python.org, platform compatibility tags] |
| Host in platform wheels? | No, not now | saves a 0.1-0.2 MB download, but needs 3 wheels and a second place with binaries to audit. Core (9-14 MB zip) and MoltenVK must be fetched anyway |
| When is it downloaded | only by the command `fetch`; never by `import` or `Emulator()` | no surprise downloads in tests or offline; the error names the command |
| Where to | `cache_dir("bin-<version>")` (`py/_paths.py:46` [C]), a folder per version | an update never mixes host and core; deleting it is safe |
| Linux | `fetch` says "no Linux file is released, build from source" until phase 47 C | true today (`tools/fetch.sh:119` [C]) |
The profiles matter: `lazpy_profile()` returns None when its file is missing (`py/_paths.py:78` [C]), so a package without it would run and quietly lose exact repeats.

## 3. Design
1. **Paths.** Order: the `LAZ_*` variables; a checkout (`LAZ_ROOT` set, or the root holds `core/PIN`); the per-user folder. In a checkout nothing changes. The two profiles are kept as copies in `py/data/`; a check
   fails when copies and originals differ.
2. **`fetch`** (`py/_fetch.py`, standard library): `python -m libazahar fetch [--force] [--testapp]`. Per system: core zip, host zip, MoltenVK on macOS. It downloads
   to a `.part` file, checks size and sha256, unpacks only the names it expects, then renames; two calls at once end with one good folder. Exit 0, or an error that names
   the URL. **Licences:** `LICENSE`, `NOTICES.md` and `SOURCE.md` of each zip are kept in a folder per zip (the macOS host zip has no `NOTICES.md`, `fetch.sh:258` [C]), and `MoltenVK/LICENSE` of its maker's archive [C, read with
   `tar -tf`] beside its library. The last line prints where the licences and the source are.
3. **One list of pins.** `tools/fetch.sh` keeps its pins; `tools/mkpins.py` writes `py/data/pins.json` from it: per system and file the **full URL, size and sha256**; `--check` runs in the fast tests.
4. **`doctor`** boots the test app for 60 frames. Outside a checkout it uses the one `fetch --testapp` stored; today a missing app prints "skipped" and counts as good (`py/_cli.py:754-759` [C]).
   Error texts that name `make` or `tools/fetch.sh` (`_abi.py:202`, `emulator.py:810`, `_paths.py:34` [C]) name `python -m libazahar fetch` outside a checkout.
5. **Workflow `pypi.yml`**, started by hand with a tag and a target. Job 1, no rights: checkout of the tag, wheel and sdist, their files against an allow list. Job `testpypi`, job `pypi`: each only
   downloads the built files and uploads them with `pypa/gh-action-pypi-publish` (v1.14.3, commit `7245906f…` [C, GitHub API]), `id-token: write` on that job alone, in the environment of the same name. Three limits: the action runs only in **Linux** jobs and not
   from a **reusable** workflow [C, its README], and a workflow started by hand must first be on the **default branch** [C, GitHub docs]. Building in the publishing job is unsupported; signed proofs of origin come by default since v1.11.0
   [C, packaging.python.org publishing guide]. Actions are pinned by commit. No token is stored.
6. **Order.** (1) **Audit** of wheel, sdist, page text and download path. (2) Guy's word, for both places by name. (3) Trial on TestPyPI: `1.14.0rc1`, pins on the public 1.13.0 files. (4) GitHub release 1.14.0 public, files checked.
   (5) Wheel with the final version and pins; if it differs from the audited one in anything else, audit again. (6) TestPyPI, then PyPI, Guy presses Approve. **Nothing is uploaded to either place before (1) is clean and (2) is said.**
   A broken version is "yanked", never replaced: a file name cannot be used twice, also after deletion [C, docs.pypi.org]. Fix = next patch version.
7. **The page text** is `README.md`: relative links break on PyPI, so the links a stranger needs first (install, guide, licence, status) are full links.

## 4. What only Guy can do (about 15 minutes [A], once; the coordinator writes the click list with `RealSteps`)
1. An account on pypi.org and a separate one on test.pypi.org [C, publishing guide]: a **verified mail address**, two-factor sign-in (required on pypi.org [C, docs.pypi.org]; TestPyPI not checked), the **recovery codes stored**. The account
   name is shown publicly on the project page, so choose it with that in mind.
2. On each: account, Publishing, add a *pending* publisher for GitHub: project `libazahar-py`, the repo's owner and name, workflow `pypi.yml`, environment `pypi` or `testpypi` [C, docs.pypi.org "creating a project through OIDC"].
3. On GitHub: settings of the repo, Environments: make `testpypi`, and `pypi` with Guy as required reviewer and **"prevent self-review" off**, or the only reviewer cannot approve a run started under their own account [C, GitHub docs].
4. The word for the first upload to TestPyPI and PyPI, after the audit; then the Approve click for `pypi`.
A pending publisher does **not** hold the name until the first upload [C, same page]. So 1-3 come early; if the name is taken meanwhile, `libazahar` is next.

## 5. Steps
| Step | What | Who |
|---|---|---|
| A | paths, profiles, `fetch`, pins, `doctor`, error texts, P1 | one sonnet lane (`runs/p41/briefs/43-AB.md`) |
| B | `pypi.yml`, README ("Install"), guide sections 1-2a, RELEASING list. No upload, the workflow is not started | same lane |
| C | common as-built review with 41, 42 and 46 part 1 | opus |
| D | legal audit of wheel, sdist, page text and download path | `release-legal-audit` |
| E | after a clean audit, Guy's steps 1-4: TestPyPI trial (P3), then the release phase uploads | main loop; Approve: Guy |

## 6. Test plan
| # | Behaviour | Input | Tool | Pass | Red (planted fault) |
|---|---|---|---|---|---|
| P1 | order of paths; `fetch`: good files, wrong sum, a zip with a name it does not expect, cut download, second call downloads nothing; per system the right files (Linux: the clear refusal until 47 C) **and licence names**; error texts outside a checkout; pins equal `fetch.sh` | a `file://` release folder made in the test (as `LAZ_RELEASE_BASE` does for `fetch.sh` [C]) | fast pytest | files at their places, or a clear error and nothing left | sum check skipped; the Windows zip's pin used for macOS |
| P3 | it works for a stranger | the wheel from the index, empty environment, no checkout, real downloads | the TestPyPI trial, once per release: GitHub's macOS machine (it passes the emulator suite, STATUS.md:356 [C]); our **PC** for Windows. GitHub's Windows machine has no Vulkan [C, `test-windows-live.yml:2`]: there only install, `fetch`, import | `doctor` with a **real 60-frame boot** (not "skipped"), exact profile in use, one picture, one `live start` and `stop` | (today's package fails this by itself) |

**Size.** Too narrow? Old macOS is not tried; Python 3.10 up is in the fast tests [C, `test.yml`]. Overkill? The emulator suite is not repeated from the wheel: same Python files. The allow list in job 1 is a build check, not a test.

## 7. Exit gate
P1 and P3; the audit says shippable. **Fallback** when an account, the word or the approval is not there on release day: 1.14.0 goes out on GitHub as always, the wheel is attached to that release
(`pip install <URL of the wheel>` works the same), PyPI follows when Guy has a minute. No other phase waits for it.

## 8. Risks
| Risk | Answer |
|---|---|
| The project's name contains another project's name | the audit rules on it; the page says it is not made by the Azahar team |
| A stranger takes the name first | section 4 early; second name ready |
| macOS refuses a downloaded library | files fetched by Python carry no quarantine mark [A]; P3 shows it |
| macOS empties the cache folder | the error names `fetch`; nothing of the user's is kept there |
