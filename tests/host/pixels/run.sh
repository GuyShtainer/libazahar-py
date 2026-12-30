#!/bin/sh
# T1: run.sh SRC OUT. SRC is the patched core's src directory, OUT an existing directory for the programs and output.
# Builds the plain part of the count for arm64 and x86_64, checks both, holds their output against each other and then
# leaves each cut out in turn (the cut at w = 0 only keeps a division safe, the four sides of the viewport cover it).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$1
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
