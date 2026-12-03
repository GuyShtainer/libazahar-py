#!/bin/bash
# PC job for item laz-906 (MSYS2 bash -l; shipped by tar over ssh): the shared lock, then the baseline and/or the restore probe.
#   pc-leak906.sh <lane-dir> <baseline|l2|both> [core-dll]    (lane-dir holds the shipped repo files; the core defaults to the
#   v1.3.0 release core that tools/fetch.sh puts in <lane-dir>/dl/lazpy-core/)
set -eu
lane=${1:?lane dir}; what=${2:?baseline|l2|both}; core=${3:-$lane/dl/lazpy-core/azahar_lazpy_libretro.dll}
lock=/d/lazpy/p8/pc.lock
w10=${LAZPY_W10:-/d/lazpy/p7/w10}                          # the phase 7 lane that holds the venv with pytest and cenv.sh
out_name=${LEAK_OUT:-baseline}                             # one name for the workdir and the tee file
# LEAK_OPTS="--option citra_graphics_api=Software" adds core options to the baseline run; LEAK_OUT=name picks the output file
i=0
while ! mkdir "$lock" 2>/dev/null; do                      # never break a held lock
  i=$((i + 1)); [ $i -gt 270 ] && { echo "pc-leak906: lock held 45 min by $(cat $lock/owner 2>/dev/null)"; exit 75; }
  sleep 10
done
echo "leak9 $(date +%H:%M:%S)" > "$lock/owner"; trap 'rm -rf "$lock"' EXIT
free_mb=$(awk '/MemFree/{print int($2/1024)}' /proc/meminfo); need=$((2048 + 614 * 2))
[ "$free_mb" -ge "$need" ] || { echo "pc-leak906: free RAM ${free_mb} MB < ${need} MB"; exit 76; }
cd "$lane"
PY=$w10/repo/.venv/Scripts/python.exe               # the venv with pytest (test_handles_live imports it)
run() { sh $w10/cenv.sh env LAZ_HOST="$(cygpath -w "$lane/build/libazhost.dll")" LAZ_SLOT_DIR="$(cygpath -w "$lane/slots")" \
  LAZ_MAX_INSTANCES=2 "$PY" -I "$@"; }
mkdir -p "$lane/slots" "$lane/out"
[ -f "$core" ] && [ -f build/libazhost.dll ] && [ -f build/testapp.3dsx ] || sh tools/fetch.sh --lazpy-core --host --testapp
core_w=$(cygpath -w "$core"); app_w=$(cygpath -w "$lane/build/testapp.3dsx")
if [ "$what" = baseline ] || [ "$what" = both ]; then
  rm -rf "$lane/out/$out_name"
  run tools/leak_baseline.py --core "$core_w" --app "$app_w" --workdir "$(cygpath -w "$lane/out/$out_name")" ${LEAK_OPTS:-} 2>&1 | tee "$lane/out/$out_name.txt"
fi
if [ "$what" = l2 ] || [ "$what" = both ]; then
  rm -rf "$lane/out/l2"
  run tools/restore_probe.py --core "$core_w" --app "$app_w" --workdir "$(cygpath -w "$lane/out/l2")" 2>&1 | tee "$lane/out/l2.txt" || true
fi
