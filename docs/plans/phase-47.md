# Phase 47: finish Linux (1.14.0 if steps A and B are green when round 3 starts, else 1.15.0)

Rev 1, 2026-12-29, opus planner, after one opus review (`docs/reviews/p41-47-review.md`). Nothing was run. [C] checked, [A] assumed.

## 1. What and why
Linux x86-64 builds on GitHub's Ubuntu 24.04 and runs the emulator tests on software Vulkan. The last `test-linux` run is from 2026-12-25 09:17 UTC (51761587694, core lazpy.6): 105 passed, 164 skipped,
14 errors in the set-up [C]. A fix merged later that day turned those 14 into skips (item 2900: "22 skipped, 0 errors after" [C]). So the job may be green today, but most of the skips are there because the machine lacks our test apps,
and cores lazpy.7 and .8 have never run there. No Linux file is released (`README.md:52` [C]). The aim: the tests **run**, files to download, `fetch` that works, and honest words about what nobody has seen.

## 2. What can be proven without a Linux machine of our own, and what cannot
| Provable on GitHub's machines | How |
|---|---|
| All tests under `source_app`, `probe_app`, `camnfc_app`, `uds_app`, `sdopen_app`, `files_app` and tone, skipped today (`tests/data/allowed-skips/linuxlive.txt` [C]) | build the test apps in the job (section 3) |
| Two copies at once, and that slots work | `test_pool_live.py`, left out today (`test-linux.yml` [C]), with 2 copies |
| The *released* files start on another system | Debian 13 and Fedora 45 in containers, software Vulkan: `fetch`, `doctor`, one picture. (Fedora 40 and 43 have ended; 44 and 45 are alive [C, endoflife.date]) |
| No key bytes in the core | the present search (`test-linux.yml` [C]), in the release job |

| **Not provable; the release says so word for word** |
|---|
| "Never run on a real graphics card or its driver (NVIDIA, AMD, Intel) on Linux." Pictures may differ there, and speed is unknown |
| "Not run on a Linux desktop, on ARM Linux, or in WSL. Needs glibc 2.39 or newer (Ubuntu 24.04, Debian 13)." [A: 2.39; step C reads the real number from the files] |
| "Linux states and picture sums were compared only on software Vulkan." `test_stencil_readback_counts` stays left out: cleared depth reads back wrong [C] |
A cloud machine with a graphics card for one hour would close the first line for one card. It costs a little money and an account, so it is Guy's choice, not a gate.

## 3. Design
1. **Test apps in the job.** A first job runs in the devkitPro image `devkitpro/devkitarm:20260610`, pinned by digest [C, Docker Hub]; the image has no `makerom`, so that comes from its release page, pinned by sha256. It prints its compiler's version
   (the PC builds with r67.1, the Mac with r68). It hands on, for one day: `.3dsx` and `.elf` of testapp, probe, camnfc, uds, sdopen, tone and connect, `testapp-files.cia` and `.elf`, and `LICENSE`. In the same commit the matching rows leave
   `linuxlive.txt` and `LAZ_OPTIONAL_INPUTS`, else a missing app would still pass. Anyone signed in can download a public repo's job files, so **the auditor gets one line before step A is pushed**: seven of the eight apps have
   not been through an audit as binaries. The rule "nothing with a binary leaves a job" stays for the core. The Windows and macOS live jobs can use the same job later.
   Fallback when the image fails: a `testapps` zip built on our Mac as a release file, pinned in `tools/fetch.sh` like `testapp.3dsx` is now.
2. **Release files:** `azahar_lazpy_libretro-<version>-linux-x64.zip` (core, `NOTICES-linux-x64.md`, `SOURCE.md`, `LICENSE`) from a new `core-linux.yml` after the pattern of `core-win64.yml` (build, key search, load test,
   attest [C]); `libazahar-py-host-<version>-linux-x64.zip` as a third job in `host-bin.yml` [C]. OpenSSL is linked in from our pinned build (`tools/build-core-linux.sh:49` [C]), so the notices name it, and its
   source is on the release already. The C++ library: linked in or needed from the system? Read from the built file (`readelf -d`), and the notices follow.
3. **Fetch:** pins and the Linux branch in `tools/fetch.sh` (today it stops at `:119` [C]); `tools/mkpins.py` carries them into the package's `fetch`. The Vulkan loader comes from the system (`libvulkan.so.1`,
   `python/libazahar/_paths.py:17` [C]); `doctor` names the package to install when it is missing.
4. **Release tools:** Linux rows in `tools/release_check.py` (`HOST_KINDS`, `:190` [C]) and `tools/mkrelease.sh`; the checks for home paths of build machines exist [C, `:405`].

## 4. Gates
- **G5, green:** every test under the seven inputs of section 2 runs and passes; every other skip is on the list with a reason that is still true. Real Linux faults are fixed, or at
  most 3 stay as named known faults in the release text, none of them in basics (start, input, pictures, states, memory).
- **G6, strangers:** the released zips, fetched by the command, make the test app's picture in Debian 13 and Fedora 45 containers; on Ubuntu 24.04 (L1's machine) one `fetch` and `doctor` is enough.
- **When:** A and B green at the start of round 3: C and D run then, and the files go out with 1.14.0 and core lazpy.8, so `pip install` works on three systems from its first day. Else 1.15.0. Linux never holds a release back.
- **Fallback:** G6 fails on one system: it is listed as "does not work yet". It fails on Ubuntu, or the audit stops the core file: no Linux files; the green job and the build steps still ship, and the reason is written down.

## 5. Steps
| Step | What | Who |
|---|---|---|
| A | one run of today's `main` first, to have a true starting picture; then the test-app job; read what shows; correct `docs/status/README.md:13` | sonnet (`runs/p41/briefs/47-A.md`); main loop pushes and starts the jobs |
| B | fix what the newly running tests show | sonnet; opus only if it is in the core |
| C | `core-linux.yml`, host job, notices, fetch, release tools | sonnet |
| D | containers (G6), README, guide ("Linux not yet" or "not on Linux" stands on 15 lines [C, grep]) | the same lane |
| E | the as-built review of the release it goes into; then the legal audit with the new files | opus; `release-legal-audit` |

## 6. Test plan
| # | Behaviour | Input | Tool | Pass | Red (planted fault) |
|---|---|---|---|---|---|
| L1 | the present suite, whole | the test apps of the job | `test-linux.yml`, once per core | G5 | one test app not handed over: the skip check turns red (proven locally with a planted result file) |
| L2 | released files work elsewhere | the zips, Debian 13 and Fedora 45, 1 picture each | a small job by hand, once per release | the picture equals Ubuntu's (`images.compare` if sums differ by driver version) | loader package left out: `doctor` must name it |
That `fetch` picks the right Linux files is a row of P1 (phase 43), not a test of its own.

**Size.** Too narrow? Yes, for real graphics cards, and nothing here can change that; the text says it. Overkill? No new tests; two containers because each has another C library and driver version.

## 7. Risks
| Risk | Answer |
|---|---|
| Tests with 3-4 copies are slow or time out on GitHub's 4 processors | step A reads the times; such a test becomes a named row in the list, with the reason |
| People expect it to work on their card | "unproven" in README, release text and `doctor` on Linux; reports by `doctor` output and one picture |
| GitHub's queue or a red machine | one retry, then "not run" is written; it does not hold the release |
| Two licences more in the binary | notices are made from the build, and the audit reads them |
