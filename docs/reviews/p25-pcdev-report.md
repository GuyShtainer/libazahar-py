# laz-2500: phase 25 PC dev build (core lazpy.6 + Windows host ABI 12)

Source: branch p25, commit fdea356f. No tracked file changed, nothing committed or pushed.
Verdict: built and both load. All asked checks pass.

## Times (PC clock, Dec 24-25)
- patch series (src): 23:41:01-23:41:28, 36 patches, 0 rejects, tarball sha256 ok
- configure: 23:41:28-23:42:01
- core build (-j4, BelowNormal, checked on ninja and cc1plus): 23:42:01-23:56:37, 14 min 35 s
- host (`make all`): 12 s
- boot: held from 23:57 (2 emulator copies of another job already running, the PC's cap), run 01:27:58, 2 s.
  Part of that wait was my waiter's fault (zsh did not split the state line, so it never saw a free slot
  before its 90 min ran out).

## Files (sizes in bytes)
- core: azahar_lazpy_dev.dll, 85952087, sha256 817e8d052fa60fd339975396641542c5e7616eca674520ae673b0e2e1474285a
  (dev build: LTO off, unstripped; same sha256 on PC and Mac)
- host: azhost.exe 262575, sha256 65e385cc09e8919a34da28d9600cbd982f33c70752bca576acbd49446726d229
- host: libazhost.dll 3088781, sha256 d7a7e667e62a76039b4a8d69a5ab37ff392b4136bbd384485203eb08587a4121
- lazpy.5 core kept: runs/p25/core-lazpy5/azahar_lazpy_libretro.dll, 38844702, sha256
  ffc7e9fd2e4eb6afbbcb560192f6dcfb0224f45c935eac9de5c32080f1439490 (same on PC and Mac; the .dylib beside it untouched)
- Mac copy: runs/p25/pcdev/ (DLL, .sha256, patch/configure/build/job/check/host logs, exports.txt), 97 MB.
  The host binaries stayed on the PC.
- PC build tree: C:/lazpy/w/p25, 1.7 GB (build-dev 1.2 GB, source 415 MB). Upload folder D:/lazpy/p8/p25-dev, about 75 MB.

## Checks
- exports (objdump -p on the DLL): lazpy_ names = core/EXPORTS, 39 of 39 (`core_exports.py --compare` rc 0);
  25 retro_ names; `core_exports.py --check` PASS.
  The dev DLL also exports 6309 other symbols (6373 total), so "exactly the names of core/EXPORTS" holds for the
  lazpy_ set only. Not checked here: whether the release build (tools/build-core-win64.sh) trims them.
- imports: system DLLs only (ADVAPI32 bcrypt CRYPT32 KERNEL32 msvcrt ole32 SHELL32 USER32 WINMM WS2_32)
- host: `azhost.exe layout` -> abi=12
- boot (testapp.3dsx from runs/p25/H, 60 frames, azhost, headless): rc 0,
  `frames=60 wall=0.14 fps=431.6 shots=0 stop=frames first=1 last=60 vblanks=60 wall_ms_mean=2.32 batch=1 msg=""`
- version: host.log `core Azahar version 2126.2-lazpy.6`; retro_get_system_info says the same.
- `where free`: before the boot 8984 MB RAM, 0 other copies. At job start: C: 77 GB, RAM 8369 MB.
- lock D:/lazpy/p8/pc.lock ("laz-2500 PC dev build") released after each run; no job of mine left running.

## Warnings that matter
- The dev build links the PC's MSYS2 OpenSSL, now 4.1.0, not the pinned 3.6.5. It compiled and linked; TLS was not
  exercised. The release build is where 3.6.5 applies.
- CMake picked the user-profile Python 3.10 for its own scripts, not MSYS2's.
- build.log has no "warning:" lines. configure.log has only CMake deprecation/policy warnings from externals.
- host.log: "Fetching variable ... failed" for citra_lazpy_home, citra_lazpy_exact_watch,
  citra_init_ticks_override (azhost run leaves them at the core default), and two FS "not found" lines for the
  system config save on a fresh sys folder. Harmless for this boot.

## Build again, incrementally
In MSYS2 `bash -l` on the PC (MINGW64). devcore-win64.sh takes and releases the PC lock itself, so do not wrap it
in the same lock.

    export MSYSTEM=MINGW64; export LAZ_ROOT=/c/lazpy/w/p25; cd $LAZ_ROOT
    nice -n 10 sh tools/pc/devcore-win64.sh build 4        # output build-dev/azahar_lazpy_dev.dll
    nice -n 10 make all                                    # host: build/azhost.exe, build/libazhost.dll

Do NOT run `src` again (it deletes the source tree: full rebuild). Do not run `configure` again either: it rewrites
build-dev/win64-fstat.h, which every C++ file includes. For changed patches (not run here):

    T=$LAZ_ROOT/dl/azahar-src/build-src/azahar-unified-source-2126.2
    # with the OLD core/patches still in place, reverse from the last patch down to the first changed one:
    for p in $(ls -r core/patches/*.patch); do (cd $T && patch -p1 -R --batch --fuzz 0 < $LAZ_ROOT/$p) || break
      [ ${p##*/} = FIRST_CHANGED.patch ] && break; done
    # copy the new patches into core/patches, then apply from FIRST_CHANGED forward, then `build 4`

If the export list changed, also remake the .def and force a relink:

    { echo EXPORTS; grep -v '^#' $T/src/citra_libretro/libretro.osx.def | sed 's/^_//'; } > build-dev/libretro.win.def
    rm build-dev/build/bin/Release/azahar_libretro.dll

Boot again from the tree root:

    build/azhost.exe run D:/lazpy/p8/p25-dev/testapp.3dsx --sys boot/sys --out boot/out --frames 60 \
      --core C:/lazpy/w/p25/build-dev/azahar_lazpy_dev.dll

The job script used here: runs/p25/pcdev/up/job.sh (`all` needs a fresh tree; `check` reruns checks and boot).

## Open (not mine to do)
- Storage map rows (tracked file, so not written): runs/p25/pcdev, runs/p25/core-lazpy5 (if not already listed),
  this report, and on the PC C:/lazpy/w/p25 and D:/lazpy/p8/p25-dev.
