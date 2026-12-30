#!/bin/sh
# r0.sh BUILT_CORE_TREE OUT: build r0_time against a built core (its build-core/ and unpacked source, read only)
# into OUT. Running it is left to the caller, who holds the Mac lock: OUT/r0_time OUT/r0_10.shbin OUT/r0_100.shbin
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
TREE=$1; OUT=$2
B=$TREE/build-core/build
FLAGS=$B/src/video_core/CMakeFiles/video_core.dir/flags.make
flag() { sed -n "s/^$1 = //p" "$FLAGS"; }
mkdir -p "$OUT"
for N in 10 100; do /opt/devkitpro/tools/bin/picasso -o "$OUT/r0_$N.shbin" "$HERE/r0_$N.v.pica"; done
# the core's own defines, includes and flags, so the headers mean what they meant when the library was built
eval "c++ $(flag CXX_DEFINES) $(flag CXX_INCLUDES) $(flag CXX_FLAGS) -c \"$HERE/r0_time.cpp\" -o \"$OUT/r0_time.o\""
c++ -arch arm64 -mmacosx-version-min=15.0 "$OUT/r0_time.o" -o "$OUT/r0_time" \
  "$B/src/video_core/libvideo_core.a" "$B/src/common/libcitra_common.a" \
  "$B/externals/fmt/libfmt.a" "$B/externals/xxHash/cmake_unofficial/libxxhash.a" \
  "$B/externals/zstd/build/cmake/lib/libzstd.a" "$B/externals/libboost_serialization.a" \
  "$B/externals/libboost_iostreams.a" -framework Cocoa
echo "built $OUT/r0_time"
