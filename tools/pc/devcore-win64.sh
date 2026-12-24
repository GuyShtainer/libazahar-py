#!/bin/sh
# devcore-win64.sh: a native MSYS2 MINGW64 dev build of the Azahar libretro core on the Windows PC (laz-908a).
# A dev helper, never a release path: LTO off, no strip, link map kept, MSYS2's own OpenSSL, keyblob OFF. The release
# DLL comes from tools/build-core-win64.sh (Debian cross build, CI). Run with MSYS2 `bash -l` (MSYSTEM=MINGW64).
#   devcore-win64.sh pkgs              install the missing MINGW64 and msys packages (pacman)
#   devcore-win64.sh src               verify the nokeys tarball, unpack it, apply core/patches (patch -p1 --fuzz 0)
#   devcore-win64.sh configure         cmake + ninja configure into build-dev/build
#   devcore-win64.sh build [JOBS]      incremental compile (default -j4); output build-dev/azahar_lazpy_dev.dll
# LAZ_VARIANT=r3 puts source and build into build-src-r3 / build-dev-r3 (a fresh tree for a newer patch set).
# Layout (ROOT = two levels above this file): core/PIN-nokeys, core/patches/, dl/azahar-src/src-nokeys.tar.xz,
# tools/untar_checked.py. Every job takes the shared PC lock LAZ_PC_LOCK (default /d/lazpy/p8/pc.lock) and releases it
# on exit; a held lock is waited for (45 min), never broken.
set -eu
ROOT="${LAZ_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"
LOCK="${LAZ_PC_LOCK:-/d/lazpy/p8/pc.lock}"
MODE="${1:-}"
say() { echo "devcore-win64: $*"; }
die() { say "$*" >&2; exit 1; }
HAVE_LOCK=0
release() { [ "$HAVE_LOCK" -eq 0 ] || rm -rf "$LOCK"; }
take_lock() {
  i=0
  while ! mkdir "$LOCK" 2>/dev/null; do
    i=$((i + 1))
    [ "$i" -le 270 ] || die "lock not got in 45 min (held by $(cat "$LOCK/owner" 2>/dev/null))"
    sleep 10
  done
  HAVE_LOCK=1
  trap release EXIT
  trap 'exit 143' INT TERM HUP
  echo "wincore9 $MODE $(date +%H:%M:%S)" >"$LOCK/owner"
  say "lock taken ($MODE)"
}
cd "$ROOT"
PIN=core/PIN-nokeys
pin() { sed -n "s/^$1=//p" "$PIN"; }
sha_of() { sha256sum "$1" | cut -d' ' -f1; }
# LAZ_VARIANT (e.g. r3) gives a second source and build folder side by side: build-src-r3 and build-dev-r3
V="${LAZ_VARIANT:+-$LAZ_VARIANT}"
BUILD_SRC="$ROOT/dl/azahar-src/build-src$V"
TOP="$(pin SRC_TOP)"
TREE="$BUILD_SRC/$TOP"
OUT="$ROOT/build-dev$V"
case "$MODE" in
  pkgs)
    take_lock
    PK="mingw-w64-x86_64-cmake mingw-w64-x86_64-ninja mingw-w64-x86_64-python mingw-w64-x86_64-pkgconf
      mingw-w64-x86_64-nasm mingw-w64-x86_64-openssl patch diffutils"
    # shellcheck disable=SC2086 # the package list is a word list on purpose
    pacman -S --needed --noconfirm $PK || die "pacman refused (permission or network): the CI fallback applies"
    for P in $PK; do say "$(pacman -Q "$P")"; done
    ;;
  src)
    take_lock
    FILE="$(pin SRC_FILE)"; WANT="$(pin SRC_SHA256)"; DROP="$(pin LAZ_CORE_DROP)"
    [ "$(sha_of "$FILE")" = "$WANT" ] || die "SHA256 MISMATCH for $FILE (want $WANT)"
    say "tarball sha256 ok"
    rm -rf "$BUILD_SRC"
    python3 -I tools/untar_checked.py "$FILE" "$BUILD_SRC" || die "unpack refused or failed"
    for D in $DROP; do rm -rf -- "${TREE:?}/${D:?}"; done
    mkdir -p "$OUT"
    N=0
    for P in core/patches/*.patch; do
      (cd "$TREE" && patch -p1 --forward --batch --fuzz 0 <"$ROOT/$P") >"$OUT/patch.log" 2>&1 \
        || { tail -n 20 "$OUT/patch.log"; die "patch $(basename "$P") REJECTED"; }
      N=$((N + 1))
    done
    say "applied $N patches, 0 rejects"
    ;;
  configure)
    take_lock
    [ -d "$TREE" ] || die "no tree: run src first"
    mkdir -p "$OUT"
    { echo EXPORTS; grep -v '^#' "$TREE/src/citra_libretro/libretro.osx.def" | sed 's/^_//'; } >"$OUT/libretro.win.def"
    DIFF="$(grep '^lazpy_' "$OUT/libretro.win.def" | python3 -I tools/core_exports.py --compare)" \
      || die "libretro.win.def does not hold the exports of core/EXPORTS; $DIFF"
    # same fstat shim as the cross build (mingw-w64 13+: libretro branch of common/file_util.cpp passes a _stat64)
    printf '#include <sys/stat.h>\nstatic inline int fstat(int fd, struct _stat64 *s) { return _fstat64(fd, s); }\n' >"$OUT/win64-fstat.h"
    unset CI GITHUB_ACTIONS
    # native cmake and gcc want Windows-style (C:/ or D:/) paths, not MSYS /d/ ones
    WOUT="$(cygpath -m "$OUT")"; WROOT="$(cygpath -m "$ROOT")"
    CXXF="-ffile-prefix-map=$WROOT/= -include $WOUT/win64-fstat.h"
    cmake -S "$(cygpath -m "$TREE")" -B "$WOUT/build" -G Ninja -DENABLE_LIBRETRO=ON -DLIBTYPE=STATIC \
      -DCMAKE_C_COMPILER=gcc -DCMAKE_CXX_COMPILER=g++ -DCMAKE_BUILD_TYPE=Release \
      -DCLANG_FORMAT=/bin/true "-DCMAKE_SHARED_LINKER_FLAGS=$WOUT/libretro.win.def -Wl,-Map=$WOUT/core-dev.map" \
      "-DCMAKE_CXX_STANDARD_LIBRARIES=-lkernel32 -luser32 -lgdi32 -lwinspool -lshell32 -lole32 -loleaut32 -luuid -lcomdlg32 -ladvapi32 -lws2_32 -lcrypt32 -lbcrypt" \
      -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCITRA_WARNINGS_AS_ERRORS=OFF \
      -DENABLE_LTO=OFF -DENABLE_BUILTIN_KEYBLOB=OFF \
      -DUSE_SYSTEM_OPENSSL=ON -DOPENSSL_USE_STATIC_LIBS=TRUE -DOPENSSL_ROOT_DIR=/mingw64 \
      "-DCMAKE_CXX_FLAGS=$CXXF" "-DCMAKE_C_FLAGS=-ffile-prefix-map=$WROOT/=" >"$OUT/configure.log" 2>&1 \
      || { tail -n 30 "$OUT/configure.log"; die "configure failed"; }
    grep -q '^ENABLE_BUILTIN_KEYBLOB:BOOL=OFF$' "$OUT/build/CMakeCache.txt" || die "keyblob is not OFF"
    grep -q 'SSE4.2 enabled' "$OUT/configure.log" || say "note: no 'SSE4.2 enabled' line in the configure log"
    say "configure done: $OUT/build"
    ;;
  build)
    take_lock
    J="${2:-4}"
    ninja -C "$OUT/build" -j"$J" citra_libretro >>"$OUT/build.log" 2>&1 || { tail -n 40 "$OUT/build.log"; die "build failed"; }
    DLL="$(find "$OUT/build" -name 'azahar_libretro.dll' | head -n 1)"
    [ -n "$DLL" ] || die "no azahar_libretro.dll in the build tree"
    cp "$DLL" "$OUT/azahar_lazpy_dev.dll"
    say "built $OUT/azahar_lazpy_dev.dll ($(wc -c <"$OUT/azahar_lazpy_dev.dll") bytes, sha256 $(sha_of "$OUT/azahar_lazpy_dev.dll"))"
    ;;
  *) echo "usage: $0 pkgs | src | configure | build [JOBS]" >&2; exit 2 ;;
esac
