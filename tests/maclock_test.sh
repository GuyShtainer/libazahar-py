#!/bin/sh
# maclock_test.sh: tests tools/maclock.sh against a temporary lock path (LAZ_MACLOCK_DIR). Prints "ok <case>" per case,
# "maclock_test: N cases passed" at the end; a failed case prints "FAIL <case>" and the run exits 1.
# MACLOCK_PLANT_RED=1 plants a fault (the second take is expected to succeed) and must therefore FAIL.
set -eu

HERE=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d "${TMPDIR:-/tmp}/maclock.XXXXXX")
trap 'rm -rf "$T"' EXIT
LAZ_MACLOCK_DIR="$T/p9/mac.lock"; export LAZ_MACLOCK_DIR
ML="$HERE/tools/maclock.sh"
pass=0; fail=0
ok() { echo "ok $1"; pass=$((pass + 1)); }
bad() { echo "FAIL $1"; fail=$((fail + 1)); }
# expect NAME WANTED_RC CMD...  (the command's output is kept in $T/out)
expect() {
  name=$1; want=$2; shift 2
  set +e; "$@" > "$T/out" 2>&1; rc=$?; set -e
  if [ "$rc" -eq "$want" ]; then ok "$name"; else bad "$name (rc $rc, wanted $want)"; fi
}

expect "status free" 0 sh "$ML" status
expect "first take" 0 sh "$ML" take laneA
if [ "${MACLOCK_PLANT_RED:-0}" = 1 ]; then want=0; else want=1; fi
expect "second take while held fails" "$want" sh "$ML" take laneB
if grep -q "laneA" "$T/out"; then ok "the refusal names the holder"; else bad "the refusal names the holder"; fi
expect "status held" 1 sh "$ML" status
expect "release by another lane refused" 1 sh "$ML" release laneB
expect "release by the holder" 0 sh "$ML" release laneA
expect "take after release" 0 sh "$ML" take laneB
expect "release again" 0 sh "$ML" release laneB
expect "release when free" 1 sh "$ML" release laneB
LAZ_MACLOCK_POLL_S=1; export LAZ_MACLOCK_POLL_S
expect "wait when free takes at once" 0 sh "$ML" wait laneA 5
if [ "${MACLOCK_PLANT_RED:-0}" = 1 ]; then want=0; else want=1; fi
expect "wait gives up after MAX_S while held" "$want" sh "$ML" wait laneB 2
if grep -q "laneA" "$T/out"; then ok "the give-up names the holder"; else bad "the give-up names the holder"; fi
( sleep 2; sh "$ML" release laneA > /dev/null ) &
expect "wait takes once the holder releases" 0 sh "$ML" wait laneB 10
wait
expect "release after wait" 0 sh "$ML" release laneB

echo "maclock_test: $pass cases passed"
[ "$fail" -eq 0 ] || { echo "maclock_test: $fail FAILED"; exit 1; }
