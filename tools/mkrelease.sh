#!/bin/sh
# mkrelease.sh <tag>: stage a release in runs/release/<tag>/ (nothing is committed, pushed or uploaded).
#   core zip      our core + NOTICES.md + LICENSE + COPYING-azahar.txt + SOURCE.md + build.inputs
#   source asset  Azahar's unified tarball minus the drop list, plus a note member
#   OpenSSL and citra_system_archives tarballs (byte for byte), the build-files asset, the test app, NOTICES.md,
#   SOURCE.md and SHA256SUMS.
# Inputs (repo-relative, each overridable): LAZ_REL_CORE LAZ_REL_INPUTS LAZ_REL_APP LAZ_REL_TARBALL LAZ_REL_OSSL
# LAZ_REL_SNAP LAZ_REL_NEWLIB LAZ_REL_BUILD (the cmake build folder). Run twice, the assets are byte-identical (compare SHA256SUMS
# minus the build-files line, which embeds HEAD's commit id). Needs bsdtar, zip, shasum, git.
#
# Inherit mode (v1.4.0 and later; run where the macOS core is built, with the Windows CI artifact at hand; needs tar, xz,
# zip, git, curl, shasum or sha256sum):
#   mkrelease.sh --inherit v1.0.0 --win-artifact DIR --out DIR
# stages a release with BOTH cores new (lazpy.<LAZPY_REV> of core/PIN): the macOS zip is made here from LAZ_REL_CORE
# (default build-core/azahar_lazpy_libretro.dylib), LAZ_REL_INPUTS (build-core/build.inputs) and LAZ_REL_BUILD
# (build-core/build); the Windows zip from DIR of --win-artifact, the CI artifact:
# azahar_lazpy_libretro.dll, build.inputs, NOTICES-windows-x64.md, gate_f2.txt, mingw-w64-runtime-source.tar
# (--no-runtime-source drops the last). The repo's NOTICES.md (from mknotices) goes with the macOS zip. One build tarball
# (tools/build-files.txt, both builds) and SOURCE.md are this release's. Four assets stay byte for byte v1.0.0's:
# the source, OpenSSL and system-archive tarballs and testapp.3dsx. SHA256SUMS is downloaded from the v1.0.0 page and
# checked against the pinned digest V1_0_0_SHA256SUMS first, then each of the four against its line, then against the pins
# this repo already holds. The macOS core must not be v1.0.0's: its name and its bytes are refused if v1.0.0's SHA256SUMS
# lists them. The tag is the name of the --out folder; it must be v<pyproject version>.
# --host-mac-local (only with --host-artifact-mac) says in SOURCE.md that the macOS host was built here and has no attestation.
# LAZ_INHERIT_BASE=<url> replaces the v1.0.0 page (tests, file://); the pinned digests still apply.
#
# Carry mode (a release whose core is the carried release's, CARRY_TAG below; needs git, curl, zip's unzip, shasum or sha256sum):
#   mkrelease.sh --inherit <CARRY_TAG> --out DIR --host-artifact-win DIR --host-artifact-mac DIR --host-artifact-linux DIR
#     [--host-mac-local]
# Nothing is built. Thirteen files are the carried release's, byte for byte: the three core zips, the three notices, the two
# build tarballs (macOS/Windows and Linux), the source, OpenSSL, system-archive and mingw tarballs and testapp.3dsx. Its
# SHA256SUMS is checked against the pinned digest CARRY_SUMS_SHA256, then its SOURCE.md and each of the thirteen against its
# line. New: the three host zips, SOURCE.md and SHA256SUMS. Refused unless core/, NOTICES.md and the files of
# tools/build-files.txt (but test-linux.yml) are the same at HEAD as at the tag CARRY_TAG. --core-artifact-linux is refused.
# --host-mac-local says in SOURCE.md that the macOS host was built here and has no attestation.
# The tag rule and LAZ_INHERIT_BASE are as in inherit mode.
#
# Linux files of new cores (inherit mode, optional; both flags or neither): --core-artifact-linux DIR (the core-linux.yml artifact: the
# core zip and NOTICES-linux-x64.md) and --host-artifact-linux DIR (host-bin.yml's host-linux zip). Added: those two, the host
# zip and libazahar-py-linux-build-<tag>.tar.gz (git archive of the commit the core's build.inputs names). Refused when core/ or
# tools/build-core-linux.sh changed since that commit.
#
# The prebuilt host zips (v1.3.0 and later; all modes): --host-artifact-win DIR and --host-artifact-mac DIR each name the
# folder of one host-bin.yml artifact. A folder holds exactly one zip, libazahar-py-host-<version>-windows-x64.zip or
# -macos-arm64.zip (<version> is the tag without the v); it must hold exactly the two binaries, LICENSE and a SOURCE.md
# that names a commit (the Windows zip also NOTICES.md). The zip is copied byte for byte into the release and listed in SHA256SUMS. Without either flag
# nothing changes: the release is staged as before (v1.2.0's command lines work unchanged).
set -eu

# the GitHub digest of v1.0.0's SHA256SUMS: the anchor of everything inherited
V1_0_0_SHA256SUMS=288c2a257948498bb5c0f4e56a582ee311fd6654aa523b51fc85876e5ce19bec
# carry mode: the release whose core is carried over, and the digest of its SHA256SUMS
CARRY_TAG=v1.19.0
CARRY_SUMS_SHA256=2899770d88673a0d97fcbfa84cc1243adc7fae9ea73edb9391ce851c0f538718

# citra_system_archives snapshot, commit f470e0c9d341db73b8a24880295d2eab4cd81660 (our own downloaded bytes)
SNAP_SHA=faada632bdad4f5d437998aa1ce20a72715e55999387538b7f3ee6aca135d7a3
# COPYING.NEWLIB of newlib 4.6.0 (the version devkitARM ships), quoted in NOTICES.md for the test app
NEWLIB_SHA=f3afe48e4bc6ed8466a42e9dacb6be1d8f9cbf5aac15cb8e474a5ccde8b40ef6

usage() { echo "usage: $0 <tag> [--host-artifact-win DIR] [--host-artifact-mac DIR]   (for example v1.0.0)
       $0 --inherit v1.0.0 --win-artifact DIR --out DIR [--no-runtime-source] [--host-artifact-win DIR] [--host-artifact-mac DIR [--host-mac-local]]
          [--core-artifact-linux DIR --host-artifact-linux DIR]
       $0 --inherit $CARRY_TAG --out DIR --host-artifact-win DIR --host-artifact-mac DIR --host-artifact-linux DIR [--host-mac-local]" >&2; exit 2; }
INHERIT=""; WINART=""; WOUT=""; NO_RT=0; TAG=""; HOST_WIN_DIR=""; HOST_MAC_DIR=""; MAC_LOCAL=0; LINART=""; HOST_LINUX_DIR=""
if [ "${1:-}" = --inherit ]; then
  while [ $# -gt 0 ]; do
    case "$1" in
      --inherit) [ $# -ge 2 ] || usage; INHERIT=$2; shift 2 ;;
      --win-artifact) [ $# -ge 2 ] || usage; WINART=$2; shift 2 ;;
      --out) [ $# -ge 2 ] || usage; WOUT=$2; shift 2 ;;
      --no-runtime-source) NO_RT=1; shift ;;
      --host-artifact-win) [ $# -ge 2 ] || usage; HOST_WIN_DIR=$2; shift 2 ;;
      --host-artifact-mac) [ $# -ge 2 ] || usage; HOST_MAC_DIR=$2; shift 2 ;;
      --host-mac-local) MAC_LOCAL=1; shift ;;
      --core-artifact-linux) [ $# -ge 2 ] || usage; LINART=$2; shift 2 ;;
      --host-artifact-linux) [ $# -ge 2 ] || usage; HOST_LINUX_DIR=$2; shift 2 ;;
      *) usage ;;
    esac
  done
  [ -n "$INHERIT" ] && [ -n "$WOUT" ] || usage
  if [ "$INHERIT" = "$CARRY_TAG" ]; then
    [ -z "$WINART$LINART" ] && [ "$NO_RT" -eq 0 ] && [ -n "$HOST_WIN_DIR" ] && [ -n "$HOST_MAC_DIR" ] && [ -n "$HOST_LINUX_DIR" ] || usage
  else
    [ -z "$LINART$HOST_LINUX_DIR" ] || { [ -n "$LINART" ] && [ -n "$HOST_LINUX_DIR" ]; } || usage
    [ -n "$WINART" ] || usage
    [ "$MAC_LOCAL" -eq 0 ] || [ -n "$HOST_MAC_DIR" ] || usage
  fi
else
  while [ $# -gt 0 ]; do
    case "$1" in
      --host-artifact-win) [ $# -ge 2 ] || usage; HOST_WIN_DIR=$2; shift 2 ;;
      --host-artifact-mac) [ $# -ge 2 ] || usage; HOST_MAC_DIR=$2; shift 2 ;;
      -*) usage ;;
      *) [ -z "$TAG" ] || usage; TAG=$1; shift ;;
    esac
  done
  [ -n "$TAG" ] || usage
fi
ROOT="${LAZ_ROOT:-${LAZPY_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}}"   # LAZPY_ROOT: the old name, kept for 1.x
cd "$ROOT"
export TZ=UTC LC_ALL=C
die() { echo "mkrelease: $*" >&2; exit 1; }
# -t and --text: two spaces before the name, as v1.0.0 has (a Windows shasum or sha256sum writes " *" by default)
if command -v shasum >/dev/null 2>&1; then SUM256="shasum -a 256 -t"; else SUM256="sha256sum --text"; fi
sha_of() { $SUM256 "$1" | cut -d' ' -f1; }
pin() { sed -n "s/^$1=//p" core/PIN; }
inp() { sed -n "s/^$1=//p" "$INPUTS"; }

# add_host_zips: copy the host zips named by --host-artifact-win / --host-artifact-mac into $OUT (needs $TAG and $OUT)
add_host_zips() {
  [ -n "$HOST_WIN_DIR$HOST_MAC_DIR$HOST_LINUX_DIR" ] || return 0
  _ver=${TAG#v}
  for _pair in "win|$HOST_WIN_DIR|windows-x64|libazhost.dll azhost.exe NOTICES.md" "mac|$HOST_MAC_DIR|macos-arm64|libazhost.dylib azhost" \
    "linux|$HOST_LINUX_DIR|linux-x64|libazhost.so azhost"; do
    _oldifs=$IFS; IFS='|'; set -- $_pair; IFS=$_oldifs
    _kind=$1; _dir=$2; _os=$3; _bins=$4
    [ -n "$_dir" ] || continue
    _name="libazahar-py-host-$_ver-$_os.zip"
    case "$_dir" in /*|?:*) ;; *) _dir="$ROOT/$_dir" ;; esac
    [ -d "$_dir" ] || die "--host-artifact-$_kind $_dir is not a folder"
    _n=$(ls "$_dir" | wc -l | tr -d ' ')
    [ "$_n" -eq 1 ] && [ -f "$_dir/$_name" ] || die "$_dir must hold exactly $_name (it holds $_n file(s))"
    # the members: exactly the two binaries, LICENSE and SOURCE.md (the Windows zip also NOTICES.md: static zlib/runtime)
    _want=$(printf '%s\n' $_bins LICENSE SOURCE.md | LC_ALL=C sort)
    _have=$(unzip -Z1 "$_dir/$_name" | LC_ALL=C sort)
    [ "$_have" = "$_want" ] || die "$_name holds [$(echo $_have)], expected [$(echo $_want)]"
    unzip -p "$_dir/$_name" SOURCE.md | grep -Eq '[0-9a-f]{40}' || die "$_name's SOURCE.md names no commit"
    cp "$_dir/$_name" "$OUT/$_name"
    echo "ok     $_name added ($(sha_of "$OUT/$_name"))"
  done
}

# ---- inherit mode: both cores new, four assets inherited from v1.0.0 by checksum -------------------------------------
win_release() {
  [ "$INHERIT" = v1.0.0 ] || die "--inherit supports v1.0.0 only"
  CORE="${LAZ_REL_CORE:-build-core/azahar_lazpy_libretro.dylib}"
  MAC_INPUTS="${LAZ_REL_INPUTS:-build-core/build.inputs}"
  BUILD="${LAZ_REL_BUILD:-build-core/build}"
  for f in "$CORE" "$MAC_INPUTS" NOTICES.md LICENSE; do [ -f "$f" ] || die "missing input $f"; done
  [ -d "$BUILD" ] || die "missing the cmake build folder $BUILD"
  case "$WOUT" in /*|?:*) OUT=$WOUT ;; *) OUT="$ROOT/$WOUT" ;; esac
  case "$WINART" in /*|?:*) ART=$WINART ;; *) ART="$ROOT/$WINART" ;; esac
  TAG=$(basename "$OUT")
  _ver=$(sed -n 's/^version *= *"\(.*\)"/\1/p' pyproject.toml | head -1)
  [ "$TAG" = "v$_ver" ] || die "the --out folder is named $TAG, but pyproject's version is $_ver"
  [ -f tools/build-files.txt ] || die "tools/build-files.txt is missing"
  for f in azahar_lazpy_libretro.dll build.inputs NOTICES-windows-x64.md gate_f2.txt; do
    [ -f "$ART/$f" ] || die "missing $ART/$f"
  done
  RT=mingw-w64-runtime-source.tar
  [ "$NO_RT" -eq 1 ] || [ -f "$ART/$RT" ] || die "missing $ART/$RT (or pass --no-runtime-source)"
  INPUTS="$ART/build.inputs"; STAMP=202601010000
  AZTAG=$(pin AZAHAR_TAG); REV=$(pin LAZPY_REV); TOP=$(pin SRC_TOP); OSV=$(pin OPENSSL_VERSION)
  # the Windows core must be the one gate_f2.txt describes
  [ "$(sed -n 's/^core_sha256=//p' "$ART/gate_f2.txt")" = "$(sha_of "$ART/azahar_lazpy_libretro.dll")" ] \
    || die "gate_f2.txt's core_sha256 is not the DLL's sha256"
  [ "$(sed -n 1p "$ART/gate_f2.txt")" = "gate_f2 1 target=win64" ] || die "gate_f2.txt does not start with 'gate_f2 1 target=win64'"
  MAC_ZIP="azahar_lazpy_libretro-$AZTAG-lazpy.$REV-macos-arm64.zip"
  WIN_ZIP="azahar_lazpy_libretro-$AZTAG-lazpy.$REV-windows-x64.zip"
  SRC_ASSET="azahar-unified-source-$AZTAG-lazpy-nokeys.tar.xz"
  OSSL_ASSET="openssl-$OSV.tar.gz"
  SNAP_ASSET="citra_system_archives-f470e0c.tar.gz"
  NEW_BUILD="libazahar-py-core-build-$TAG.tar.gz"
  BUILD_ASSET=$NEW_BUILD; CORE_ZIP=$MAC_ZIP
  SRC_SHA=$(pin SRC_SHA256)
  OSSL_SHA=$(grep -A1 '^- Source:' core/OPENSSL.md | grep -o '[0-9a-f]\{64\}' | head -1)
  FOUR="$SRC_ASSET $OSSL_ASSET $SNAP_ASSET testapp.3dsx"

  # 1: v1.0.0's SHA256SUMS against the pinned digest, then each of the four assets against its line
  BASE="${LAZ_INHERIT_BASE:-https://github.com/GuyShtainer/libazahar-py/releases/download/$INHERIT}"
  INH="$OUT.inherit"
  if [ -z "${LAZ_INHERIT_BASE:-}" ]; then echo "note   inherited assets come from the live $INHERIT release page"; else echo "note   LAZ_INHERIT_BASE is set: a stand-in page, not the live release (a real run leaves it unset)"; fi
  # the test app's source: this tag's testapp/ folder only if it is unchanged since v1.0.0, else v1.0.0's
  git rev-parse -q --verify "refs/tags/$INHERIT" >/dev/null || die "tag $INHERIT is not in this clone (git fetch --tags)"
  if git diff --quiet "$INHERIT" HEAD -- testapp/; then APP_SRC_TAG=$TAG; else APP_SRC_TAG=$INHERIT; fi
  rm -rf "$OUT" "$INH"; mkdir -p "$OUT" "$INH"
  curl -fsSL --retry 2 -o "$INH/SHA256SUMS" "$BASE/SHA256SUMS" || die "download failed: $BASE/SHA256SUMS"
  [ "$(sha_of "$INH/SHA256SUMS")" = "$V1_0_0_SHA256SUMS" ] || die "v1.0.0's SHA256SUMS does not match V1_0_0_SHA256SUMS"
  echo "ok     v1.0.0 SHA256SUMS matches the pin"
  for name in $FOUR; do
    _line=$(grep -c "^[0-9a-f]\{64\}  $name\$" "$INH/SHA256SUMS" || true)
    [ "$_line" -eq 1 ] || die "v1.0.0's SHA256SUMS has $_line line(s) for $name"
    _want=$(sed -n "s/^\([0-9a-f]\{64\}\)  $name\$/\1/p" "$INH/SHA256SUMS")
    curl -fsSL --retry 2 -o "$INH/$name" "$BASE/$name" || die "download failed: $BASE/$name"
    [ "$(sha_of "$INH/$name")" = "$_want" ] || die "$name does not match v1.0.0's SHA256SUMS line"
    echo "ok     $name"
  done
  # 2: the four against the pins this repo already holds
  _nokeys=$(sed -n 's/^SRC_SHA256=//p' core/PIN-nokeys)
  [ "$(sha_of "$INH/$SRC_ASSET")" = "$_nokeys" ] || die "$SRC_ASSET does not match core/PIN-nokeys"
  [ -n "$OSSL_SHA" ] && [ "$(sha_of "$INH/$OSSL_ASSET")" = "$OSSL_SHA" ] || die "$OSSL_ASSET does not match core/OPENSSL.md"
  [ "$(sha_of "$INH/$SNAP_ASSET")" = "$SNAP_SHA" ] || die "$SNAP_ASSET does not match this script's SNAP_SHA"
  _fetch() { sed -n "s/^$1=//p" tools/fetch.sh | head -1; }
  [ "$(sha_of "$INH/testapp.3dsx")" = "$(_fetch TESTAPP_SHA)" ] || die "testapp.3dsx does not match fetch.sh's TESTAPP_SHA"
  echo "ok     four repo pins agree with the inherited bytes"
  # the macOS core must be new: v1.0.0's page may list neither its name nor its bytes
  if grep -q "  $MAC_ZIP\$" "$INH/SHA256SUMS"; then die "$MAC_ZIP is v1.0.0's macOS zip name: LAZPY_REV in core/PIN was not raised"; fi
  _coresha=$(sha_of "$CORE")
  if grep -q "^$_coresha  " "$INH/SHA256SUMS"; then die "$CORE has the bytes of an asset of v1.0.0 (a stale core)"; fi
  for name in $FOUR; do cp "$INH/$name" "$OUT/$name"; done
  cp NOTICES.md "$OUT/NOTICES.md"

  # 3a: the macOS zip, made here from this machine's core (SOURCE.md inside it is the macOS one)
  STG="$OUT.stage"; rm -rf "$STG"; mkdir -p "$STG"
  TARBALL="$OUT/$SRC_ASSET"
  _win_inputs=$INPUTS; INPUTS=$MAC_INPUTS
  make_source_md
  make_core_zip
  INPUTS=$_win_inputs
  rm -f "$OUT/SOURCE.md"

  # 3: the Windows zip
  rm -rf "$STG"; mkdir -p "$STG/zip"
  cp "$ART/azahar_lazpy_libretro.dll" "$STG/zip/azahar_lazpy_libretro.dll"
  cp "$ART/NOTICES-windows-x64.md" "$STG/zip/NOTICES.md"
  cp LICENSE "$STG/zip/LICENSE"
  tar -xOJf "$OUT/$SRC_ASSET" "$TOP/license.txt" > "$STG/zip/COPYING-azahar.txt"
  cp "$INPUTS" "$STG/zip/build.inputs"
  win_zip_source_md > "$STG/zip/SOURCE.md"
  for f in "$STG"/zip/*; do touch -t "$STAMP" "$f"; done
  (cd "$STG/zip" && zip -X -9 -q "$OUT/$WIN_ZIP" COPYING-azahar.txt LICENSE NOTICES.md SOURCE.md azahar_lazpy_libretro.dll build.inputs)
  cp "$ART/NOTICES-windows-x64.md" "$OUT/NOTICES-windows-x64.md"
  [ "$NO_RT" -eq 1 ] || cp "$ART/$RT" "$OUT/$RT"

  # 4: the build-files asset: git archive of exactly the paths in tools/build-files.txt
  # shellcheck disable=SC2046  # intentional split: one repo path per line, none with a space (CR stripped: a Windows checkout may add it)
  git archive --format=tar.gz --prefix=libazahar-py-core-build/ -o "$OUT/$NEW_BUILD" HEAD $(tr -d '\r' < tools/build-files.txt)

  # 5: the Linux files and the host zips (when given), SOURCE.md (all binaries) and SHA256SUMS
  [ -z "$LINART" ] || add_linux_core
  add_host_zips
  top_source_md > "$OUT/SOURCE.md"
  _names=$(cd "$OUT" && ls | LC_ALL=C sort)
  # shellcheck disable=SC2086  # intentional split of the sorted asset names
  (cd "$OUT" && $SUM256 $_names > "$OUT.sums")
  mv "$OUT.sums" "$OUT/SHA256SUMS"
  rm -rf "$STG" "$INH"
  echo "staged $OUT:"
  (cd "$OUT" && ls -l | sed 's/^/  /')
  echo "SHA256SUMS sha256 $(sha_of "$OUT/SHA256SUMS")"
}

# ---- carry mode: the core is the carried release's, so its ten files are copied; only the host zips, SOURCE.md and SHA256SUMS are new --
carry_release() {
  case "$WOUT" in /*|?:*) OUT=$WOUT ;; *) OUT="$ROOT/$WOUT" ;; esac
  TAG=$(basename "$OUT")
  _ver=$(sed -n 's/^version *= *"\(.*\)"/\1/p' pyproject.toml | head -1)
  [ "$TAG" = "v$_ver" ] || die "the --out folder is named $TAG, but pyproject's version is $_ver"
  [ -f tools/build-files.txt ] || die "tools/build-files.txt is missing"
  git rev-parse -q --verify "refs/tags/$INHERIT" >/dev/null || die "tag $INHERIT is not in this clone (git fetch --tags)"
  # shellcheck disable=SC2046  # intentional split: one repo path per line, none with a space
  # test-linux.yml made no carried binary (release_check.py CARRY_IGNORED_BUILD_FILES)
  git diff --quiet "$INHERIT" HEAD -- core NOTICES.md $(tr -d '\r' < tools/build-files.txt | grep -vx -e '.github/workflows/test-linux.yml') \
    || die "core/, NOTICES.md or a build file differs from $INHERIT: its core cannot be carried over"
  AZTAG=$(pin AZAHAR_TAG); REV=$(pin LAZPY_REV); OSV=$(pin OPENSSL_VERSION)
  MAC_ZIP="azahar_lazpy_libretro-$AZTAG-lazpy.$REV-macos-arm64.zip"
  WIN_ZIP="azahar_lazpy_libretro-$AZTAG-lazpy.$REV-windows-x64.zip"
  SRC_ASSET="azahar-unified-source-$AZTAG-lazpy-nokeys.tar.xz"
  OSSL_ASSET="openssl-$OSV.tar.gz"
  SNAP_ASSET="citra_system_archives-f470e0c.tar.gz"
  BUILD_ASSET="libazahar-py-core-build-$INHERIT.tar.gz"
  RT=mingw-w64-runtime-source.tar
  LINUX_ZIP="azahar_lazpy_libretro-$AZTAG-lazpy.$REV-linux-x64.zip"
  LINUX_BUILD="libazahar-py-linux-build-$INHERIT.tar.gz"
  CARRIED="$MAC_ZIP $WIN_ZIP $LINUX_ZIP NOTICES.md NOTICES-windows-x64.md NOTICES-linux-x64.md $BUILD_ASSET $LINUX_BUILD $SRC_ASSET $OSSL_ASSET $SNAP_ASSET $RT testapp.3dsx"

  BASE="${LAZ_INHERIT_BASE:-https://github.com/GuyShtainer/libazahar-py/releases/download/$INHERIT}"
  INH="$OUT.inherit"
  if [ -z "${LAZ_INHERIT_BASE:-}" ]; then echo "note   inherited assets come from the live $INHERIT release page"; else echo "note   LAZ_INHERIT_BASE is set: a stand-in page, not the live release (a real run leaves it unset)"; fi
  rm -rf "$OUT" "$INH"; mkdir -p "$OUT" "$INH"
  curl -fsSL --retry 2 -o "$INH/SHA256SUMS" "$BASE/SHA256SUMS" || die "download failed: $BASE/SHA256SUMS"
  [ "$(sha_of "$INH/SHA256SUMS")" = "$CARRY_SUMS_SHA256" ] || die "$INHERIT's SHA256SUMS does not match CARRY_SUMS_SHA256"
  echo "ok     $INHERIT SHA256SUMS matches the pin"
  for name in SOURCE.md $CARRIED; do
    _line=$(grep -c "^[0-9a-f]\{64\}  $name\$" "$INH/SHA256SUMS" || true)
    [ "$_line" -eq 1 ] || die "$INHERIT's SHA256SUMS has $_line line(s) for $name"
    _want=$(sed -n "s/^\([0-9a-f]\{64\}\)  $name\$/\1/p" "$INH/SHA256SUMS")
    curl -fsSL --retry 2 -o "$INH/$name" "$BASE/$name" || die "download failed: $BASE/$name"
    [ "$(sha_of "$INH/$name")" = "$_want" ] || die "$name does not match $INHERIT's SHA256SUMS line"
    echo "ok     $name"
  done
  for name in $CARRIED; do cp "$INH/$name" "$OUT/$name"; done

  add_host_zips
  carry_source_md > "$OUT/SOURCE.md"
  _names=$(cd "$OUT" && ls | LC_ALL=C sort)
  # shellcheck disable=SC2086  # intentional split of the sorted asset names
  (cd "$OUT" && $SUM256 $_names > "$OUT.sums")
  mv "$OUT.sums" "$OUT/SHA256SUMS"
  rm -rf "$INH"
  echo "staged $OUT:"
  (cd "$OUT" && ls -l | sed 's/^/  /')
  echo "SHA256SUMS sha256 $(sha_of "$OUT/SHA256SUMS")"
}

# add_linux_core: the core-linux.yml artifact's zip and notices into $OUT byte for byte, and the build tarball of its commit
add_linux_core() {
  case "$LINART" in /*|?:*) _art=$LINART ;; *) _art="$ROOT/$LINART" ;; esac
  LINUX_ZIP="azahar_lazpy_libretro-$AZTAG-lazpy.$REV-linux-x64.zip"
  LINUX_BUILD="libazahar-py-linux-build-$TAG.tar.gz"
  [ -d "$_art" ] || die "--core-artifact-linux $_art is not a folder"
  _n=$(ls "$_art" | wc -l | tr -d ' ')
  [ "$_n" -eq 2 ] && [ -f "$_art/$LINUX_ZIP" ] && [ -f "$_art/NOTICES-linux-x64.md" ] \
    || die "$_art must hold exactly $LINUX_ZIP and NOTICES-linux-x64.md (it holds $_n file(s))"
  _want=$(printf '%s\n' COPYING-azahar.txt LICENSE NOTICES.md SOURCE.md azahar_lazpy_libretro.so build.inputs | LC_ALL=C sort)
  _have=$(unzip -Z1 "$_art/$LINUX_ZIP" | LC_ALL=C sort)
  [ "$_have" = "$_want" ] || die "$LINUX_ZIP holds [$(echo $_have)], expected [$(echo $_want)]"
  unzip -p "$_art/$LINUX_ZIP" NOTICES.md | cmp -s - "$_art/NOTICES-linux-x64.md" || die "$LINUX_ZIP's NOTICES.md is not NOTICES-linux-x64.md"
  _head=$(unzip -p "$_art/$LINUX_ZIP" build.inputs | sed -n 's/^head=//p')
  [ "$(git cat-file -t "$_head" 2>/dev/null)" = commit ] || die "$LINUX_ZIP's build commit '$_head' is not a commit of this repo"
  git diff --quiet "$_head" HEAD -- core tools/build-core-linux.sh || die "core/ or tools/build-core-linux.sh changed since the Linux core was built"
  cp "$_art/$LINUX_ZIP" "$OUT/$LINUX_ZIP"
  cp "$_art/NOTICES-linux-x64.md" "$OUT/NOTICES-linux-x64.md"
  # shellcheck disable=SC2046  # intentional split: one repo path per line, none with a space
  git archive --format=tar.gz --prefix=libazahar-py-core-build/ -o "$OUT/$LINUX_BUILD" "$_head" \
    $(tr -d '\r' < tools/build-files.txt) .github/workflows/core-linux.yml
  echo "ok     $LINUX_ZIP added ($(sha_of "$OUT/$LINUX_ZIP"))"
}

# the Linux zip's section of SOURCE.md; $1 says how it stands to the inherited release
linux_source_md() {
  echo "## \`$LINUX_ZIP\` (Linux, x64, glibc 2.39 or newer)"
  echo
  echo "Built by the \`core-linux\` workflow and attested there; $1. Source: \`$LINUX_BUILD\` (the patches, pins, options, build script and workflow of this build), \`$SRC_ASSET\`, \`$OSSL_ASSET\`, \`$SNAP_ASSET\`, and this repository at the tag $TAG (the build script reads \`tests/gate_f2_pe.py\` and \`tests/gate_f2.py\`). The zip's own \`SOURCE.md\` and \`build.inputs\` say how it was built. Its notices are \`NOTICES-linux-x64.md\`, which is also inside the zip as \`NOTICES.md\`. Run on software Vulkan only: never on a real graphics card."
  echo
}

# carry mode's SOURCE.md: both cores are the carried release's; the test app's section is that release's own, word for word
carry_source_md() {
  _app=$(awk '/^## /{p = ($0 == "## `testapp.3dsx`")} p' "$INH/SOURCE.md")
  [ -n "$_app" ] || die "$INHERIT's SOURCE.md has no testapp.3dsx section"
  _core="The same bytes as release $INHERIT (inherited, not rebuilt)."
  _src="\`$BUILD_ASSET\` (the patches, pins, options and build script of both builds), \`$SRC_ASSET\`, \`$OSSL_ASSET\`"
  echo "# SOURCE"
  echo
  echo "Release $TAG of libazahar-py. Each binary below is listed with the assets on this page that are its corresponding source. \`SHA256SUMS\` has the sha256 of every asset."
  echo
  echo "## \`$MAC_ZIP\` (macOS 15 or later, arm64)"
  echo
  echo "$_core Source: $_src and \`$SNAP_ASSET\`. The zip's own \`SOURCE.md\` and \`build.inputs\` say how it was built. Its notices are \`NOTICES.md\`, which is also inside this zip."
  echo
  echo "## \`$WIN_ZIP\` (Windows, x64)"
  echo
  echo "$_core Source: $_src, \`$SNAP_ASSET\` and \`$RT\` (the source of libstdc++, libgcc, winpthreads and the mingw-w64 C runtime, which are linked in statically). The zip's own \`SOURCE.md\` and \`build.inputs\` say how it was built. Its notices are \`NOTICES-windows-x64.md\`, which is also inside the zip as \`NOTICES.md\`. Do not use the macOS \`NOTICES.md\` for this zip."
  echo
  printf '%s\n' "$_app"
  echo
  echo "## \`$LINUX_ZIP\` (Linux, x64, glibc 2.39 or newer)"
  echo
  echo "$_core Built by the \`core-linux\` workflow and attested there. Source: \`$LINUX_BUILD\` (the patches, pins, options, build script and workflow of this build), \`$SRC_ASSET\`, \`$OSSL_ASSET\`, \`$SNAP_ASSET\`, and this repository at the tag $INHERIT (the build script reads \`tests/gate_f2_pe.py\` and \`tests/gate_f2.py\`). The zip's own \`SOURCE.md\` and \`build.inputs\` say how it was built. Its notices are \`NOTICES-linux-x64.md\`, which is also inside the zip as \`NOTICES.md\`. Run on software Vulkan only: never on a real graphics card."
  echo
  echo "## Notices"
  echo
  echo "The three notices files are release $INHERIT's: \`NOTICES.md\` goes with the macOS zip, \`NOTICES-windows-x64.md\` goes with the Windows zip, \`NOTICES-linux-x64.md\` goes with the Linux zip."
  host_source_md
}

# one SOURCE.md section per host zip in $OUT
host_source_md() {
  for _h in "$OUT"/libazahar-py-host-*.zip; do
    [ -f "$_h" ] || continue
    _built="Built by the \`host-bin\` workflow and attested there."
    case "$(basename "$_h")" in
      *macos*) [ "$MAC_LOCAL" -eq 0 ] || _built="Built on the maintainer's Mac with the steps of the \`host-bin\` workflow; it has no attestation." ;;
    esac
    echo
    echo "## \`$(basename "$_h")\`"
    echo
    echo "The prebuilt host (libazhost and azhost, no core). Source: this repository at the tag $TAG; the zip's own \`SOURCE.md\` names the commit it was built from. $_built"
    case "$(basename "$_h")" in
      *windows*) echo "It carries its own \`NOTICES.md\` (zlib, winpthreads, the mingw-w64 runtime, libgcc)." ;;
      *macos*|*linux*) echo "It links system libraries only, so it carries no notices file." ;;
    esac
  done
}

# the Windows zip's own SOURCE.md: the binary, its inputs, the pieces linked in
win_zip_source_md() {
  echo "# SOURCE"
  echo
  echo "What the binary is: \`azahar_lazpy_libretro.dll\`, Windows x64. Azahar $AZTAG (commit $(pin AZAHAR_COMMIT)) with libazahar-py's patches, built with OpenSSL $OSV linked statically, cross-compiled with mingw-w64 in a container whose image is pinned in \`build.inputs\`. Release tag: $TAG."
  echo
  echo "Built at repository commit $(inp head). \`build.inputs\` in this zip records the exact inputs: the container image, the cmake command, the OpenSSL source sha256 and the build script."
  echo
  echo "## Corresponding Source, all on the release page"
  echo
  echo "1. \`$SRC_ASSET\`: the Azahar source the binary was built from, plus the patches in \`$NEW_BUILD\`."
  echo "2. \`$OSSL_ASSET\`: OpenSSL's own tarball, the source of the statically linked OpenSSL."
  echo "3. \`$SNAP_ASSET\`: the generator and fonts behind the compiled-in system archives (open-source replacement archives generated by the Citra project's citra_system_archives)."
  echo "4. \`$NEW_BUILD\`: the build script, the toolchain file, the CI workflow, the pins and the patches."
  if [ "$NO_RT" -eq 0 ]; then
    echo "5. \`$RT\`: the source of the compiler runtime parts linked in statically (libstdc++, libgcc, winpthreads and the mingw-w64 C runtime)."
  fi
  echo "$([ "$NO_RT" -eq 0 ] && echo 6 || echo 5). This repository at the tag $TAG."
}

# the release's SOURCE.md: each binary and the assets that are its source
top_source_md() {
  echo "# SOURCE"
  echo
  echo "Release $TAG of libazahar-py. Each binary below is listed with the assets on this page that are its corresponding source. \`SHA256SUMS\` has the sha256 of every asset."
  echo
  echo "## \`$MAC_ZIP\` (macOS 15 or later, arm64)"
  echo
  echo "The macOS core is new in this release: it is not release $INHERIT's build. Source: \`$NEW_BUILD\` (the patches, pins, options and build script of both builds), \`$SRC_ASSET\`, \`$OSSL_ASSET\` and \`$SNAP_ASSET\`. The zip's own \`SOURCE.md\` and \`build.inputs\` say how it was built. Its notices are \`NOTICES.md\`, which is also inside this zip. This core is built on the maintainer's Mac and has no attestation."
  echo
  echo "## \`$WIN_ZIP\` (Windows, x64)"
  echo
  echo "Source: \`$NEW_BUILD\`, \`$SRC_ASSET\`, \`$OSSL_ASSET\`, \`$SNAP_ASSET\`$([ "$NO_RT" -eq 1 ] || printf ' and `%s` (the source of libstdc++, libgcc, winpthreads and the mingw-w64 C runtime, which are linked in statically)' "$RT"). The zip's own \`SOURCE.md\` and \`build.inputs\` say how it was built. Its notices are \`NOTICES-windows-x64.md\`, which is also inside the zip as \`NOTICES.md\`. Do not use the macOS \`NOTICES.md\` for this zip. Built by GitHub: the attestation is of the DLL inside the zip, not of the zip."
  echo
  [ -z "$LINART" ] || linux_source_md "new in this release"
  echo "## \`testapp.3dsx\`"
  echo
  echo "The same bytes as release $INHERIT (inherited, not rebuilt). Source: the \`testapp/\` folder of this repository at the tag $APP_SRC_TAG."
  echo
  echo "## Notices"
  echo
  echo "\`NOTICES.md\` goes with the macOS zip (written for this release's macOS core, not release $INHERIT's). \`NOTICES-windows-x64.md\` goes with the Windows zip.$([ -z "$LINART" ] || printf ' `NOTICES-linux-x64.md` goes with the Linux zip.')"
  host_source_md
}

# ---- the source asset: Azahar's tarball minus the drop list, plus a note member (first) ----------------------------
make_source_asset() {
  # members dropped: a name equal to an entry or under it (the entry's own directory member counts)
  _n=$(tar -tf "$TARBALL" | awk -v top="$TOP" 'BEGIN { e = top "/externals/libressl" }
    { name = $0; sub(/\/$/, "", name); if (name == e || index(name, e "/") == 1) c++ }
    END { print c + 0 }')
  mkdir -p "$STG/note/$TOP"
  printf '%s\n' "Removed by libazahar-py on 2026-11-13 from Azahar's azahar-unified-source-$AZTAG.tar.xz (sha256 $SRC_SHA), before building its core: src/core/hw/default_keys.h, src/core/hle/service/http/ctr-common-1-cert.h and src/core/hle/service/http/ctr-common-1-key.h (console key and certificate data, not used by this build: patches 0007 and 0008, ENABLE_BUILTIN_KEYBLOB=OFF); externals/libressl/, the bundled LibreSSL, $_n members (not used: this build links OpenSSL $OSV, USE_SYSTEM_OPENSSL=ON). Every other file is unchanged." \
    > "$STG/note/$TOP/LIBAZAHAR-PY-REMOVED.txt"
  touch -t "$STAMP" "$STG/note/$TOP/LIBAZAHAR-PY-REMOVED.txt"
  set --
  for e in $DROP; do set -- "$@" --exclude "$TOP/$e"; done
  case "$TARBALL" in /*) _abs=$TARBALL ;; *) _abs="$ROOT/$TARBALL" ;; esac
  tar -c -J -f "$OUT/$SRC_ASSET" --uid 0 --gid 0 --uname '' --gname '' "$@" -C "$STG/note" "$TOP/LIBAZAHAR-PY-REMOVED.txt" "@$_abs"
  [ "$(tar -tf "$OUT/$SRC_ASSET" | grep -c 'externals/libressl')" -eq 0 ] || die "externals/libressl is still in the source asset"
}

# ---- SOURCE.md --------------------------------------------------------------------------------------------------
make_source_md() {
  _ssha=$(sha_of "$OUT/$SRC_ASSET")
  _cc=$(grep -h '^set(CMAKE_C_COMPILER_\(ID\|VERSION\) ' "$BUILD"/CMakeFiles/*/CMakeCCompiler.cmake | sed 's/^set([A-Z_]*_COMPILER_[A-Z]* "\(.*\)")$/\1/' | tr '\n' ' ' | sed 's/ $//')
  _cxx=$(grep -h '^set(CMAKE_CXX_COMPILER_\(ID\|VERSION\) ' "$BUILD"/CMakeFiles/*/CMakeCXXCompiler.cmake | sed 's/^set([A-Z_]*_COMPILER_[A-Z]* "\(.*\)")$/\1/' | tr '\n' ' ' | sed 's/ $//')
  {
    echo "# SOURCE"
    echo
    echo "What the binary is: \`azahar_lazpy_libretro.dylib\`, macOS 15 or later, arm64. Azahar $AZTAG (commit $(pin AZAHAR_COMMIT)) with libazahar-py's patches, built with OpenSSL $OSV linked statically. Release tag: $TAG."
    echo
    echo "Built at repository commit $(inp head) (translate older SHAs with \`docs/commit-map-g24.tsv\`, then docs/commit-map-g13.tsv, then docs/commit-map-g9.tsv, then docs/commit-map-g8c.tsv, then docs/commit-map-g8b.tsv, then docs/commit-map-g8.tsv)."
    echo
    echo "The build script \`tools/build-core.sh\` has sha256 $(inp script). The patches, in order:"
    echo
    sed -n 's/^patch \(.*\)=\([0-9a-f]*\)$/- `\1` sha256 \2/p' "$INPUTS"
    echo
    echo "## Corresponding Source, all on this release page"
    echo
    echo "1. \`$SRC_ASSET\`, sha256 $_ssha: Azahar's \`azahar-unified-source-$AZTAG.tar.xz\` ($(pin SRC_URL), sha256 $SRC_SHA) minus the drop list, plus the note member \`$TOP/LIBAZAHAR-PY-REMOVED.txt\`. The binary was built from exactly this tree plus the patches. Azahar's original tarball also contains the bundled LibreSSL; we removed it with the three headers."
    echo "2. \`$OSSL_ASSET\`, sha256 $OSSL_SHA: OpenSSL's own tarball (https://github.com/openssl/openssl/releases/download/openssl-$OSV/$OSSL_ASSET), the source of the statically linked \`libssl.a\` and \`libcrypto.a\`. \`core/OPENSSL.md\` says how they were built."
    echo "3. \`$SNAP_ASSET\`, sha256 $SNAP_SHA: the generator and fonts behind the compiled-in system archives (open-source replacement archives generated by the Citra project's citra_system_archives)."
    echo "4. \`$BUILD_ASSET\`: the patches, the pins, the options, \`core/OPENSSL.md\` and the build script."
    echo "5. This repository at the tag $TAG."
    echo
    echo "## The build"
    echo
    echo "The cmake command (\`<repo>\` is the checkout):"
    echo
    echo '```text'
    inp cmake
    echo '```'
    echo
    echo "Compilers (from the cmake configure step): C $_cc; C++ $_cxx."
    echo
    echo "## Rebuilding"
    echo
    echo "Homebrew ships only its current \`openssl@3\`. If it is $OSV, \`tools/build-core.sh\` finds it. If not, build $OSV from (2) with the recipe in \`core/OPENSSL.md\` (not tested by this project) and set \`LAZ_OPENSSL_PREFIX\` to its install prefix. Then \`LAZ_CORE_PIN=core/PIN-nokeys tools/build-core.sh --build\`."
  } > "$OUT/SOURCE.md"
}

# ---- the core zip -------------------------------------------------------------------------------------------------
make_core_zip() {
  mkdir -p "$STG/zip"
  cp "$CORE" "$STG/zip/azahar_lazpy_libretro.dylib"
  cp NOTICES.md "$STG/zip/NOTICES.md"
  cp LICENSE "$STG/zip/LICENSE"
  tar -xOJf "$TARBALL" "$TOP/license.txt" > "$STG/zip/COPYING-azahar.txt"
  cp "$OUT/SOURCE.md" "$STG/zip/SOURCE.md"
  cp "$INPUTS" "$STG/zip/build.inputs"
  for f in "$STG"/zip/*; do touch -t "$STAMP" "$f"; done
  case "$OUT" in /*|?:*) _abs="$OUT/$CORE_ZIP" ;; *) _abs="$ROOT/$OUT/$CORE_ZIP" ;; esac
  (cd "$STG/zip" && zip -X -9 -q "$_abs" COPYING-azahar.txt LICENSE NOTICES.md SOURCE.md azahar_lazpy_libretro.dylib build.inputs)
}

if [ "$INHERIT" = "$CARRY_TAG" ]; then carry_release; exit 0; fi
if [ -n "$INHERIT" ]; then win_release; exit 0; fi

CORE="${LAZ_REL_CORE:-build-core/azahar_lazpy_libretro.dylib}"
INPUTS="${LAZ_REL_INPUTS:-build-core/build.inputs}"
APP="${LAZ_REL_APP:-build/testapp.3dsx}"
TARBALL="${LAZ_REL_TARBALL:-$(pin SRC_FILE)}"
OSSL="${LAZ_REL_OSSL:-dl/openssl-src/openssl-$(pin OPENSSL_VERSION).tar.gz}"
SNAP="${LAZ_REL_SNAP:-dl/sysarch-src/citra_system_archives-f470e0c.tar.gz}"
BUILD="${LAZ_REL_BUILD:-build-core/build}"
NEWLIB="${LAZ_REL_NEWLIB:-dl/newlib-licence/COPYING.NEWLIB-4.6.0}"
for f in "$CORE" "$INPUTS" "$APP" "$TARBALL" "$OSSL" "$SNAP" "$NEWLIB" NOTICES.md LICENSE; do
  [ -f "$f" ] || die "missing input $f"
done

AZTAG=$(pin AZAHAR_TAG); REV=$(pin LAZPY_REV); TOP=$(pin SRC_TOP); DROP=$(pin LAZ_CORE_DROP); OSV=$(pin OPENSSL_VERSION)
SRC_SHA=$(pin SRC_SHA256)
[ "$(sha_of "$TARBALL")" = "$SRC_SHA" ] || die "$TARBALL does not match core/PIN's SRC_SHA256"
OSSL_SHA=$(grep -A1 '^- Source:' core/OPENSSL.md | grep -o '[0-9a-f]\{64\}' | head -1)
[ -n "$OSSL_SHA" ] && [ "$(sha_of "$OSSL")" = "$OSSL_SHA" ] || die "$OSSL does not match core/OPENSSL.md's sha256"
[ "$(sha_of "$SNAP")" = "$SNAP_SHA" ] || die "$SNAP does not match this script's SNAP_SHA"
[ "$(sha_of "$NEWLIB")" = "$NEWLIB_SHA" ] || die "$NEWLIB does not match this script's NEWLIB_SHA"
[ "$DROP" = "src/core/hw/default_keys.h src/core/hle/service/http/ctr-common-1-cert.h src/core/hle/service/http/ctr-common-1-key.h externals/libressl" ] \
  || die "core/PIN's LAZ_CORE_DROP differs from the one the note text describes"

CORE_ZIP="azahar_lazpy_libretro-$AZTAG-lazpy.$REV-macos-arm64.zip"
SRC_ASSET="azahar-unified-source-$AZTAG-lazpy-nokeys.tar.xz"
OSSL_ASSET="openssl-$OSV.tar.gz"
SNAP_ASSET="citra_system_archives-f470e0c.tar.gz"
BUILD_ASSET="libazahar-py-core-build-$TAG.tar.gz"
OUT="runs/release/$TAG"; STG="runs/release/$TAG.stage"
rm -rf "$OUT" "$STG"; mkdir -p "$OUT" "$STG"
STAMP=202601010000

make_source_asset
make_source_md
make_core_zip
cp "$OSSL" "$OUT/$OSSL_ASSET"
cp "$SNAP" "$OUT/$SNAP_ASSET"
git archive --format=tar.gz --prefix=libazahar-py-core-build/ -o "$OUT/$BUILD_ASSET" HEAD core tools/build-core.sh tools/core_exports.py tools/untar_checked.py
cp "$APP" "$OUT/testapp.3dsx"
cp NOTICES.md "$OUT/NOTICES.md"
add_host_zips
_names=$(cd "$OUT" && ls | LC_ALL=C sort)
# shellcheck disable=SC2086  # intentional split of the sorted asset names
(cd "$OUT" && shasum -a 256 $_names > "$ROOT/$STG.sums")
mv "$STG.sums" "$OUT/SHA256SUMS"
rm -rf "$STG"
echo "staged $OUT:"
(cd "$OUT" && ls -l | sed 's/^/  /')
