"""``python -m libazahar stick``: a console's input recording becomes a path file or an input script
(docs/plans/phase-61.md 4.4 and 5.3). Only the Circle Pad is taken over.

The recording (little endian): ``MCPT``, u32 version 1, u32 frames, u32 CRC-32 of the frame bytes; then 16 bytes a
frame: u32 held keys, u16 touch x, u16 touch y, i16 Circle Pad x, i16 Circle Pad y, u32 zero. One entry per input scan
of the app. Nothing is written when the recording is faulty.
"""
from __future__ import annotations

import argparse
import struct
import sys
import zlib
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from . import _cli
from ._stick import MAX_ROWS
from ._thumb import CIRCLE_MAX, circle_value
from .errors import ArgumentError, LibAzaharError

__all__ = ["read_recording", "path_text", "inputs_text", "main"]

MAGIC = b"MCPT"
MAX_FRAMES = 36_000             # of a recording
_HEADER = struct.Struct("<4sIII")
_FRAME = struct.Struct("<IHHhhI")
_NOTE = ("# From a console's input recording (Circle Pad only). Play it with exact inputs and without a Thumb:\n"
         "# it already holds a real pad's faults.\n")


def read_recording(file: Path) -> Tuple[List[Tuple[int, int]], int]:
    """The Circle Pad (x, y) of every entry of a recording, in console units kept within 154, and how many values were
    beyond that. ArgumentError names the file and the fault."""
    try:
        with open(file, "rb") as handle:
            data = handle.read(_HEADER.size + MAX_FRAMES * _FRAME.size + 1)
    except OSError as exc:
        raise ArgumentError(f"cannot read the recording {file}: {exc.strerror or exc}") from exc
    where = f"recording {file}:"
    if len(data) < _HEADER.size:
        raise ArgumentError(f"{where} {len(data)} bytes are too short for the {_HEADER.size} byte header")
    magic, version, frames, crc = _HEADER.unpack_from(data)
    if magic != MAGIC:
        raise ArgumentError(f"{where} wrong magic {magic!r}, a recording starts with {MAGIC!r}")
    if version != 1:
        raise ArgumentError(f"{where} version {version} is not known, only version 1")
    if not 1 <= frames <= MAX_FRAMES:
        raise ArgumentError(f"{where} the header says {frames} frames, a recording has 1..{MAX_FRAMES}")
    body = data[_HEADER.size:]
    if len(body) != frames * _FRAME.size:
        raise ArgumentError(f"{where} wrong length: {frames} frames need {frames * _FRAME.size} bytes after the header, "
                            f"the file has {'more' if len(body) > frames * _FRAME.size else len(body)}")
    if zlib.crc32(body) != crc:
        raise ArgumentError(f"{where} the CRC-32 of the frames does not match the header: the file is damaged")
    values: List[Tuple[int, int]] = []
    clipped = 0
    for entry in _FRAME.iter_unpack(body):
        pair = entry[3:5]
        kept = tuple(max(-CIRCLE_MAX, min(CIRCLE_MAX, value)) for value in pair)
        clipped += sum(value != other for value, other in zip(pair, kept))
        values.append(kept)
    return values, clipped


def path_text(units: Sequence[Tuple[int, int]], every: int = 1) -> str:
    """A path file: one ``CX CY`` line per screen frame, each entry ``every`` times. ArgumentError over 36,000 lines."""
    if len(units) * every > MAX_ROWS:
        raise ArgumentError(f"{len(units)} entries with --every {every} are {len(units) * every} frames, "
                            f"a path file holds at most {MAX_ROWS}; use --to inputs")
    lines = []
    for x, y in units:
        lines += [f"{circle_value(x)} {circle_value(y)}"] * every
    return _NOTE + "\n".join(lines) + "\n"


def inputs_text(units: Sequence[Tuple[int, int]], every: int = 1) -> str:
    """An input script (USING section 4a): ``frame 0 0 0 0 circle_x circle_y`` on each frame where the pad changes,
    from frame 1, and the return to the middle on the frame after the last one."""
    lines = []
    last = None
    for index, (x, y) in enumerate(list(units) + [(0, 0)]):
        if (x, y) != last:
            lines.append(f"{1 + index * every} 0 0 0 0 {circle_value(x)} {circle_value(y)}")
            last = (x, y)
    return _NOTE + f"# {len(units) * every} frames; run at least one more.\n" + "\n".join(lines) + "\n"


def _every(text: str) -> int:
    try:
        number = int(text)
    except ValueError:
        number = 0
    if not 1 <= number <= MAX_ROWS:
        raise argparse.ArgumentTypeError(f"expected a whole number in 1..{MAX_ROWS}, got {text!r}")
    return number


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m libazahar stick",
        description="Turn a console's input recording into a path file or an input script (Circle Pad only).")
    parser.add_argument("file", metavar="REC", help="the recording")
    parser.add_argument("--out", required=True, metavar="FILE", help="the file to write")
    parser.add_argument("--every", type=_every, default=1, metavar="N",
                        help="screen frames one entry stands for: 2 for an app that reads the pad every other frame "
                             "(default %(default)s)")
    parser.add_argument("--to", choices=("path", "inputs"), default="path",
                        help="a path file for 'path @FILE', or a script for 'run --inputs' (default %(default)s)")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run ``stick`` with the words after it; returns the exit code (argparse exits by itself on wrong words)."""
    args = _parser().parse_args(argv)
    args.json = False
    try:
        rec, out = Path(args.file), Path(args.out)
        units, clipped = read_recording(rec)
        if out.exists() and out.samefile(rec):
            raise ArgumentError(f"--out {out} is the recording itself")
        make = path_text if args.to == "path" else inputs_text
        out.write_text(make(units, args.every), encoding="utf-8", newline="\n")
    except (LibAzaharError, OSError) as exc:
        return _cli._report_failure(args, exc, None)
    print(f"{out}: {len(units) * args.every} frames from {len(units)} entries")
    print(f"values beyond {CIRCLE_MAX} set to {CIRCLE_MAX}: {clipped}")
    return _cli.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
