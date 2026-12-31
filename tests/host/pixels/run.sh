#!/bin/sh
# T1, T2, T5: run.sh SRC OUT. SRC is the patched core's source tree (its src directory also does), OUT an existing
# directory for the programs and output. Builds the plain part of the count for arm64 and x86_64, checks both, holds
# their output against each other and then leaves each cut out in turn (the cut at w = 0 only keeps a division safe,
# the four sides of the viewport cover it). Then builds count (build.sh) for both and compares the last line of each of
# its parts between them.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$1
[ -d "$src/video_core" ] || src=$src/src
out=$2
for arch in arm64 x86_64; do
    clang++ -arch "$arch" -std=c++20 -O3 -ffp-contract=off -I "$src" \
        "$here/t1.cpp" "$src/video_core/pica/lazpy_pixels.cpp" -o "$out/t1-$arch"
    "$out/t1-$arch" > "$out/t1-$arch.txt"
done
cmp "$out/t1-arm64.txt" "$out/t1-x86_64.txt"
for cut in 0 1 2 3 4 6; do
    if "$out/t1-arm64" nocut "$cut" > /dev/null 2> "$out/t1-nocut$cut.txt"; then
        echo "T1 FAIL: cut $cut left out and nothing went red"
        exit 1
    fi
done
echo "T1 pass: $(wc -l < "$out/t1-arm64.txt" | tr -d ' ') results equal on arm64 and x86_64, 6 cuts each red"
for arch in arm64 x86_64; do
    ARCH=$arch sh "$here/build.sh" "${src%/src}" "$out/count-$arch"
done
for part in "bits 256" shaders mesh; do
    for arch in arm64 x86_64; do
        # shellcheck disable=SC2086
        "$out/count-$arch/count" $part > "$out/count-$arch.txt" ||
            { grep -E 'DIFF|OVER' "$out/count-$arch.txt" | head; echo "count FAIL: $part on $arch"; exit 1; }
        tail -n 1 "$out/count-$arch.txt" > "$out/count-$arch.last"
    done
    cmp "$out/count-arm64.last" "$out/count-x86_64.last" ||
        { cat "$out/count-arm64.last" "$out/count-x86_64.last"; echo "count FAIL: $part differs by machine"; exit 1; }
    cat "$out/count-arm64.last"
done
echo "count pass: equal on arm64 and x86_64"
