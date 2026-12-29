#!/bin/sh
# linux_released.sh <step> <wheel> <dir>: one step of the released-files check (.github/workflows/linux-released.yml), in
# <dir>, with the installed package and nothing of the checkout.
#   install  a venv with the wheel, then `fetch --testapp`
#   noloader doctor must fail and name the loader's package (run it before any Vulkan package is there)
#   picture  doctor, then one picture of the test app at frame 120 into <dir>/pics (needs lavapipe)
set -eu
[ $# -eq 3 ] || { echo "usage: $0 install|noloader|picture <wheel> <dir>" >&2; exit 2; }
STEP=$1; WHEEL=$2; DIR=$3
die() { echo "linux_released: $*" >&2; exit 1; }
case "$WHEEL" in /*) ;; *) WHEEL="$PWD/$WHEEL" ;; esac
mkdir -p "$DIR"
cd "$DIR"
PY="$DIR/venv/bin/python"

case "$STEP" in
  install)
    python3 -m venv venv
    "$PY" -m pip install -q "$WHEEL"
    "$PY" -I -m libazahar fetch --testapp
    ;;
  noloader)
    code=0
    "$PY" -I -m libazahar doctor > noloader.log 2>&1 || code=$?
    cat noloader.log
    [ "$code" -ne 0 ] || die "doctor passed without the Vulkan loader: this image has it, so the planted fault proves nothing"
    grep -q 'vulkan loader: cannot load libvulkan.so.1' noloader.log || die "doctor does not name libvulkan.so.1"
    grep -q 'apt install libvulkan1' noloader.log || die "doctor does not name the Debian/Ubuntu package"
    grep -q 'dnf install vulkan-loader' noloader.log || die "doctor does not name the Fedora package"
    echo "linux_released: the missing loader is named"
    ;;
  picture)
    set -- /usr/share/vulkan/icd.d/lvp_icd*.json
    [ $# -eq 1 ] && [ -f "$1" ] || die "want exactly one lvp_icd*.json, found: $*"
    VK_DRIVER_FILES=$1; XDG_RUNTIME_DIR=/tmp
    export VK_DRIVER_FILES XDG_RUNTIME_DIR
    code=0
    "$PY" -I -m libazahar doctor > doctor.log 2>&1 || code=$?
    cat doctor.log
    [ "$code" -eq 0 ] || die "doctor failed (exit $code)"
    grep -Eiq '^[[:space:]]*vulkan: .*(lavapipe|llvmpipe)' doctor.log || die "the Vulkan device line does not name lavapipe"
    grep -q '^boot: 60 frames' doctor.log || die "doctor did not boot the test app"
    APP=$("$PY" -I -c 'from libazahar import _paths; print(_paths.fetched_dir() / "testapp.3dsx")')
    "$PY" -I -m libazahar run "$APP" --frames 120 --shot 120 --fixed-ids --workdir "$DIR/work" > run.log 2>&1 || { cat run.log; die "run failed"; }
    cat run.log
    line=$(sed -n 's/^shot 120: //p' run.log)
    [ -n "$line" ] || die "run printed no shot line"
    top=${line%% *}; bottom=${line#* }
    mkdir -p pics
    cp "$top" pics/top.png
    cp "$bottom" pics/bottom.png
    ;;
  *) die "unknown step $STEP" ;;
esac
