#!/bin/sh
# Builds count, the host tests of the drawing count, against a copy of the core's source that has the patches: the core's
# own files of the count, unchanged, and as their judge Azahar's interpreter with 0073's first counting run (judge.patch).
# Usage: build.sh SRC OUT. CXX (clang++), JUDGE_FROM (a tree whose interpreter is Azahar's own; SRC by default),
# EXTRA (flags for the core's files, e.g. -ffp-contract=fast), MUTATE (a file under src/, then a sed script),
# ARCH (arm64 or x86_64; this computer's by default).
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=$1
out=$2
cxx=${CXX:-clang++}
judge=${JUDGE_FROM:-$root}
mkdir -p "$out/gen" "$out/mut"
rm -rf "$out/mut"/*
if [ -n "${MUTATE:-}" ]; then
    file=${MUTATE%% *}
    mkdir -p "$out/mut/$(dirname "$file")"
    sed "${MUTATE#* }" "$root/src/$file" >"$out/mut/$file"
    if cmp -s "$root/src/$file" "$out/mut/$file"; then
        echo "MUTATE changed nothing" >&2
        exit 2
    fi
fi
flags="${ARCH:+-arch $ARCH} -std=c++20 -O3 -DNDEBUG -w -Wno-invalid-specialization -include bit -DLAZPY_FAULTS=1 -DBOOST_ASIO_DISABLE_CONCEPTS
  -DBOOST_NO_CXX98_FUNCTION_BASE -DBOOST_ERROR_CODE_HEADER_ONLY -DBOOST_ALL_NO_LIB -DMICROPROFILE_ENABLED=0
  -DFMT_HEADER_ONLY -I$out/mut -I$out/gen -I$here -I$root/src -I$root/externals/boost
  -I$root/externals/nihstro/include -I$root/externals/fmt/include -I$root/externals/xxHash
  -I$root/externals/microprofile"
mkdir -p "$out/gen/judge/video_core/shader"
cp "$judge/src/video_core/shader/shader_interpreter.h" "$judge/src/video_core/shader/shader_interpreter.cpp" \
    "$out/gen/judge/video_core/shader/"
(cd "$out/gen/judge" && patch -p2 --batch --fuzz 0 -d . <"$here/judge.patch" >/dev/null) ||
    (cd "$out/gen" && echo "judge.patch does not apply" >&2 && exit 1)
sed 's/InterpreterEngine/JudgeEngine/g' "$out/gen/judge/video_core/shader/shader_interpreter.h" >"$out/gen/judge.h"
sed -e 's/InterpreterEngine/JudgeEngine/g' -e 's|"video_core/shader/shader_interpreter.h"|"judge.h"|' \
    "$out/gen/judge/video_core/shader/shader_interpreter.cpp" >"$out/gen/judge.cpp"
objects=""
compile() { # source, flags
    object="$out/$(basename "${1%.cpp}").o"
    source=$1
    shift
    if [ -f "$out/mut/${source#"$root"/src/}" ]; then
        source="$out/mut/${source#"$root"/src/}"
    fi
    # shellcheck disable=SC2086
    "$cxx" $flags "$@" -c "$source" -o "$object"
    objects="$objects $object"
}
core=$root/src/video_core
for f in "$core/pica/lazpy_count.cpp" "$core/pica/lazpy_pixels.cpp" "$core/pica/lazpy_shader.cpp"; do
    # shellcheck disable=SC2086
    compile "$f" -ffp-contract=off -fno-math-errno -fno-trapping-math ${EXTRA:-}
done
compile "$out/gen/judge.cpp" -ffp-contract=off
compile "$core/pica/shader_setup.cpp"
compile "$core/pica/shader_unit.cpp"
compile "$core/pica/vertex_loader.cpp"
compile "$root/src/common/cityhash.cpp"
compile "$here/stubs.cpp"
compile "$here/count.cpp" -ffp-contract=off
# shellcheck disable=SC2086
"$cxx" ${ARCH:+-arch $ARCH} $objects -o "$out/count"
