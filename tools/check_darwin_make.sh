#!/bin/sh
# check_darwin_make.sh: the macOS half of the Makefile still prints the commands of the newest v* tag.
# It compares `make -B -n HOST_OS=Darwin all test-host test-version check` of that tag with the working tree
# (uncommitted and untracked files count), each in its own temporary folder, both folders at the same depth.
# Taken out before the compare: for each host/*.c that is new since the tag, its compile line, the mkdir before it
# and its object on the library's link line; and every line naming a test program or a fake core
# (build/test-*, build/fakecore-*, build/netcore-*), with the mkdir before it.
# Prints one line, `check_darwin_make: same as <tag>`, or the diff. Exit 0 same, 1 different, 2 could not run.
# Usage: sh tools/check_darwin_make.sh   (from anywhere inside the repository)
set -eu

top=$(git rev-parse --show-toplevel)
cd "$top"
tag=$(git tag --sort=-v:refname --list 'v*' | sed -n 1p)
[ -n "$tag" ] || { echo "check_darwin_make: no v* tag (fetch tags)" >&2; exit 2; }

root=$(mktemp -d "${TMPDIR:-/tmp}/laz-dmk.XXXXXX")
trap 'rm -rf "$root"' EXIT HUP INT TERM
mkdir -p "$root/a/src" "$root/b/src"

git archive "$tag" | tar -xf - -C "$root/a/src"
# the working tree: every tracked or untracked, not ignored file that still exists
git ls-files -co --exclude-standard | while IFS= read -r f; do
    [ -f "$f" ] && printf '%s\n' "$f"
done > "$root/files.txt"
tar -cf - -T "$root/files.txt" | tar -xf - -C "$root/b/src"

# host/*.c files new since the tag
( cd "$root/a/src" && ls host/*.c ) | sed 's|^host/||' | sort > "$root/old.txt"
( cd "$root/b/src" && ls host/*.c ) | sed 's|^host/||' | sort > "$root/cur.txt"
comm -13 "$root/old.txt" "$root/cur.txt" > "$root/new.txt"

for t in a b; do
    ( cd "$root/$t/src" && make -B -n HOST_OS=Darwin all test-host test-version check ) > "$root/$t.raw"
    sed "s|$root/$t/src|<root>|g" "$root/$t.raw" > "$root/$t.txt"
done

# drop the compile line (and the mkdir just before it) of each new file and its object on the link line
cp "$root/b.txt" "$root/b1.txt"
while IFS= read -r c; do
    [ -n "$c" ] || continue
    o="build/obj/${c%.c}.o"
    awk -v obj="$o" '
        { line[NR] = $0 }
        END {
            for (i = 1; i <= NR; i++) {
                if (index(line[i], " -c -o " obj " ") > 0) {
                    drop[i] = 1
                    if (i > 1 && line[i-1] == "mkdir -p build/obj") drop[i-1] = 1
                }
            }
            for (i = 1; i <= NR; i++) {
                if (drop[i]) continue
                s = line[i]
                if (index(s, " -c -o " obj " ") == 0) {
                    k = index(s, " " obj)
                    while (k > 0) { s = substr(s, 1, k - 1) substr(s, k + length(obj) + 1); k = index(s, " " obj) }
                }
                print s
            }
        }' "$root/b1.txt" > "$root/b2.txt"
    mv "$root/b2.txt" "$root/b1.txt"
done < "$root/new.txt"
# drop each line naming a test program or a fake core, and the `mkdir -p build` just before it
drop_tests() {
    awk '
        { line[NR] = $0 }
        END {
            for (i = 1; i <= NR; i++) if (line[i] ~ /build\/(test-|fakecore-|netcore-)/) {
                drop[i] = 1
                if (i > 1 && line[i-1] == "mkdir -p build") drop[i-1] = 1
            }
            for (i = 1; i <= NR; i++) if (!drop[i]) print line[i]
        }' "$1"
}
drop_tests "$root/a.txt" > "$root/a.cmp"
drop_tests "$root/b1.txt" > "$root/b.cmp"

if diff "$root/a.cmp" "$root/b.cmp" > "$root/ab.diff"; then
    echo "check_darwin_make: same as $tag"
else
    cat "$root/ab.diff"
    echo "check_darwin_make: DIFFERENT from $tag" >&2
    exit 1
fi
