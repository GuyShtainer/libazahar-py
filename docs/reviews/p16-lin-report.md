# p16 lane lin: Linux (read-only research; nothing changed in the repo, no CI run, no push)
Tags: [M] measured (a log/number we have), [R] read in source (file:line), [I] inference. Not checked: no Linux box, no CI run, no apt-package
list proven on ubuntu-24.04, no timing on a GitHub runner, AZ's .ci docker image contents.
Paths: repo = projects/libazahar-py (main, HEAD e972b7d); TK = toolkit docs/pc-worker.

## 1. Is the old port-linux still here?
- NO. [R] `git branch -a`, `for-each-ref`, `log --all` (only 2 item-500 doc commits match "linux"): only `port-win-v1` exists. port-linux lived in the PC
  worker's clone `~/3ds/lazpy-port` (TK/GPU-PLAN-v3.md:122), cut on old main 14f2036; the G8d rewrite made that hash unknown here
  (`git cat-file 14f2036` fails). Its bundle head 0fd7e1f (later c958f16, TK/HANDOFF.md:105,114) is not in this repo, and not on the Mac:
  `~/3ds/lazpy-port` is missing, no port-linux bundle found by find (only runs/p7/port-win-v1.bundle). [R item 500:37-80]: PC worker said it would
  "rebase port-linux via docs/commit-map-g8d.tsv" after v1.0.0; that never landed (`docs/plans/phase-7.md:509` put Linux out of scope).
- What IS reusable: the change table, TK/GPU-PLAN-v3.md:322-339 (section 5) and the logs TK/lanes/L5a.md, L5b.md, L6.md, TK/linux-spike-result.md.
  Cost to reuse = re-do the ~13 edits by hand from that table (about 200 lines per item 500:37); no cherry-pick possible. [I]
- Already done on main by the Windows port (so not needed again): `LAZ_VK_DEVICE` (host/vk.c:~400-425), host/plat/azh_plat.h (O_BINARY, azh_replace,
  azh_fsync, POSIX branch ready), `-Wno-unused-result` is NOT on main (review: docs/reviews/phase-7-review-1.md:168).

## 2. Every place that assumes macOS or Windows (current main)
Host C (host/ = 8492 lines total) [R]:
- Makefile:6 `ifeq ($(HOST_OS),Darwin)` clang half; :15-30 `.dylib`, `-dynamiclib -install_name @rpath`, `-Wl,-exported_symbols_list` (Mach-O list, underscore
  names, host/libazhost.exports), `-Wl,-rpath,@loader_path`. Windows half :83-168 (mingw). No Linux half: other HOST_OS builds nothing. Needs a third
  block: gcc, `-shared -fPIC`, a version script made from libazhost.exports (sed drop `_`, like the .def at Makefile:~113), `-ldl -lz -lpthread -lm`, rpath `$ORIGIN`,
  `-D_GNU_SOURCE`. `make check` (clang --analyze, Makefile:~37) is clang-only.
- host/sdcopy.c:1,4,48 `<copyfile.h>`, `copyfile(...COPYFILE_CLONE)`: macOS only. Linux: read/write copy (or `copy_file_range`/FICLONE).
- host/state.c:5-6 `CommonCrypto`, uses CC_SHA256_* names (:92); Windows aliases them at :20-26. Linux: add OpenSSL `SHA256_*` (needs libssl-dev) or a ~100-line own SHA-256 [I; port-linux used OpenSSL `-lcrypto`].
- host/api.c:849 `ru_maxrss` "bytes on macOS": Linux is KiB, needs x1024 (`peak_rss`). Real bug if untouched.
- host/vk.c:20-22 `MVK_DEFAULT_PATH` (dl/moltenvk/...dylib; Windows `vulkan-1.dll`); Linux: `libvulkan.so.1`. Texts say "MoltenVK" at vk.c:221,286, api.c:346,364 (text only; log line "MoltenVK log level" api.c:346 harmless).
  Nothing in vk.c is Metal/portability specific (grep portab/metal/APPLE: none). [R]
- host/azhost_main.c:17-20 `DEFAULT_CORE` `.dylib`/`.dll`: add `.so`.
- host/statemeta.c:80 uses `strtoll` already (old port-linux cast fix `int64_t*->long long*` may no longer apply; gcc 15 `-Werror=format-truncation` hit tests/host/test_statemeta.c:86 in L5a) [M L5a].
- host/core.c:92 `dlopen`, dbg.c:40: POSIX, fine; link `-ldl` (glibc 2.34+ has it in libc).
- host/hostmap.c, log.c, audio.c: POSIX mmap/pthread, fine. host/env.c:54, log.c:100: port-linux said no edit needed [I from L5a].
Python (python/libazahar) [R]:
- _paths.py:13 `MVK_DEFAULT` dylib path; :14 SUFFIX already gives `.so` for linux; :44-50 `mvk_path()` bare name only on win32: Linux must return bare `libvulkan.so.1`.
- _slots.py:45-52 and live.py:63-73: default dir `~/Library/Caches/libazahar-py/...` on non-Windows (works on Linux, wrong place; use `$XDG_CACHE_HOME`).
- _live_sd.py:54 `clone` (cp -c, :86) on darwin else `link`: Linux already uses `link`; test_live_sd.py:33 skips off darwin.
- _worker.py:293-368 parent-death watch is kqueue only; Linux has none, USING.md:490 documents "On Linux a worker ends only between batches". Fixable: `prctl(PR_SET_PDEATHSIG)` via ctypes [I, ~15 lines].
- _cli.py:434, _job.py:89 (Windows job object only), _live_holder.py, _live_spawn.py: win32 branches, POSIX path is the default branch = Linux ok [I]. _holder_pid uses `lsof` (_cli.py:~430): on ubuntu runner present or "unknown".
Tools/CI/tests [R]:
- tools/build-core.sh: :2,177,180 dylib names; :15 MACOSX_DEPLOYMENT_TARGET; :119-120,135-136 CMAKE_OSX_*; :66,81,148 `shasum -a 256` (Linux has `sha256sum`; `shasum` exists on ubuntu runner via perl but not guaranteed); :182-186 `strip -x`, `codesign`, `otool -L`; core/PIN-nokeys:`OPENSSL_PREFIX=/opt/homebrew/opt/openssl@3`, OpenSSL 3.6.5 static check via `strings` of libcrypto.a (:~105). tools/build-core-win64.sh is the template for a "from-Ubuntu, container pinned by sha" route.
- tools/fetch.sh:101-105 OS kinds mac/win/other; `other` gets MoltenVK (wrong); :44 MoltenVK-macos.tar; :66 core zip names macos-arm64; no Linux row, no `LAZPY_*_LINUX` sha.
- tools/release_check.py, mkrelease.sh, mknotices.py: macOS+Windows asset sets only (otool linkage :326, ZIP_NAMES :70).
- tests: tests/gate_c.py:274-278 `nm -gU` (Mach-O; Linux needs `nm -D --defined-only` and names without `_`), tests/gate_f2.py:31 `/usr/bin/otool`, tests/python/test_threads_live.py:37-38, conftest.py:36,91-92 + test_paths.py (dylib suffix), test_parent_death.py:26 (MID_BATCH_OK win/darwin), tests/python/test_p12_mic_host.py:37 (libazhost.dylib), tests/python/test_live_sd.py:33. test_lazpy_profile nice 20 -> Linux max 19 [M L5b]. test_k_threads objdump regex single space vs GNU two [M L5b].
- tools/maclock.sh Mac only. tools/fetch.sh `sha256sum` branch exists (:98) already.
- .github/workflows: test.yml (macos-15, Darwin-only Makefile guard), macos-live.yml, test-windows(.yml,-live.yml), core-win64.yml (ubuntu container cross build), host-bin.yml. No Linux job.

## 3. Building the core on ubuntu-24.04 x86-64
- AZ's own recipe [R AZ=dl/azahar-src/build-src/azahar-unified-source-2126.2]: `.github/workflows/libretro.yml:79-101` job libretro-linux: ubuntu-22.04, `apt-get install llvm` only (for llvm-strip), `cmake -DENABLE_LIBRETRO=ON -DCMAKE_C_COMPILER=gcc-12 -DCMAKE_CXX_COMPILER=g++-12 -DENABLE_LTO=OFF . -B build/linux-x86_64`; `cmake --build ... --target citra_libretro -j $(nproc)`. `.ci/libretro-ci.yml` (GitLab) same: gcc-12, LTO off, `-DENABLE_TESTS=OFF`. AZ builds libretro with its bundled externals (no Qt/SDL: CMakeLists.txt:165-178 libretro conflicts list), so apt needs are only cmake, ninja/make, gcc/g++, python, (our build) OpenSSL dev static, pkg-config, patch, xz. [I: ubuntu-24.04 default gcc 13/14 should work; port-linux built with gcc 15.2 on the PC [M L5a], so newer gcc is fine.]
- Measured [M L5a, TK/linux-spike-result.md]: WSL2 Ubuntu on the PC, `-j8`, core build ~6 min (spike: ~7.5 min incl. OpenSSL static build). Output `.so` NEEDED: libstdc++, libm, libmvec, libgcc_s, libc only; exports lazpy_movie_play, lazpy_read_memory, lazpy_threads, lazpy_write_memory (nm -D). build.inputs lines equal the Mac's (15 lines md5-equal).
- Link trap [M]: `-l:libjitterentropy.a` link error with a self-built OpenSSL unless `PKG_CONFIG_PATH` points at it (L5a). With apt `libssl-dev` static `libcrypto.a` + `libjitterentropy` interplay is untested here [I].
- Our pin builds from core/PIN-nokeys (our release asset, v1.0.0 URL works: 404 seen in the 11-13 spike was before the release; L5a used it fine). 0 patch rejects [M L5a].
- GitHub runner (public repo, ubuntu-24.04, 4 vCPU/16 GB; ~14 GB free on disk was the old figure, ~30 GB now [I, not checked]): time [I] ~25-45 min at -j4 (Mac incremental was 2 min, PC -j8 6 min, `docs/plans/phase-7.md:607` "CI build takes about 40 minutes" is for the Windows cross core). Disk: build tree on the Mac 1.0 GB (`du build-core/build`) [M] + 43 MB source + OpenSSL: fits easily.
- Cheaper alternative: skip building the core and use AZ's official `azahar-libretro-linux-x86_64-2126.2.zip` as the *stock* core (TK/GPU-PLAN-v3.md:302) — but it has no lazpy exports; useless for our tests except as a stock comparison.

## 4. Running with no GPU (lavapipe), model = test-windows-live.yml
- The Windows job [R .github/workflows/test-windows-live.yml]: installs host, fetches core+testapp (sha256-pinned), fetches Mesa lavapipe + Vulkan loader (tools/fetch-mesa.sh from MSYS2 packages), registers ICD in the registry, sets `LAZ_MVK=<vulkan-1.dll>`, checks `python -m libazahar doctor` line `vulkan: ...lavapipe|llvmpipe`, then `pytest -m slow` with `LAZ_REQUIRE_EMULATOR=1`, `continue-on-error: true`, timeout 90 min; stencil readback test deselected (lavapipe depth readback wrong). "Three dispatches in a row passed on lavapipe (2026-11-20)".
- Linux needs none of the Mesa-fetch machinery [I]: `sudo apt-get install -y mesa-vulkan-drivers libvulkan1` gives `libvulkan.so.1` + lvp ICD (`/usr/share/vulkan/icd.d/lvp_icd*.json`; exact file name not checked), then `VK_DRIVER_FILES=<icd json>`, `XDG_RUNTIME_DIR=/tmp`, `LAZ_MVK` unset (host default `libvulkan.so.1`). The same `doctor` lavapipe check applies.
- Measured [M linux-spike-result.md]: llvmpipe on the PC boots the testapp and 3DP's setup screen; 1 copy 355 fps (test app, light scene) vs Mac 2177; ~650 MB RSS per copy. Full slow suite on port-linux with dzn: 49 passed 7 skipped (same 7 skips as the Mac), ~18 min for the slow set [M L5b]; fast set 244 passed [M L5b]. With llvmpipe on a 4-vCPU runner expect the slow set at tens of minutes [I]; set timeout 90 min, `continue-on-error` as on Windows.
- Unknowns [I]: lavapipe on ubuntu-24.04's Mesa (24.x) passing the stencil/depth test as on Windows (that test already fails on Windows lavapipe); Vulkan 1.1 needed by AZ negotiation (libretro_vk.cpp:32) — lavapipe gives 1.3/1.4, fine.

## 5. Expected size
Port-linux: C side 6 commits, python side 5 commits + test fixes (L5a/L5b) ~200 lines (item 500:37). Fresh on current main [I]:
Makefile Linux block ~35 lines; sdcopy ~25; state.c SHA ~15 (OpenSSL) or ~100 (own); api.c 2; vk.c 3; azhost_main 3; python (_paths, _slots, live) ~15; _worker pdeathsig ~15 (optional);
build-core.sh Linux target ~40 (or a new tools/build-core-linux.sh modeled on build-core-win64.sh); fetch.sh/mkrelease/release_check Linux rows ~60 if a release asset;
tests/gates ~30; workflows 2 files ~120 lines YAML; docs (README:23 "Linux is not supported", STATUS.md:116,218, USING.md:490) ~30. Total ≈ 350-450 lines excluding release tooling.

## 6. What a GitHub-only proof can and cannot show
Can: host builds with gcc and warnings-as-errors; host C tests (test-host, test-version; 307981 checks [M L5a]); the Python fast set (244 [M]); the core builds from the pin with our 20 patches on x86-64 Linux, links no OpenSSL .so (readelf NEEDED); exports (nm -D); core boots the testapp on lavapipe and the slow suite (including determinism, states, shots, audio) passes; a `doctor` run.
Cannot: speed (shared 4 vCPU runner; software GL), real-GPU pixel fidelity (stencil/depth readback differs on lavapipe, a known deselect), other distros/glibc/Mesa/NVIDIA/AMD drivers, parent-death mid-batch, long soak, many-copies scale (cap, RAM 16 GB), hash equality with Mac/Windows frames (different Vulkan driver, not expected equal [I]). Also "no WSL on the PC" rule means the old spike route is gone; runner is the only machine.
Mac/Windows regression: Darwin block must stay verbatim (owner conditions, item 500:48-53); test.yml has a guard that Makefile Darwin commands equal v1.0.0's.

## 7. Choice: source only, or a release file too
- Source-only (recommended first, [I]): a `core-linux` workflow_dispatch workflow (copy of core-win64.yml's structure on an ubuntu-24.04 container pinned by digest) + `test-linux` fast on push + `test-linux-live` (lavapipe) with continue-on-error; README says "build from source on Ubuntu 24.04, proven in CI". Cost: workflows + the ~350 lines above; no legal gate.
- Release file too: needs ip-legal + release-legal-audit gate and Guy's own yes (item 500:44-45 "no Linux release asset without Guy and the legal audit"), a pinned container for reproducible build.inputs, NOTICES-linux (glibc/libstdc++ dynamic link vs static, Mesa not shipped), fetch.sh Linux row with sha, release_check.py Linux checks, mkrelease Linux stage (~100-150 more lines plus a release run). Benefit: users skip a 30-40 min core build. Do this as a second step after source-only is green, and only on Guy's word.
