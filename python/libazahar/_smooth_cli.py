"""``python -m libazahar smooth``: how even the steps of a recording's motion are (docs/plans/phase-61.md 5.4)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Tuple

from . import _cli, _smooth
from .errors import ArgumentError, LibAzaharError

__all__ = ["add_parser", "command_smooth", "SENTENCE"]

SENTENCE = ("It judges the pictures the emulator made: how even the steps are. "
            "It does not say that a console draws them in time.")


def _rectangle(text: str) -> Tuple[int, ...]:
    try:
        parts = tuple(int(part) for part in text.split(","))
    except ValueError:
        parts = ()
    if len(parts) != 4:
        raise argparse.ArgumentTypeError(f"expected X,Y,W,H in whole numbers, got {text!r}")
    return parts


def add_parser(sub: Any) -> None:
    """Add ``smooth`` to ``sub`` (the subparsers action of ``_cli.build_parser``)."""
    parser = sub.add_parser("smooth", help="how even the steps of the motion in a recording are",
                            description=f"{SENTENCE}\n\nReads an animated PNG that record() wrote.",
                            formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", metavar="FILE.png", help="a recording; of a film of both screens the upper one is used")
    parser.add_argument("--box", required=True, type=_rectangle, metavar="X,Y,W,H",
                        help="the part of the top screen that scrolls (leave a still status bar out)")
    parser.add_argument("--small", type=_rectangle, metavar="X,Y,W,H",
                        help="a small thing inside, such as the character: its own shift, left out of the box")
    parser.add_argument("--max-shift", type=int, default=_smooth.MAX_SHIFT, metavar="N",
                        help=f"how far a step is searched, pixels, 1..{_smooth.MAX_MAX_SHIFT} (default %(default)s)")
    parser.add_argument("--limit", type=float, metavar="L",
                        help="judge: the largest jump allowed, pixels a frame; exit 1 on fail or cannot tell")
    parser.add_argument("--holds", type=int, metavar="N",
                        help="with --limit: the longest and shortest hold of a stretch may differ by N frames")
    parser.add_argument("--json", action="store_true", help="print one JSON object with every row")


def command_smooth(args: argparse.Namespace) -> int:
    """Run ``smooth``; returns 0, 1 (``--limit`` given and the answer is not pass) or the CLI's codes of an error."""
    try:
        return _smooth_of(args)
    except (LibAzaharError, OSError) as exc:
        return _cli._report_failure(args, exc, None)
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


def _smooth_of(args: argparse.Namespace) -> int:
    if args.limit is None:
        if args.holds is not None:
            raise ArgumentError("--holds needs --limit")
    else:
        _smooth.Result(()).check(args.limit, args.holds)        # bad numbers are refused before the file is read
    result = _smooth.analyse_file(Path(args.file), args.box, args.small, args.max_shift)
    unseen = None
    if result.every is None:
        unseen = "the file does not say how many frames one picture stands for: shorter holds may not be seen"
    elif result.every > 1:
        unseen = f"recorded with every={result.every}: holds shorter than {result.every} frames cannot be seen"
    check = None if args.limit is None else result.check(args.limit, args.holds)
    if args.json:
        body = {"ok": check is None or check.answer == "pass", **result.to_dict(), "note": unseen}
        if check is not None:
            body["check"] = {"answer": check.answer, "reasons": list(check.reasons)}
        print(json.dumps(body))
    else:
        jump = "none told" if result.jump is None else f"{result.jump:.2f} px/frame at frame {result.jump_frame}"
        print(f"rows: {len(result.rows)}")
        print(f"jump: {jump}")
        print("mean: none told" if result.mean is None else f"mean: {result.mean:.2f} px/frame")
        print("holds: " + (", ".join(f"{held} frame(s) x{count}" for held, count in result.holds.items()) or "none"))
        print("untold: " + (", ".join(f"{why} {count}" for why, count in result.untold.items()) or "none"))
        if unseen:
            print(f"note: {unseen}")
        if check is not None:
            print(f"check: {check}")
    return _cli.EXIT_OK if check is None or check.answer == "pass" else _cli.EXIT_FAILED
