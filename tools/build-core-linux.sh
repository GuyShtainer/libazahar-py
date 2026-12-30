#!/bin/sh
# build-core-linux.sh: turn Azahar's pinned unified source tarball into build-core/azahar_lazpy_libretro.so, a native
# gcc-12 build on Ubuntu x86-64. CI runs it (.github/workflows/test-linux.yml). The macOS core is built by
# tools/build-core.sh and the Windows core by tools/build-core-win64.sh, which this file never touches. The released
# Linux core is built by .github/workflows/core-linux.yml, which runs this file.
#   tools/build-core-linux.sh --configure-only   OpenSSL, tarball, unpack, patch, cmake configure (no compile)
#   tools/build-core-linux.sh --build            the above, then compile, strip, check (long; use --detach)
#   tools/build-core-linux.sh --detach           run --build in its own session; pid -> build-core/build.pid,
#                                                exit code -> build-core/build.exit, log -> build-core/build.log
# Env: LAZ_ROOT, LAZ_CORE_PIN (default core/PIN-nokeys), LAZ_CORE_PATCHES (default core/patches), LAZ_CORE_LTO (OFF),
#      LAZ_CORE_JOBS (nproc), LAZ_OPENSSL_PREFIX (default build-core/openssl-<version>-linux: the OpenSSL this script
#      builds), LAZ_IMAGE (the runner or container image, recorded as image= in build.inputs; none when unset). The pin
#      file is read with sed, never sourced. Needs: gcc-12, g++-12, cmake, ninja, pkg-config, make, perl, patch, curl,
#      tar, xz, python3, git, binutils, dpkg. Output and rules: core/README.md; the OpenSSL recipe: core/OPENSSL.md.
set -eu
SELF="$(cd "$(dirname "$0")" && pwd)/$(basename "$0")"
ROOT="${LAZ_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
MODE="${1:-}"
case "$MODE" in --configure-only | --build | --detach) ;; *) echo "usage: $0 --configure-only | --build | --detach" >&2; exit 2 ;; esac
cd "$ROOT"
say() { echo "build-core-linux: $*"; }
die() { say "$*" >&2; exit 1; }
[ "$(id -u)" -ne 0 ] || die "refusing to run as root"
# sha256 of a file: shasum where present (macOS, perl), else sha256sum (Debian, Ubuntu)
sha_of() {
  if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1; else sha256sum "$1" | cut -d' ' -f1; fi
}

if [ "$MODE" = --detach ]; then
  mkdir -p build-core
  if [ -f build-core/build.pid ] && kill -0 "$(cat build-core/build.pid)" 2>/dev/null; then
    die "a build is already running (pid $(cat build-core/build.pid))"
  fi
  rm -f build-core/build.exit build-core/build.inputs
  nohup nice -n 10 python3 -I -c 'import os,sys; os.setsid(); os.execvp(sys.argv[1], sys.argv[1:])' \
    "$SELF" --build </dev/null >build-core/build.log 2>&1 &
  echo "$!" >build-core/build.pid
  say "started pid $!, log build-core/build.log, exit code -> build-core/build.exit"
  exit 0
fi

PIN="${LAZ_CORE_PIN:-core/PIN-nokeys}"
PATCHES="${LAZ_CORE_PATCHES:-core/patches}"
case "$PATCHES" in /*) ;; *) PATCHES="$ROOT/$PATCHES" ;; esac
pin() { sed -n "s/^$1=//p" "$PIN"; }
TAG="$(pin AZAHAR_TAG)"; COMMIT="$(pin AZAHAR_COMMIT)"; URL="$(pin SRC_URL)"; WANT_SHA="$(pin SRC_SHA256)"
WANT_SIZE="$(pin SRC_SIZE)"; FILE="$(pin SRC_FILE)"; TOP="$(pin SRC_TOP)"
DROP="$(pin LAZ_CORE_DROP)"; SSL_VER="$(pin OPENSSL_VERSION)"
SSL_PIN="${LAZ_OPENSSL_PREFIX:-$ROOT/build-core/openssl-$SSL_VER-linux}"
REV="$(pin LAZPY_REV)"
for V in "$TAG" "$COMMIT" "$URL" "$WANT_SHA" "$WANT_SIZE" "$FILE" "$TOP" "$DROP" "$SSL_VER" "$SSL_PIN" "$REV"; do
  [ -n "$V" ] || die "pin $PIN is missing a value"
done
# the version suffix patch and the pin's LAZPY_REV must agree (the release zip is named from the pin)
grep -qF "\"-lazpy.$REV\";" "$PATCHES/0005-lazpy-version.patch" \
  || die "patch 0005's version suffix is not -lazpy.$REV (the pin's LAZPY_REV)"
case "$FILE" in /*) TARBALL="$FILE" ;; *) TARBALL="$ROOT/$FILE" ;; esac
BUILD_SRC="${ROOT:?}/dl/azahar-src/build-src"
TREE="$BUILD_SRC/$TOP"
SO=build-core/azahar_lazpy_libretro.so
say "pin $TAG commit $COMMIT"
mkdir -p build-core "$(dirname "$TARBALL")"
if [ "$MODE" = --build ]; then
  # exit code of every exit we can catch (a SIGKILL or OOM kill leaves no file)
  trap 'echo $? >"$ROOT/build-core/build.exit"' EXIT
  trap 'exit 143' INT TERM HUP
  # an older core must not survive a build that is refused
  rm -f "$SO" "$SO.tmp"
fi
for T in gcc-12 g++-12 ninja; do command -v "$T" >/dev/null 2>&1 || die "no $T"; done
export CC=gcc-12 CXX=g++-12
# the head of this checkout and the image are recorded in build.inputs; neither may be a guess
HEAD_SHA="$(git -C "$ROOT" rev-parse HEAD)" || die "git rev-parse HEAD failed (no head to record)"
IMAGE="${LAZ_IMAGE:-none}"
command -v dpkg-query >/dev/null 2>&1 || die "no dpkg-query (this script builds on Debian or Ubuntu)"
# The names the checks after the link look for, from the Windows gate so there is one list. Read now, not after the build.
KEY_STRINGS="$(python3 -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import gate_f2_pe as p; print("\n".join(p.KEY_STRINGS))' "$ROOT/tests")" \
  || die "cannot read KEY_STRINGS from tests/gate_f2_pe.py"
KEY_NAMES="$(python3 -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import gate_f2_pe as p; print("\n".join(list(p.KEY_FILES) + list(p.g.DROP_BASENAMES_EXTRA)))' "$ROOT/tests")" \
  || die "cannot read KEY_FILES from tests/gate_f2_pe.py"
[ -n "$KEY_STRINGS" ] && [ -n "$KEY_NAMES" ] || die "tests/gate_f2_pe.py names no key strings or key files"
# Azahar's GenerateBuildInfo.cmake ignores the tarball's GIT-TAG when CI and GITHUB_ACTIONS are set and the push is not
# a tag, and names the build by its commit (219d743) instead of $TAG. Configure and build never see those two variables.
unset CI GITHUB_ACTIONS

DOWNLOADED=0
if [ ! -f "$TARBALL" ]; then
  say "fetch $URL"
  curl -fsSL --retry 2 -o "$TARBALL.part" "$URL" || die "download failed"
  mv "$TARBALL.part" "$TARBALL"
  DOWNLOADED=1
fi
SIZE="$(wc -c <"$TARBALL" | tr -d ' ')"
SHA="$(sha_of "$TARBALL")"
if [ "$SIZE" != "$WANT_SIZE" ] || [ "$SHA" != "$WANT_SHA" ]; then
  [ "$DOWNLOADED" -eq 0 ] || rm -f "$TARBALL"
  die "SHA256 MISMATCH for $FILE (size $SIZE want $WANT_SIZE, sha256 $SHA want $WANT_SHA); file kept, not refetched"
fi
if [ "$DOWNLOADED" -eq 1 ]; then say "fetch $FILE ok"; else say "have $FILE ($SIZE bytes, sha256 ok)"; fi

# OpenSSL: the source and options of the Windows build (core/OPENSSL.md), static, built by us and not the distribution's.
OSSL_SHA="$(grep -A1 '^- Source:' core/OPENSSL.md | grep -o '[0-9a-f]\{64\}' | head -1)"
[ -n "$OSSL_SHA" ] || die "core/OPENSSL.md states no source sha256"
OSSL_TAR="$ROOT/dl/openssl-src/openssl-$SSL_VER.tar.gz"
OSSL_URL="https://github.com/GuyShtainer/libazahar-py/releases/download/v1.0.0/openssl-$SSL_VER.tar.gz"
# ENGINESDIR and MODULESDIR come from the prefix, which is inside this checkout: the three compiled-in folders are set on
# the make line to Ubuntu's own, so no build path gets into the core
OPENSSLDIR_ARG="/usr/lib/ssl"
ENGINESDIR_ARG="/usr/lib/x86_64-linux-gnu/engines-3"
MODULESDIR_ARG="/usr/lib/x86_64-linux-gnu/ossl-modules"
CONFIGURE_LINE="./Configure linux-x86_64 no-shared no-tests no-ssl3 no-ssl3-method no-zlib --prefix=$SSL_PIN --openssldir=$OPENSSLDIR_ARG --libdir=lib"
MAKE_DIRS_LINE="make build_libs OPENSSLDIR=$OPENSSLDIR_ARG ENGINESDIR=$ENGINESDIR_ARG MODULESDIR=$MODULESDIR_ARG"
mkdir -p "$(dirname "$OSSL_TAR")"
if [ ! -f "$OSSL_TAR" ]; then
  say "fetch $OSSL_URL"
  curl -fsSL --retry 2 -o "$OSSL_TAR.part" "$OSSL_URL" || die "OpenSSL download failed"
  mv "$OSSL_TAR.part" "$OSSL_TAR"
fi
[ "$(sha_of "$OSSL_TAR")" = "$OSSL_SHA" ] || die "SHA256 MISMATCH for $OSSL_TAR (core/OPENSSL.md says $OSSL_SHA); file kept"
OSSL_STAMP="$SSL_PIN/.lazpy-built-$(printf '%s\n%s\n%s\n' "$OSSL_SHA" "$CONFIGURE_LINE" "$MAKE_DIRS_LINE" | sha_of /dev/stdin)"
if [ ! -f "$OSSL_STAMP" ]; then
  say "build OpenSSL $SSL_VER (linux-x86_64, static) into $SSL_PIN"
  # only a folder this script made (or an empty one) is deleted
  if [ -d "$SSL_PIN" ] && [ ! -f "$SSL_PIN/.lazpy-prefix" ] && [ -n "$(ls -A "$SSL_PIN")" ]; then
    die "$SSL_PIN holds files this script did not put there; not deleting it"
  fi
  OSSL_WORK="$ROOT/build-core/ossl"
  rm -rf "$OSSL_WORK" "${SSL_PIN:?}"
  mkdir -p "$OSSL_WORK" "$SSL_PIN"
  : >"$SSL_PIN/.lazpy-prefix"
  tar -xzf "$OSSL_TAR" -C "$OSSL_WORK"
  (
    cd "$OSSL_WORK/openssl-$SSL_VER"
    ./Configure linux-x86_64 no-shared no-tests no-ssl3 no-ssl3-method no-zlib \
      --prefix="$SSL_PIN" --openssldir="$OPENSSLDIR_ARG" --libdir=lib
    make -j"${LAZ_CORE_JOBS:-$(nproc)}" build_libs \
      OPENSSLDIR="$OPENSSLDIR_ARG" ENGINESDIR="$ENGINESDIR_ARG" MODULESDIR="$MODULESDIR_ARG"
    make install_dev
  ) >build-core/openssl-build.log 2>&1 || { tail -n 200 build-core/openssl-build.log; die "the OpenSSL build failed"; }
  rm -rf "$OSSL_WORK"
  : >"$OSSL_STAMP"
else
  say "OpenSSL up to date (stamp ok)"
fi
SSL_ROOT="$(cd -P "$SSL_PIN" 2>/dev/null && pwd)" || die "no OpenSSL at $SSL_PIN"
for A in lib/libssl.a lib/libcrypto.a include/openssl/opensslv.h lib/pkgconfig/libcrypto.pc; do
  [ -f "$SSL_ROOT/$A" ] || die "no $SSL_ROOT/$A"
done
SSL_GOT="$(sed -n 's/^# *define OPENSSL_VERSION_STR "\(.*\)"$/\1/p' "$SSL_ROOT/include/openssl/opensslv.h")"
[ "$SSL_GOT" = "$SSL_VER" ] || die "OpenSSL at $SSL_ROOT is '$SSL_GOT', core/PIN pins $SSL_VER"
strings -a "$SSL_ROOT/lib/libcrypto.a" | grep -q "OpenSSL $SSL_VER " || die "libcrypto.a at $SSL_ROOT is not OpenSSL $SSL_VER"
# without this the link fails on a library of the distribution's OpenSSL (-l:libjitterentropy.a)
export PKG_CONFIG_PATH="$SSL_ROOT/lib/pkgconfig"
say "OpenSSL $SSL_VER static at $SSL_ROOT"

STAMP="$BUILD_SRC/.ready-$SHA-$({ cat "$PATCHES"/*.patch; echo "drop=$DROP"; } | sha_of /dev/stdin)"
if [ ! -f "$STAMP" ]; then
  rm -rf "$BUILD_SRC"
  OUT="$(python3 -I tools/untar_checked.py "$TARBALL" "$BUILD_SRC")" || {
    printf '%s\n' "$OUT" >&2
    rm -rf "$BUILD_SRC"
    die "unpack REFUSED or failed (tree removed)"
  }
  case "$OUT" in *members=*) ;; *) die "unpack printed no member count" ;; esac
  N="${OUT##*members=}"
  say "unpacked $N members into dl/azahar-src/build-src/$TOP (path check ok)"
  # the drop list: files that must never be built or shipped (console keys, Nintendo's ClCertA)
  set -f
  for D in $DROP; do
    case "$D" in /* | *..* | "") rm -rf "$BUILD_SRC"; die "unsafe drop-list entry '$D'" ;; esac
    [ -e "$TREE/$D" ] || { rm -rf "$BUILD_SRC"; die "drop-list entry $D is not in the tree"; }
    rm -rf -- "${TREE:?}/${D:?}"
    say "dropped $D"
  done
  set +f
  COUNT=0
  for P in "$PATCHES"/*.patch; do
    if ! (cd "$TREE" && patch -p1 --forward --batch --fuzz 0 <"$P") >build-core/patch.log 2>&1; then
      tail -n 20 build-core/patch.log
      rm -rf "$BUILD_SRC"
      die "patch $(basename "$P") REJECTED (tree removed)"
    fi
    say "patch $(basename "$P") ok"
    COUNT=$((COUNT + 1))
  done
  say "applied $COUNT patches, 0 rejects"
  : >"$STAMP"
else
  say "tree up to date (stamp ok)"
fi

# stale objects of the bundled LibreSSL from earlier builds
rm -rf build-core/build/externals/libressl
set -- cmake -S "$TREE" -B build-core/build -DENABLE_LIBRETRO=ON \
  -G Ninja -DCMAKE_C_COMPILER=gcc-12 -DCMAKE_CXX_COMPILER=g++-12 -DCLANG_FORMAT=/bin/true \
  -DCMAKE_BUILD_TYPE=Release -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCITRA_WARNINGS_AS_ERRORS=OFF -DENABLE_LTO="${LAZ_CORE_LTO:-OFF}" \
  -DENABLE_BUILTIN_KEYBLOB=OFF \
  -DUSE_SYSTEM_OPENSSL=ON -DOPENSSL_USE_STATIC_LIBS=TRUE -DOPENSSL_ROOT_DIR="$SSL_ROOT" \
  -DOPENSSL_INCLUDE_DIR="$SSL_ROOT/include" -DOPENSSL_SSL_LIBRARY="$SSL_ROOT/lib/libssl.a" \
  -DOPENSSL_CRYPTO_LIBRARY="$SSL_ROOT/lib/libcrypto.a" \
  -DCMAKE_C_FLAGS="-ffile-prefix-map=$PWD/=" -DCMAKE_CXX_FLAGS="-ffile-prefix-map=$PWD/="
if ! "$@" >build-core/configure.log 2>&1; then
  tail -n 200 build-core/configure.log
  die "configure failed"
fi
CACHE=build-core/build/CMakeCache.txt
grep -q '^ENABLE_BUILTIN_KEYBLOB:BOOL=OFF$' "$CACHE" \
  || die "the built-in console key blob is not OFF (we never ship console keys)"
grep -q 'SSE4.2 enabled' build-core/configure.log || die "configure: no 'SSE4.2 enabled' line (CMAKE_SYSTEM_PROCESSOR?)"
grep -q 'Enabling SSE2 for xxHash' build-core/configure.log || die "configure: no 'Enabling SSE2 for xxHash' line"
grep -q '^USE_SYSTEM_OPENSSL:BOOL=ON$' "$CACHE" || die "configure did not take USE_SYSTEM_OPENSSL"
for L in SSL:libssl CRYPTO:libcrypto; do
  grep -Eq "^OPENSSL_${L%%:*}_LIBRARY:[A-Z]*=$SSL_ROOT/lib/${L#*:}\.a\$" "$CACHE" \
    || die "configure did not pick $SSL_ROOT/lib/${L#*:}.a"
done
grep '^FIND_PACKAGE_MESSAGE_DETAILS_OpenSSL:INTERNAL=' "$CACHE" | grep -qF "v$SSL_VER" \
  || die "configure did not find OpenSSL $SSL_VER"
say "configure done: build-core/build"
[ "$MODE" = --build ] || exit 0

# build.inputs: what this build was made from
CLEAN=no
[ -z "$(git -C "$ROOT" status --porcelain -- core tools/build-core-linux.sh 2>/dev/null)" ] && CLEAN=yes
{
  echo "tarball=$SHA"
  echo "pin=$(sha_of "$PIN")"
  echo "script=$(sha_of "$SELF")"
  for P in "$PATCHES"/*.patch; do echo "patch $(basename "$P")=$(sha_of "$P")"; done
  echo "drop=$DROP"
  echo "openssl_version=$SSL_VER"
  echo "openssl_prefix=$(printf '%s' "$SSL_ROOT" | sed "s|$ROOT|<repo>|")"
  echo "openssl_libssl_sha256=$(sha_of "$SSL_ROOT/lib/libssl.a")"
  echo "openssl_libcrypto_sha256=$(sha_of "$SSL_ROOT/lib/libcrypto.a")"
  echo "openssl_src_sha256=$OSSL_SHA"
  echo "openssl_configure=$CONFIGURE_LINE" | sed "s|$ROOT|<repo>|"
  echo "openssl_make_dirs=$MAKE_DIRS_LINE"
  echo "target=linux-x86_64"
  echo "head=$HEAD_SHA"
  echo "image=$IMAGE"
  echo "clean=$CLEAN"
  for P in gcc-12 g++-12 libstdc++-12-dev binutils libc6-dev; do
    echo "linux_pkg $P=$(dpkg-query -W -f='${Version}' "$P")"
  done
  printf 'cmake='; printf ' %s' "$@" | sed "s|$ROOT|<repo>|g; s|^ ||"; echo
} >build-core/build.inputs.tmp
mv -f build-core/build.inputs.tmp build-core/build.inputs

cmake --build build-core/build --target citra_libretro --config Release -j "${LAZ_CORE_JOBS:-$(nproc)}"
# the host accepts only $TAG-lazpy.$REV: the generated build name must be the pinned tag
grep -qxF "#define BUILD_FULLNAME \"$TAG\"" build-core/build/src/common/scm_rev.cpp \
  || die "the build is not named $TAG (scm_rev.cpp: $(grep -h 'define BUILD_FULLNAME' build-core/build/src/common/scm_rev.cpp))"
LINKED="$(grep '^ *LINK_LIBRARIES = ' build-core/build/build.ninja)" || die "build.ninja holds no LINK_LIBRARIES line"
for A in libssl.a libcrypto.a; do
  case "$LINKED" in *"$SSL_ROOT/lib/$A"*) ;; *) die "the link line lacks $SSL_ROOT/lib/$A" ;; esac
done
if printf '%s\n' "$LINKED" | grep -qi libressl; then die "the link line still names libressl"; fi

cp build-core/build/bin/Release/azahar_libretro.so "$SO.tmp"
strip --strip-unneeded "$SO.tmp"

# ---- the checks on the finished file. Each refusal is one line; all checks run, so one build shows every fault. Any
# refusal leaves no core in build-core/ and exits 1 (at the end). ------------------------------------------------------
NREFUSED=0
refuse() { say "REFUSED $*" >&2; NREFUSED=$((NREFUSED + 1)); }

# 1. the exports: 25 retro_* and the lazpy_* functions of core/EXPORTS. Linux has no export list, so this rests on default visibility, and
# the two extern "C" variables of patches 0016 and 0017 show too (the export lists of macOS and Windows hide them).
nm -D --defined-only "$SO.tmp" >build-core/nm.txt || refuse "exports: nm failed"
NAMES="$(awk '{print $NF}' build-core/nm.txt | sed 's/@.*//' | sort -u)"
RETRO="$(printf '%s\n' "$NAMES" | grep '^retro_' | tr '\n' ' ' || true)"
LAZPY="$(printf '%s\n' "$NAMES" | grep '^lazpy_' | grep -vxE 'lazpy_home_on|lazpy_exact_inputs_flag' | tr '\n' ' ' || true)"
NRETRO="$(printf '%s' "$RETRO" | wc -w | tr -d ' ')"
NLAZPY="$(printf '%s' "$LAZPY" | wc -w | tr -d ' ')"
WANT="$(python3 -I tools/core_exports.py --names | wc -l | tr -d ' ')"
DIFF="$(printf '%s\n' "$LAZPY" | python3 -I tools/core_exports.py --compare)" || DIFF="; ${DIFF:-core/EXPORTS unreadable}"
[ "$NRETRO" -eq 25 ] && [ -z "$DIFF" ] \
  || refuse "exports: $NRETRO retro_ (want 25) and $NLAZPY lazpy_ (want $WANT)$DIFF; found: $RETRO$LAZPY"

# 2. the needed libraries: the C and C++ runtime of the system, nothing else
readelf -d "$SO.tmp" >build-core/readelf.txt || refuse "needed: readelf failed"
NEEDED="$(sed -n 's/.*(NEEDED).*\[\(.*\)\].*/\1/p' build-core/readelf.txt)"
printf '%s\n' "$NEEDED" | grep -qx 'libc\.so\.6' || refuse "needed: readelf lists no libc.so.6 (output not understood)"
EXTRA="$(printf '%s\n' "$NEEDED" \
  | grep -Evx 'libstdc\+\+\.so\.6|libm\.so\.6|libmvec\.so\.1|libgcc_s\.so\.1|libc\.so\.6|ld-linux[-a-z0-9_]*\.so\.[0-9]+' \
  | tr '\n' ' ' || true)"
[ -z "$EXTRA" ] || refuse "needed: the core needs $EXTRA(allowed: libstdc++, libm, libmvec, libgcc_s, libc, the loader)"

# 3. no search path of its own
RPATH="$(grep -E '\((RPATH|RUNPATH)\)' build-core/readelf.txt | head -n 1 | tr -s ' ' || true)"
[ -z "$RPATH" ] || refuse "rpath: the core has$RPATH"

# 4. key data: no object of the build read a key header or a LibreSSL file (Ninja keeps the dependency lists in its own
# log, not in .d files), and the file holds none of the key texts
ninja -C build-core/build -t deps >build-core/deps.txt || refuse "key data: ninja -t deps failed"
NDEPS="$(grep -c ': #deps ' build-core/deps.txt || true)"
[ "$NDEPS" -ge 1000 ] || refuse "key data: $NDEPS dependency lists, want at least 1000 (nothing was checked)"
{ printf '%s\n' "$KEY_NAMES"; for D in $DROP; do basename "$D"; done; } >build-core/key-names.txt
HIT="$(grep -m 1 -F -f build-core/key-names.txt build-core/deps.txt | tr -d ' ' || true)"
[ -z "$HIT" ] || refuse "key data: an object of the build reads $HIT"
printf '%s\n' "$KEY_STRINGS" >build-core/key-strings.txt
while IFS= read -r TEXT; do
  if grep -a -q -F -e "$TEXT" "$SO.tmp"; then refuse "key data: the core holds the text '$TEXT'"; fi
done <build-core/key-strings.txt

# 5. the strings: no build path, no LibreSSL, our version
strings -a "$SO.tmp" >build-core/strings.txt || refuse "strings: strings failed"
for MARK in /home/ /root/ /__w/ "$ROOT/" ${GITHUB_WORKSPACE:+"$GITHUB_WORKSPACE/"}; do
  LINE="$(grep -m 1 -F -e "$MARK" build-core/strings.txt | cut -c 1-200 || true)"
  [ -z "$LINE" ] || refuse "strings: a build path ($MARK) is in the core: $LINE"
done
LINE="$(grep -m 1 -i libressl build-core/strings.txt | cut -c 1-200 || true)"
[ -z "$LINE" ] || refuse "strings: libressl is in the core: $LINE"
# the tag and the suffix are two strings joined at run time: the tag was checked in scm_rev.cpp above
SUFFIXES="$(grep -o -e '-lazpy\.[0-9][0-9]*' build-core/strings.txt | sort -u | tr '\n' ' ' | sed 's/ $//' || true)"
# GCC keeps only the first 8 characters of a longer suffix together (gate_f2_pe.suffix_split); the load-test job asks the core
WANT_SUFFIX="-lazpy.$REV"
[ "$SUFFIXES" = "$WANT_SUFFIX" ] || { [ "${#WANT_SUFFIX}" -gt 8 ] && [ "$SUFFIXES" = "$(printf '%.8s' "$WANT_SUFFIX")" ]; } \
  || refuse "strings: the version is not $TAG-lazpy.$REV (suffixes in the core: ${SUFFIXES:-none})"
grep -q "OpenSSL $SSL_VER" build-core/strings.txt || say "note: no 'OpenSSL $SSL_VER' string in the core"

if [ "$NREFUSED" -ne 0 ]; then rm -f "$SO" "$SO.tmp"; die "$NREFUSED checks refused the core: it is removed"; fi
mv -f "$SO.tmp" "$SO"
say "built $SO ($NRETRO retro_ and $NLAZPY lazpy_ exports; needs: $(printf '%s' "$NEEDED" | tr '\n' ' '))"
say "build.inputs complete"
