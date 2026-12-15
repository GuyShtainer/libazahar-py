#!/bin/sh
# maclock.sh: the Mac's one-job-at-a-time lock for phase 9 (plan section 4). A directory made with mkdir is the lock
# (mkdir is atomic); the file "holder" inside names the lane and the time. The lock lives in the MAIN checkout's
# runs/p9/mac.lock, found through `git rev-parse --git-common-dir`, so every worktree shares it.
#
#   tools/maclock.sh take LANE      exit 0 and print "taken" when free; exit 1 and print the holder when held
#   tools/maclock.sh release LANE   exit 0 when LANE holds it; exit 1 (lock kept) when another lane does
#   tools/maclock.sh status         print "free" or "held: <lane> since <time>"; exit 0 when free, 1 when held
#   tools/maclock.sh wait LANE [MAX_S]  take, retrying every 30 s (LAZ_MACLOCK_POLL_S) up to MAX_S (default 3600);
#                                   exit 0 and print "taken" once it has it, exit 1 and print the holder when MAX_S runs out
#
# LAZ_MACLOCK_DIR overrides the lock path (the test uses it). A holder that died leaves the lock: ask the main loop,
# then `tools/maclock.sh release LANE` as that lane. Never delete the folder by hand.
set -eu

HERE=$(cd "$(dirname "$0")/.." && pwd)
if [ -n "${LAZ_MACLOCK_DIR:-}" ]; then
  LOCK=$LAZ_MACLOCK_DIR
else
  COMMON=$(cd "$HERE" && git rev-parse --git-common-dir)
  COMMON=$(cd "$HERE" && cd "$COMMON" && pwd)
  LOCK=$(dirname "$COMMON")/runs/p9/mac.lock
fi

holder() { cat "$LOCK/holder" 2>/dev/null || echo "unknown"; }

usage() { echo "usage: maclock.sh take LANE | wait LANE [MAX_S] | release LANE | status" >&2; exit 2; }

[ $# -ge 1 ] || usage
cmd=$1
case "$cmd" in
  take)
    [ $# -eq 2 ] || usage
    mkdir -p "$(dirname "$LOCK")"
    if mkdir "$LOCK" 2>/dev/null; then
      printf '%s %s\n' "$2" "$(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/holder"
      echo "taken"
    else
      echo "held: $(holder)" >&2
      exit 1
    fi
    ;;
  wait)
    [ $# -eq 2 ] || [ $# -eq 3 ] || usage
    max=${3:-3600}; poll=${LAZ_MACLOCK_POLL_S:-30}; waited=0
    case "$max$poll" in *[!0-9]*) usage ;; esac
    mkdir -p "$(dirname "$LOCK")"
    while :; do
      if mkdir "$LOCK" 2>/dev/null; then
        printf '%s %s\n' "$2" "$(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/holder"
        echo "taken"
        exit 0
      fi
      if [ "$waited" -ge "$max" ]; then
        echo "held: $(holder) (waited ${waited} s)" >&2
        exit 1
      fi
      sleep "$poll"
      waited=$((waited + poll))
    done
    ;;
  release)
    [ $# -eq 2 ] || usage
    if [ ! -d "$LOCK" ]; then echo "not held" >&2; exit 1; fi
    current=$(holder)
    if [ "${current%% *}" != "$2" ]; then
      echo "held by another lane: $current" >&2
      exit 1
    fi
    rm -f "${LOCK:?}/holder"
    rmdir "$LOCK"
    echo "released"
    ;;
  status)
    if [ -d "$LOCK" ]; then
      current=$(holder)
      echo "held: ${current%% *} since ${current#* }"
      exit 1
    fi
    echo "free"
    ;;
  *) usage ;;
esac
