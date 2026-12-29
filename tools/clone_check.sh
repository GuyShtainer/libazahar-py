#!/bin/sh
# clone_check.sh: follow the README from a fresh clone, in a clean environment (step H; the main loop runs it at I2, I5).
#
#   sh tools/clone_check.sh --repo <path or URL> --branch <name> --out <dir> [--release-base <url>] [--until host]
#                           [--stock-core <path>] [--fixture <dir>] [--old-core <path>] [--old4-core <path>]
#                           [--old6-core <path>]
#                           [--probe-app <dir>] [--p16-apps <dir>] [--app-dir <dir>] [--no-build] [--dry-run]
#                           [--tests <file>]... [--deselect <nodeid>]... [--until quickstart]
#
# macOS: 1 clone; 2 the README's steps block (ends with the quickstart); 3 the build block, then the quickstart on the
# freshly built test app; 4 the full test suite on the default core.
# Windows (the MSYS2 MINGW64 shell; run with the PC's Python from LAZ_WIN_PY, default C:\lazpy\venv\Scripts\python.exe,
# whose venv's pyvenv.cfg names the base interpreter that makes the clone's venv; that path is read at run time and
# never written down): 1 clone; 2 the README's Windows block (steps-win; its pacman and clone lines are dropped, the
# clone is ours); 3 `make test-host`; 4 the full suite with -rs and a junit file, then tools/skips_check.py --list w7.
# The devkitARM build block is skipped: the release test app (fetch.sh) is used, and the log says so.
#
# Nothing from another checkout is used: no linked dl/, no copied vendor/, no prebuilt build/. The named deviations:
#   --release-base URL  sets LAZ_RELEASE_BASE (a release that is not published yet)
#   --stock-core PATH   sets LAZ_STOCK_CORE in the clean environment (Azahar's own core, for the comparison tests)
#   --fixture DIR       copies DIR (a release's state fixture) to runs/release-fixtures/<name>/ in the clone, on every
#                       system, before pytest. DIR's fixture.json must name this system (win32, darwin or linux; no
#                       "platform" means darwin): a fixture of another system would pass without loading its state
#   --old-core PATH     sets LAZ_CORE_OLD (a lazpy.2 core: the lazpy.3 refusal and state-crossing tests need one;
#                       no release ships it)
#   --old4-core PATH    sets LAZ_CORE_OLD4 (the kept lazpy.4 core the phase 16 state-crossing test loads)
#   --old6-core PATH    sets LAZ_CORE_OLD6 (the kept lazpy.6 core the state-crossing test loads)
#   --probe-app DIR     copies DIR's testapp-probe.3dsx and testapp-probe.elf to the clone's build/ (the fault, svc
#                       0x11 and exit-watch tests need them; make testapp-probe needs devkitARM and no release ships it)
#   --p16-apps DIR      copies DIR's testapp-camnfc, testapp-uds and testapp-sdopen (.3dsx and .elf each),
#                       testapp-files (.cia and .elf), testapp-tone and testapp-connect (.3dsx and .elf each) to the
#                       clone's build/ (the phase 16 camera, NFC, wireless and state-path tests, the .cia tests, the
#                       sound tests and phase 25's live rows need them; no release ships them). All twelve files are
#                       needed. Copied where --probe-app is
#   --app-dir DIR       copies DIR's testapp, testapp-shift and testapp-moved (.3dsx and .elf) to the clone's build/, replacing the release test app
#                       that fetch.sh put there (or the one the build route made): the release app ships no ELF and no
#                       phase 11-13 hooks, so the source-app tests need the PC's or Mac's own build. Both routes (build
#                       and --no-build) and both platforms copy it, after the fetch and build steps and before pytest;
#                       the log names the copy and --dry-run prints it
#   --deselect NODEID   passes pytest --deselect NODEID (repeatable; a test the machine may not run, such as a 3-copy
#                       pool test on a PC limited to 2 copies); the log names each one
#   --tests FILE        pytest gets only the named tests/python/<name>.py files (repeatable). On every system a junit
#                       file is written, there is no re-run, and tools/skips_check.py (list w7 on Windows, mac elsewhere)
#                       requires a pass in each named file, and no skip in test_release_fixture.py
#   --until quickstart  stops after the quickstart: no fixture, no app copies, no pytest (goes with --no-build)
#   --until host        stops after the host build and `make test-host`: fetch.sh gets no --lazpy-core and no
#                       --testapp (the Windows pin may not exist yet), and the venv, quickstart and pytest do not run
#   --no-build          the README's no-compiler route instead of the build route: the steps are the block after
#                       <!-- docs_check: steps-nocc --> (macOS) or steps-nocc-win (Windows), which fetches the prebuilt
#                       host with `fetch.sh --host`. No `make` runs (so no `make test-host` on Windows and no build
#                       block on macOS), and the log says so. What it proves: the README's no-compiler steps need no make step and
#                       leave no build/obj or build/win64 behind. It does NOT prove no compiler is installed (the
#                       machine running it usually has one on PATH). Needs a release (or --release-base) that carries the host
#                       zips and pins that are filled. Not combined with --until host.
# --dry-run prints each command instead of running it. Every step's output goes to <out>/clone.log and the exit code to
# <out>/rc. No timing from this run belongs in a document.
set -eu

REPO=""; BRANCH=""; OUT=""; BASE=""; DRY=0; UNTIL=""; STOCK=""; FIXTURE=""; OLDCORE=""; PROBE=""; APPDIR=""; DESEL=""; NOBUILD=0; OLD4=""; OLD6=""; P16=""; TESTS=""
usage() { echo "usage: sh tools/clone_check.sh --repo <path|url> --branch <name> --out <dir> [--release-base <url>] [--until host] [--stock-core <path>] [--fixture <dir>] [--old-core <path>] [--old4-core <path>] [--old6-core <path>] [--probe-app <dir>] [--p16-apps <dir>] [--app-dir <dir>] [--no-build] [--deselect <nodeid>]... [--tests <file>]... [--until quickstart] [--dry-run]" >&2; exit 2; }
while [ $# -gt 0 ]; do
  case "$1" in
    --repo) [ $# -ge 2 ] || usage; REPO=$2; shift 2 ;;
    --branch) [ $# -ge 2 ] || usage; BRANCH=$2; shift 2 ;;
    --out) [ $# -ge 2 ] || usage; OUT=$2; shift 2 ;;
    --release-base) [ $# -ge 2 ] || usage; BASE=$2; shift 2 ;;
    --until) [ $# -ge 2 ] || usage; UNTIL=$2; shift 2 ;;
    --stock-core) [ $# -ge 2 ] || usage; STOCK=$2; shift 2 ;;
    --fixture) [ $# -ge 2 ] || usage; FIXTURE=$2; shift 2 ;;
    --old-core) [ $# -ge 2 ] || usage; OLDCORE=$2; shift 2 ;;
    --probe-app) [ $# -ge 2 ] || usage; PROBE=$2; shift 2 ;;
    --old4-core) [ $# -ge 2 ] || usage; OLD4=$2; shift 2 ;;
    --old6-core) [ $# -ge 2 ] || usage; OLD6=$2; shift 2 ;;
    --p16-apps) [ $# -ge 2 ] || usage; P16=$2; shift 2 ;;
    --app-dir) [ $# -ge 2 ] || usage; APPDIR=$2; shift 2 ;;
    --deselect) [ $# -ge 2 ] || usage
      case "$2" in tests/python/*::*) ;; *) echo "clone_check: --deselect takes tests/python/<file>::<test>" >&2; exit 2 ;; esac
      case "$2" in *[!A-Za-z0-9_./:-]*) echo "clone_check: --deselect $2 holds an odd character" >&2; exit 2 ;; esac
      DESEL="$DESEL --deselect $2"; shift 2 ;;
    --tests) [ $# -ge 2 ] || usage
      case "$2" in tests/python/*/*|*::*) _ok=0 ;; tests/python/?*.py) _ok=1 ;; *) _ok=0 ;; esac
      case "$2" in *[!A-Za-z0-9_./-]*) _ok=0 ;; esac
      [ "$_ok" -eq 1 ] || { echo "clone_check: --tests takes tests/python/<name>.py, not $2" >&2; exit 2; }
      TESTS="$TESTS $2"; shift 2 ;;
    --no-build) NOBUILD=1; shift ;;
    --dry-run) DRY=1; shift ;;
    *) usage ;;
  esac
done
[ -n "$REPO" ] && [ -n "$BRANCH" ] && [ -n "$OUT" ] || usage
case "$UNTIL" in ""|host|quickstart) ;; *) echo "clone_check: --until takes host or quickstart" >&2; exit 2 ;; esac
[ "$NOBUILD" -eq 0 ] || [ "$UNTIL" != host ] || { echo "clone_check: --no-build and --until host do not go together" >&2; exit 2; }
case "$OUT" in /|.|..|"") echo "clone_check: refusing --out '$OUT'" >&2; exit 2 ;; esac

WIN=0
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) WIN=1 ;; esac

if [ "$WIN" -eq 1 ]; then OUT=$(cygpath -m "$OUT" 2>/dev/null || echo "$OUT"); fi
case "$OUT" in /*|?:*) ;; *) OUT="$PWD/$OUT" ;; esac      # absolute: the steps run in other folders
[ -z "$STOCK" ] || case "$STOCK" in /*|?:*) ;; *) STOCK="$PWD/$STOCK" ;; esac
[ -z "$FIXTURE" ] || case "$FIXTURE" in /*|?:*) ;; *) FIXTURE="$PWD/$FIXTURE" ;; esac
[ -z "$OLDCORE" ] || case "$OLDCORE" in /*|?:*) ;; *) OLDCORE="$PWD/$OLDCORE" ;; esac
[ -z "$PROBE" ] || case "$PROBE" in /*|?:*) ;; *) PROBE="$PWD/$PROBE" ;; esac
[ -z "$APPDIR" ] || { if [ "$WIN" -eq 1 ]; then APPDIR=$(cygpath -m "$APPDIR" 2>/dev/null || echo "$APPDIR"); fi; case "$APPDIR" in /*|?:*) ;; *) APPDIR="$PWD/$APPDIR" ;; esac; }
[ -z "$OLD4" ] || { if [ "$WIN" -eq 1 ]; then OLD4=$(cygpath -m "$OLD4" 2>/dev/null || echo "$OLD4"); fi; case "$OLD4" in /*|?:*) ;; *) OLD4="$PWD/$OLD4" ;; esac; }
[ -z "$OLD6" ] || { if [ "$WIN" -eq 1 ]; then OLD6=$(cygpath -m "$OLD6" 2>/dev/null || echo "$OLD6"); fi; case "$OLD6" in /*|?:*) ;; *) OLD6="$PWD/$OLD6" ;; esac; }
[ -z "$P16" ] || { if [ "$WIN" -eq 1 ]; then P16=$(cygpath -m "$P16" 2>/dev/null || echo "$P16"); fi; case "$P16" in /*|?:*) ;; *) P16="$PWD/$P16" ;; esac; }
[ -z "$STOCK" ] || [ "$DRY" -eq 1 ] || [ -f "$STOCK" ] || { echo "clone_check: --stock-core $STOCK is not a file" >&2; exit 2; }
[ -z "$FIXTURE" ] || [ "$DRY" -eq 1 ] || [ -f "$FIXTURE/fixture.json" ] || { echo "clone_check: --fixture $FIXTURE has no fixture.json" >&2; exit 2; }
if [ -n "$FIXTURE" ] && [ "$DRY" -eq 0 ]; then
  # tests/python/test_release_fixture.py passes a fixture of another system without loading its state
  if [ "$WIN" -eq 1 ]; then HERE=win32; elif [ "$(uname -s)" = Darwin ]; then HERE=darwin; else HERE=linux; fi
  THERE=$(sed -n 's/.*"platform"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$FIXTURE/fixture.json" | head -n 1)
  [ "${THERE:-darwin}" = "$HERE" ] || { echo "clone_check: --fixture $FIXTURE is a ${THERE:-darwin} fixture; this system is $HERE" >&2; exit 2; }
fi
[ -z "$OLDCORE" ] || [ "$DRY" -eq 1 ] || [ -f "$OLDCORE" ] || { echo "clone_check: --old-core $OLDCORE is not a file" >&2; exit 2; }
[ -z "$PROBE" ] || [ "$DRY" -eq 1 ] || { [ -f "$PROBE/testapp-probe.3dsx" ] && [ -f "$PROBE/testapp-probe.elf" ]; } || { echo "clone_check: --probe-app $PROBE lacks testapp-probe.3dsx or .elf" >&2; exit 2; }

[ -z "$OLD4" ] || [ "$DRY" -eq 1 ] || [ -f "$OLD4" ] || { echo "clone_check: --old4-core $OLD4 is not a file" >&2; exit 2; }
[ -z "$OLD6" ] || [ "$DRY" -eq 1 ] || [ -f "$OLD6" ] || { echo "clone_check: --old6-core $OLD6 is not a file" >&2; exit 2; }
P16_FILES="testapp-camnfc.3dsx testapp-camnfc.elf testapp-uds.3dsx testapp-uds.elf testapp-sdopen.3dsx testapp-sdopen.elf testapp-files.cia testapp-files.elf testapp-tone.3dsx testapp-tone.elf testapp-connect.3dsx testapp-connect.elf"
if [ -n "$P16" ] && [ "$DRY" -eq 0 ]; then
  for name in $P16_FILES; do
    [ -f "$P16/$name" ] || { echo "clone_check: --p16-apps $P16 lacks $name" >&2; exit 2; }
  done
fi
APPDIR_FILES="testapp.3dsx testapp.elf testapp-shift.3dsx testapp-shift.elf testapp-moved.3dsx testapp-moved.elf"
if [ -n "$APPDIR" ] && [ "$DRY" -eq 0 ]; then
  for f in $APPDIR_FILES; do [ -f "$APPDIR/$f" ] || { echo "clone_check: --app-dir $APPDIR lacks $f" >&2; exit 2; }; done
fi

# q STRING: STRING as one single-quoted shell word (paths hold spaces on the PC)
q() { printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"; }

if [ "$WIN" -eq 1 ]; then
  # a Python 3.10+: LAZ_WIN_PY (the PC's venv). Its pyvenv.cfg `home =` names the base interpreter folder.
  WINPY="${LAZ_WIN_PY:-C:\\lazpy\\venv\\Scripts\\python.exe}"
  "$WINPY" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" 2>/dev/null \
    || { echo "clone_check: LAZ_WIN_PY is missing or older than Python 3.10 (never the PC's default python, which is 3.7)" >&2; exit 2; }
  CFG="$(dirname "$(dirname "$(cygpath -u "$WINPY")")")/pyvenv.cfg"
  PYHOME=$(sed -n 's/^home *= *//p' "$CFG" 2>/dev/null | tr -d '\r' | head -n 1)
  [ -n "$PYHOME" ] || { echo "clone_check: no 'home =' line in $CFG" >&2; exit 2; }
  PYBIN=$(cygpath -u "$PYHOME")
  [ -d "$PYBIN" ] || { echo "clone_check: the base interpreter folder from pyvenv.cfg is missing" >&2; exit 2; }
  VENVPY=".venv/Scripts/python.exe"; VENVPIP=".venv/Scripts/pip"
elif [ "$(uname -s)" != Darwin ]; then
  # Linux: the python3 on PATH, 3.10 or newer
  PY3=$(command -v python3 || true)
  [ -n "$PY3" ] && "$PY3" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" 2>/dev/null \
    || { echo "clone_check: no python3 of 3.10 or newer on PATH" >&2; exit 2; }
  PYBIN=$(dirname "$PY3")
  VENVPY=".venv/bin/python"; VENVPIP=".venv/bin/pip"
else
  # a Python 3.10+ as Requirements says: the 3.14 framework build, else the newest 3.1x one
  PYBIN=/Library/Frameworks/Python.framework/Versions/3.14/bin
  if [ ! -d "$PYBIN" ]; then
    PYBIN=$(ls -d /Library/Frameworks/Python.framework/Versions/3.1*/bin 2>/dev/null | tail -n 1 || true)
    [ -n "$PYBIN" ] || { echo "clone_check: no Python 3.1x under /Library/Frameworks" >&2; exit 2; }
    echo "clone_check: using $PYBIN"
  fi
  VENVPY=".venv/bin/python"; VENVPIP=".venv/bin/pip"
fi
CLONE="$OUT/repo"; LOG="$OUT/clone.log"

# the clean environment: <out>/cenv.sh runs its arguments under `env -i` with only what the steps need
CENV="sh $(q "$OUT/cenv.sh")"
make_cenv() {
  {
    echo '#!/bin/sh'
    if [ "$WIN" -eq 1 ]; then
      printf 'exec env -i HOME=%s PATH=%s MSYSTEM=MINGW64 LANG=en_US.UTF-8' "$(q "$HOME")" "$(q "$PYBIN:/mingw64/bin:/usr/bin:/bin")"
      for name in SystemRoot SYSTEMROOT SystemDrive SYSTEMDRIVE windir WINDIR COMSPEC ComSpec PATHEXT LOCALAPPDATA APPDATA USERPROFILE USERNAME TEMP TMP; do
        eval "val=\${$name:-}"
        [ -z "$val" ] || printf ' %s=%s' "$name" "$(q "$val")"
      done
    else
      printf 'exec env -i HOME=%s PATH=%s LANG=en_US.UTF-8' "$(q "$HOME")" "$(q "$PYBIN:/usr/bin:/bin:/usr/sbin:/sbin")"
    fi
    [ -z "$BASE" ] || printf ' LAZ_RELEASE_BASE=%s' "$(q "$BASE")"
    [ -z "$STOCK" ] || printf ' LAZ_STOCK_CORE=%s' "$(q "$STOCK")"
    [ -z "$OLDCORE" ] || printf ' LAZ_CORE_OLD=%s' "$(q "$OLDCORE")"
    [ -z "$OLD4" ] || printf ' LAZ_CORE_OLD4=%s' "$(q "$OLD4")"
    [ -z "$OLD6" ] || printf ' LAZ_CORE_OLD6=%s' "$(q "$OLD6")"
    echo ' "$@"'
  } > "$OUT/cenv.sh"
  # a portable load line: /proc/loadavg where there is one (MSYS2), else uptime's, else n/a
  {
    echo '#!/bin/sh'
    echo 'if [ -r /proc/loadavg ]; then cut -d" " -f1-3 /proc/loadavg'
    echo 'elif command -v uptime >/dev/null 2>&1; then uptime | sed "s/.*load averages*: //"'
    echo 'else echo "n/a"; fi'
  } > "$OUT/load.sh"
}

START=$(date +%s)
if [ "$DRY" -eq 0 ]; then
  rm -rf "$OUT"; mkdir -p "$OUT"
  trap 'rc=$?; echo "$rc" > "$OUT/rc"' EXIT
  make_cenv
fi

# run_step NAME EXPECT COMMAND: run COMMAND with sh -c, output appended to the log; EXPECT, when not empty, must
# appear in that step's output. A failure names the step and exits.
run_step() {
  _name=$1; _expect=$2; _cmd=$3
  if [ "$DRY" -eq 1 ]; then printf 'step %s: %s\n' "$_name" "$_cmd"; return 0; fi
  echo "== step $_name: $_cmd" >> "$LOG"
  _before=$(wc -l < "$LOG")
  sh -c "$_cmd" >> "$LOG" 2>&1 || { echo "clone_check: step $_name failed (see $LOG)" >&2; exit 1; }
  if [ -n "$_expect" ] && ! tail -n +"$((_before + 1))" "$LOG" | grep -q "$_expect"; then
    echo "clone_check: step $_name did not print '$_expect' (see $LOG)" >&2; exit 1
  fi
}
note() { if [ "$DRY" -eq 1 ]; then echo "note: $*"; else echo "== note: $*" >> "$LOG"; fi; }

# step 4 rule: the suite fails unless it passes. On macOS only a failure of the named time-bound tests (TIMED, a grep
# -E pattern; D's state-boot bound and the crash test's 1 s kill-to-raise bound) is re-run once, on the failed
# tests only; any other failure, or a second one,
# fails. On Windows, and with --tests, there is no re-run: the junit file must describe the run that passed
# (skips_check reads it).
NORERUN=$WIN; [ -z "$TESTS" ] || NORERUN=1
TIMED="::test_state_boot|::test_sigsegv_raises_host_crashed_fast"
LOADSH="$OUT/load.sh"
export CENV PYTEST OUT TIMED LOADSH NORERUN
PYSTEP='eval "$CENV $PYTEST -rfs" > "$OUT/pytest1.log" 2>&1; rc=$?; cat "$OUT/pytest1.log"; [ "$rc" -eq 0 ] && exit 0
[ "$NORERUN" -eq 0 ] || { echo "pytest failed (no re-run on Windows or with --tests)"; exit 1; }
n=$(grep -c "^FAILED" "$OUT/pytest1.log"); o=$(grep "^FAILED" "$OUT/pytest1.log" | grep -Evc "$TIMED")
{ [ "$n" -gt 0 ] && [ "$o" -eq 0 ]; } || { echo "failure outside the time-bound tests"; exit 1; }
echo "time-bound failure; load: $(sh "$LOADSH")"; eval "$CENV $PYTEST --lf" && echo "time-bound rerun passed (load $(sh "$LOADSH"))"'

# --no-build compiles nothing, so the tests that drive a compiled helper (build/mic-gate) skip there by name
OPTIN=""; [ "$NOBUILD" -eq 0 ] || OPTIN="LAZ_OPTIONAL_INPUTS=mic_gate "
TARGETS=" tests/python"; [ -z "$TESTS" ] || TARGETS=$TESTS
JUNIT=""; { [ "$WIN" -eq 0 ] && [ -z "$TESTS" ]; } || JUNIT=" --junitxml=\"$OUT/junit.xml\""
NICE=""; [ "$WIN" -eq 1 ] || NICE="nice -n 10 "
PYTEST="${OPTIN}LAZ_REQUIRE_EMULATOR=1 $NICE$VENVPY -m pytest -q$JUNIT$TARGETS$DESEL"
run_step clone "" "git clone --branch \"$BRANCH\" \"$REPO\" \"$CLONE\""
[ -z "$DESEL" ] || note "deselected (not run here):$DESEL"
[ -z "$OPTIN" ] || note "pytest gets ${OPTIN% }: tests that need a compiled helper skip"
[ -z "$OLD4" ] || note "--old4-core: the clean environment gets LAZ_CORE_OLD4=$OLD4"
[ -z "$OLD6" ] || note "--old6-core: the clean environment gets LAZ_CORE_OLD6=$OLD6"

# the README's no-compiler block after a marker, as a shell script (awk, as the Windows route below; docs_check.py has no such block)
nocc_emit() { printf '%s' 'awk -v m="<!-- docs_check: '"$1"' -->" '"'"'f == 0 && index($0, m) { f = 1; next } f == 1 && /^```/ { if (inb) exit; inb = 1; next } f == 1 && inb { print }'"'"' README.md'; }

if [ "$NOBUILD" -eq 1 ]; then
  if [ "$WIN" -eq 1 ]; then NOCC_MARK=steps-nocc-win; else NOCC_MARK=steps-nocc; fi
  note "--no-build: the README's no-compiler route ($NOCC_MARK): fetch.sh --host, no make, no compiler step (proves no make line runs and nothing is built; a compiler may still be on PATH here)"
  run_step steps "quickstart ok" "cd \"$CLONE\" && $(nocc_emit "$NOCC_MARK") > \"$OUT/steps.sh\" && [ -s \"$OUT/steps.sh\" ] && ! grep -Eq '(^|[^-])make( |\$)|MSBuild|pacman' \"$OUT/steps.sh\" && $CENV sh -eux \"$OUT/steps.sh\""
  run_step host-files "" "cd \"$CLONE\" && if [ $WIN -eq 1 ]; then test -f build/libazhost.dll && test -f build/azhost.exe; else test -f build/libazhost.dylib && test -x build/azhost; fi && ! test -d build/obj && ! test -d build/win64"
elif [ "$WIN" -eq 1 ]; then
  # the README's Windows block, as steps.sh. The pacman line and the clone line are the reader's own setup, not ours.
  # --until host: no --lazpy-core and no --testapp, and nothing from the venv line on (the Windows pin may not exist yet).
  EMIT='awk -v m="<!-- docs_check: steps-win -->" '"'"'f == 0 && index($0, m) { f = 1; next } f == 1 && /^```/ { if (inb) exit; inb = 1; next } f == 1 && inb { print }'"'"' README.md'
  FILTER="grep -v -e '^pacman ' -e '^cd .*git clone'"
  if [ "$UNTIL" = host ]; then
    FILTER="$FILTER | sed -e '/-m venv/,\$d' -e 's/ --lazpy-core//g' -e 's/ --testapp//g' -e 's|^sh tools/fetch.sh *\(#.*\)\{0,1\}\$|sh tools/fetch.sh --headers|'"
    note "--until host: fetch.sh runs as --headers, without the core and the test app (the Windows pin does not exist yet); venv, quickstart and pytest do not run"
  fi
  run_step steps "" "cd \"$CLONE\" && $EMIT | $FILTER > \"$OUT/steps.sh\" && [ -s \"$OUT/steps.sh\" ] && $CENV sh -eux \"$OUT/steps.sh\""
  note "windows mode: the devkitARM build block is skipped; the test app is the release's (fetch.sh), not a rebuild"
  run_step host-tests "0 failed" "cd \"$CLONE\" && $CENV make test-host"
else
  run_step steps "quickstart ok" "cd \"$CLONE\" && $CENV python3 -I tools/docs_check.py --emit-steps README.md > \"$OUT/steps.sh\" && $CENV sh -eux \"$OUT/steps.sh\""
  run_step build "" "cd \"$CLONE\" && $CENV python3 -I tools/docs_check.py --emit-steps README.md --block build > \"$OUT/build.sh\" && $CENV sh -eux \"$OUT/build.sh\""
  run_step quickstart-built "quickstart ok" "cd \"$CLONE\" && $CENV $VENVPY examples/quickstart.py build/testapp.3dsx"
fi

if [ "$UNTIL" != host ] && [ "$WIN" -eq 1 ]; then
  run_step quickstart "quickstart ok" "cd \"$CLONE\" && $CENV $VENVPY examples/quickstart.py"
fi
if [ -z "$UNTIL" ]; then
  [ -z "$FIXTURE" ] || run_step fixture "" "mkdir -p \"$CLONE/runs/release-fixtures\" && cp -R \"$FIXTURE\" \"$CLONE/runs/release-fixtures/$(basename "$FIXTURE")\""
  [ -z "$APPDIR" ] || { note "--app-dir: the test app and its shift and moved builds in build/ are replaced by $APPDIR's (built from source), not the release's"
    srcs=""; for f in $APPDIR_FILES; do srcs="$srcs \"$APPDIR/$f\""; done
    run_step app-dir "" "mkdir -p \"$CLONE/build\" && cp$srcs \"$CLONE/build/\""; }
  [ -z "$PROBE" ] || run_step probe-app "" "mkdir -p \"$CLONE/build\" && cp \"$PROBE/testapp-probe.3dsx\" \"$PROBE/testapp-probe.elf\" \"$CLONE/build/\""
  if [ -n "$P16" ]; then
    P16_SRC=""
    for name in $P16_FILES; do P16_SRC="$P16_SRC \"$P16/$name\""; done
    run_step p16-apps "" "mkdir -p \"$CLONE/build\" && cp$P16_SRC \"$CLONE/build/\""
  fi
  run_step pytest-install "" "cd \"$CLONE\" && $CENV $VENVPIP install pytest numpy \"capstone>=5\""
  [ -z "$TESTS" ] || note "--tests: only the named files, no re-run: $PYTEST"
  run_step pytest "" "cd \"$CLONE\" && $PYSTEP"
  if [ "$WIN" -eq 1 ] || [ -n "$TESTS" ]; then
    # every skip must be on the system's list (plan section 6); skips_check.py is part of the tree, never stubbed here
    LIST=mac; [ "$WIN" -eq 0 ] || LIST=w7
    MUST=""; for file in $TESTS; do MUST="$MUST --must-run ${file#tests/python/}"; done
    run_step skips "" "cd \"$CLONE\" && [ -f tools/skips_check.py ] && $CENV $VENVPY -I tools/skips_check.py \"$OUT/junit.xml\" --list $LIST$MUST"
  fi
fi

if [ "$DRY" -eq 1 ]; then echo "dry run: nothing was cloned or downloaded"; exit 0; fi
echo "clone ok: $(( $(date +%s) - START )) s wall; $(du -sh "$CLONE/dl" 2>/dev/null | cut -f1) in dl/" | tee -a "$LOG"
