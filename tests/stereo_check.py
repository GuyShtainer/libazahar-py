#!/usr/bin/env python3
"""Eye colours and corner markers of a top-screen PNG from the test app's stereo hook (laz-1200).

Left eye: background 0x202020; right eye: background 0x203060 (testapp/source/draw2d.h LAZ_BG_RGB and
LAZ_BG_RIGHT_RGB). In the 2D scene both eyes carry the four top markers; the 3D scene's right eye is only cleared.
    python3 -I tests/stereo_check.py left|right <png> [--no-markers]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_testapp  # noqa: E402

BG = {"left": (0x20, 0x20, 0x20), "right": (0x20, 0x30, 0x60)}
SIZE = 8  # marker side in pixels
# Background probes clear of the markers and of the frame counter (x 184..215, y 118..).
BG_PROBES = [(100, 60), (300, 60), (100, 180), (300, 180), (200, 20), (200, 220)]


def check_eye(image: tuple[int, int, bytes], eye: str, markers: bool = True) -> list[str]:
    """Problems with a 400x240 top-screen image as the given eye's ('left' or 'right'); [] when it is right."""
    if eye not in BG:
        raise ValueError(f"eye must be 'left' or 'right', not {eye!r}")
    width, height, _ = image
    if (width, height) != (400, 240):
        return [f"{eye}: image is {width}x{height}, expected 400x240"]
    scr = check_testapp.Screen(image, 0, 0, 400, 240)
    errors = []
    for x, y in BG_PROBES:
        if scr.px(x, y) != BG[eye]:
            errors.append(f"{eye}: background at ({x},{y}) is {scr.px(x, y)}, expected {BG[eye]}")
    if markers:
        for mx, my, col in check_testapp.TOP:
            corners = [(mx, my), (mx + SIZE - 1, my), (mx, my + SIZE - 1), (mx + SIZE - 1, my + SIZE - 1)]
            bad = [(p, scr.px(*p)) for p in corners if scr.px(*p) != col]
            if bad:
                errors.append(f"{eye}: marker {col} at ({mx},{my}): corner {bad[0][0]} is {bad[0][1]}")
    return errors


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2 or args[0] not in BG:
        print(__doc__)
        return 2
    problems = check_eye(check_testapp.read_png_rgba(args[1]), args[0],
                         markers="--no-markers" not in argv)
    for line in problems:
        print(line)
    print(f"stereo_check {args[0]}: {'FAIL' if problems else 'ok'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
