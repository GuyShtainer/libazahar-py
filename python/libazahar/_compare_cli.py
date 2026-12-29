"""``python -m libazahar compare``: the same places in an older and a newer build, side by side (docs/USING.md).

It gives no verdict: it lists what to look at. Gate G2 of the verdict missed (docs/research/hunt-trial.md)."""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import _cli, _compare, _speed
from ._scene import LOOK_EVERY, Build, look_frames
from ._screens import CELLS as _CELLS
from .errors import ArgumentError, LibAzaharError, StateError
from .images import _screen_rows, _write_png_rows, _write_screens_png
from .library import _SUMS, StateLibrary

__all__ = ["add_parser", "command_compare"]

TITLE = "# Look at these"
_GAP = 8                            # pixels between the two sides of side.png
Screens = Tuple[bytes, bytes]


@dataclass
class _Piece:
    """One place and one thing played there."""
    place: str
    steps: str                      # "" plays no input
    frames: int
    until: Optional[Tuple[str, str]]
    name: str                       # of its folder
    cells: Tuple[int, ...] = ()
    at: int = 0                     # the frame of the pictures
    first: Optional[int] = None
    new: Any = None                 # (scene, numbers, noise, pictures)
    old: Any = None
    blind: int = 0                  # looks where no cell could be compared
    moving: int = 0                 # the most cells left out at one look because they move
    looks: int = 0


@dataclass
class _Run:
    pieces: List[_Piece]
    problems: List[str] = field(default_factory=list)       # places that could not be compared, with the reason
    shifts: Dict[str, int] = field(default_factory=dict)


def add_parser(sub: Any) -> None:
    """Add ``compare`` to ``sub`` (the subparsers action of ``_cli.build_parser``)."""
    from ._library_cli import _VerbParser
    text = "show the same saved places in an older and a newer build side by side, to look at"
    parser = sub.add_parser("compare", help=text, description=text)
    parser.__class__ = _VerbParser
    parser.add_argument("file", metavar="LIB.ini", help="a state library; its states are the places")
    parser.add_argument("names", nargs="*", metavar="STATE", help="only these places")
    parser.add_argument("--old", required=True, metavar="APP", help="the older build")
    parser.add_argument("--new", metavar="APP", help="the newer build (default: the library's app)")
    parser.add_argument("--frames", type=_cli._positive_int, default=300, metavar="N",
                        help="frames played at each place (default 300)")
    parser.add_argument("--steps", action="append", default=[], metavar="FILE",
                        help="your input, played from each place (may be given more than once; default: no input)")
    parser.add_argument("--max-places", type=_cli._positive_int, default=20, metavar="N",
                        help="places taken, the first ones (default 20)")
    parser.add_argument("--out", metavar="DIR", help="for the report (default: LIB-compare beside LIB, then -2, -3)")
    parser.add_argument("--model", choices=("old", "new"), help="the console, Old or New 3DS, for both builds")
    parser.set_defaults(json=False)


def command_compare(args: argparse.Namespace) -> int:
    """Run ``compare``; returns 0 when it ran, else the CLI's codes of an error."""
    say = lambda text: print(text, flush=True)                  # noqa: E731
    try:
        _compare_of(args, say)
        return _cli.EXIT_OK
    except (LibAzaharError, OSError) as exc:
        return _cli._report_failure(args, exc, None)
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


def _inputs(args: argparse.Namespace) -> List[Tuple[str, str, int, Optional[Tuple[str, str]]]]:
    """``(label, steps, frames, until)`` of everything played at a place."""
    if not args.steps:
        return [("", "", args.frames, None)]
    labels = [Path(path).stem for path in args.steps]
    if len({label.casefold() for label in labels}) < len(labels):       # a piece's folder is named after its file
        raise ArgumentError(f"two --steps files have one name ({', '.join(labels)}): give them different names")
    return [(label, *_speed.read_steps(Path(path), args.frames)) for label, path in zip(labels, args.steps)]


_OURS = ("report.md", "places", "old", "new")       # what compare writes into --out


def _out_folder(args: argparse.Namespace) -> Path:
    """``--out``, which must hold nothing a run would write over; by default the first free ``LIB-compare[-N]``.
    Nothing is made or removed here."""
    if args.out:
        out = Path(args.out)
        there = [name for name in _OURS if (out / name).exists()]
        if there:
            raise ArgumentError(f"{out} already holds {', '.join(there)}: name another folder")
        return out
    file = Path(args.file)
    base = file.parent / f"{file.stem}-compare"
    out, number = base, 1
    while out.exists():
        number += 1
        out = base.with_name(f"{base.name}-{number}")
    return out


def _compare_of(args: argparse.Namespace, say: Any) -> None:
    inputs = _inputs(args)          # every argument is read before anything is written
    out = _out_folder(args)
    old = StateLibrary(args.file, app=args.old, folder=out / "old", model=args.model)
    new = StateLibrary(args.file, app=args.new, folder=out / "new", model=args.model)
    every = list(args.names) or [row.name for row in old.status()]
    places, left = every[:args.max_places], every[args.max_places:]
    for app in (old.app, new.app):
        if not app.is_file():
            raise ArgumentError(f"no app {app}")
    out.mkdir(parents=True, exist_ok=True)
    total = len(places) * sum(frames for _, _, frames, _ in inputs)
    say(f"{len(places)} place(s), {len(inputs)} piece(s) each: {total} frames compared")
    if left:
        say(f"left out (--max-places {args.max_places}): {', '.join(left)}")
    run = _Run([])
    for side, lib in (("older", old), ("newer", new)):
        for name, why in _speed.make_states(lib, places, say).items():
            run.problems.append(f"{name}: could not be made in the {side} build: {why}")
            places = [place for place in places if place != name]
    for place in places:
        for label, steps, frames, until in inputs:
            run.pieces.append(_Piece(place, steps, frames, until, f"{place}+{label}" if label else place))
    _play(run, places, old, new, out, say)
    _report(run, old, new, left, out)
    say(f"report: {out / 'report.md'}")
    if not any(piece.old and piece.new for piece in run.pieces):
        raise StateError(f"nothing could be compared; see {out / 'report.md'}")


def _start(build: Build, place: str) -> Tuple[Any, Screens]:
    """The start check's play: no input, every frame kept, and the last picture."""
    seen: Dict[int, Screens] = {}
    n = _compare.START_FRAMES
    scene = build.play(place, frames=n, look_every=n, window=n, count=False, pictures=(n,),
                       on_picture=lambda frame, top, bottom: seen.update({frame: (top, bottom)}))
    if scene.ended:
        raise StateError(f"the app stopped ({scene.ended})")
    return scene.looks[0], seen[n]


def _side(folder: Path, old: Screens, new: Screens) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    _write_screens_png(folder / "old.png", *old)
    _write_screens_png(folder / "new.png", *new)
    gap = b"\xff\x00\xff\xff" * _GAP
    rows = [a + gap + b for a, b in zip(_screen_rows(*old), _screen_rows(*new))]
    _write_png_rows(folder / "side.png", 800 + _GAP, rows)


def _measure(build: Build, piece: _Piece, wait: int) -> Tuple[Any, Any, Any, Dict[int, Screens]]:
    seen: Dict[int, Screens] = {}
    # the pictures the rule compares: MIDDLE frames before each look
    wanted = tuple(max(frame - _compare.MIDDLE, 1) for frame in look_frames(piece.frames, LOOK_EVERY))
    scene, found, noise = _speed.measure(
        build, piece.place, piece.steps, piece.frames, wait=wait, until=piece.until, look_every=LOOK_EVERY,
        window=LOOK_EVERY, pictures=wanted,
        on_picture=lambda frame, top, bottom: seen.update({frame: (top, bottom)}))
    return scene, found, noise, seen


def _play(run: _Run, places: Sequence[str], old: StateLibrary, new: StateLibrary, out: Path, say: Any) -> None:
    """One emulator at a time: the older build's starts, then the newer build, then the older one's pieces."""
    work = Path(tempfile.mkdtemp(prefix="work-", dir=out))      # only this is removed, never a folder found here
    try:
        starts: Dict[str, Tuple[Any, Screens]] = {}
        with Build(old, work / "old") as build:
            for place in places:
                try:
                    starts[place] = _start(build, place)
                except LibAzaharError as exc:
                    run.problems.append(f"{place}: the older build could not be played: {exc}".splitlines()[0])
        with Build(new, work / "new") as build:
            for place in places:
                if place not in starts:
                    continue
                try:
                    look, screens = _start(build, place)
                    shift = _compare.start_shift(starts[place][0], look)
                    if shift is None:
                        _side(out / "places" / place, starts[place][1], screens)
                        run.problems.append(f"{place}: no start fit: the two builds' states do not show the same start, so "
                                            f"nothing was played (places/{place}/side.png)")
                        continue
                    run.shifts[place] = shift
                    for piece in (p for p in run.pieces if p.place == place):
                        say(f"{piece.name}: the newer build")
                        piece.new = _measure(build, piece, max(shift, 0))
                except LibAzaharError as exc:
                    run.problems.append(f"{place}: the newer build could not be played: {exc}".splitlines()[0])
        with Build(old, work / "old") as build:
            for piece in run.pieces:
                if not piece.new:
                    continue
                say(f"{piece.name}: the older build")
                try:
                    piece.old = _measure(build, piece, max(-run.shifts[piece.place], 0))
                    _look(run, piece, out)
                except LibAzaharError as exc:
                    piece.old = None
                    run.problems.append(f"{piece.name}: the older build could not be played: {exc}".splitlines()[0])
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _look(run: _Run, piece: _Piece, out: Path) -> None:
    """Compare a piece's two plays and write its pictures."""
    old_scene, new_scene = piece.old[0], piece.new[0]
    for side, scene in (("older", old_scene), ("newer", new_scene)):
        if scene.ended:
            run.problems.append(f"{piece.name}: the app stopped in the {side} build ({scene.ended})")
    index, piece.cells = _compare.most(old_scene, new_scene)
    pairs = list(zip(old_scene.looks, new_scene.looks))
    moving = [_compare.moving_cells(a, b) for a, b in pairs]
    piece.looks, piece.blind, piece.moving = len(pairs), moving.count(_CELLS), max(moving, default=0)
    if index < 0:                   # the app stopped before the first look
        piece.old = None
        return
    look = old_scene.looks[index]
    piece.at = max(look.frame - _compare.MIDDLE, 1)
    piece.first = next((frame for a, b in zip(old_scene.looks, new_scene.looks)
                        for frame in (_compare.first_frame(a, b),) if frame is not None), None)
    folder = out / "places" / piece.name
    _side(folder, piece.old[3][piece.at], piece.new[3][piece.at])
    shift = run.shifts[piece.place]
    (folder / "steps.txt").write_text(
        f"place: {piece.place}\nsteps: {piece.steps or '(no input)'}\nframes: {piece.frames}\n"
        f"picture at frame: {piece.at}\nframes waited first: older {max(-shift, 0)}, newer {max(shift, 0)}\n",
        encoding="utf-8")
    # the report needs the numbers only: the cells and pictures of every frame would add up over the pieces
    piece.old, piece.new = (None, *piece.old[1:3], {}), (None, *piece.new[1:3], {})


def _report(run: _Run, old: StateLibrary, new: StateLibrary, left: Sequence[str], out: Path) -> None:
    played = [piece for piece in run.pieces if piece.old and piece.new]
    ordered = sorted(played, key=lambda p: (-len(p.cells), not (p.blind and p.blind == p.looks), p.name))
    console = "New 3DS" if old.model == "new" else "Old 3DS"
    lines = [
        TITLE, "",
        f"Older build: `{old.app}` (sha256 {_SUMS.sha(old.app)[:12]})  ",
        f"Newer build: `{new.app}` (sha256 {_SUMS.sha(new.app)[:12]})  ",
        f"Console: {console}, both builds on this machine.", "",
        f"Played: {len(played)} piece(s), {sum(piece.frames for piece in played)} frames in each build. Only these "
        "places were looked at, at every hundredth frame and the last, on the top screen's left eye and the bottom "
        "screen. This is a list to look at, not a verdict: a difference can come from the build or from state the "
        "replay did not carry over, and what was not played was not looked at.", "",
        f"Work numbers: {_speed.SENTENCE}", ""]
    if left:
        lines += [f"Left out by --max-places: {', '.join(left)}.", ""]
    if run.problems:
        lines += ["## Not compared", ""] + [f"- {problem}" for problem in run.problems] + [""]
    for number, piece in enumerate(ordered, 1):
        _, found, noise, _ = piece.new
        _, before, old_noise, _ = piece.old
        where = f" ({_compare.where(piece.cells)}), first at frame {piece.first}" if piece.cells else " at the looks"
        keys = _speed.more(before, found, old_noise, noise)
        what = f"{len(piece.cells)} cells differ{where}"
        if not piece.cells and piece.blind:
            what = "nothing holds still here, look at the pictures" if piece.blind == piece.looks \
                else f"{what} (at {piece.blind} of {piece.looks} looks nothing held still)"
        elif piece.moving:
            what = f"{what} (up to {piece.moving} of {_CELLS} cells move and were not compared)"
        lines += [f"## {number}. {piece.name}: {what}", "",
                  f"Older | newer, frame {piece.at}:", "", f"![{piece.name}](places/{piece.name}/side.png)", "",
                  f"Work, older -> newer: {_speed.line(found, before)}", ""]
        if keys:
            lines += [f"More in the newer build: {_speed.names_of(keys)}.", ""]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
