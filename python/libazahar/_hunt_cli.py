"""``python -m libazahar hunt``: random play from the states of a library (docs/USING.md). Standard library only."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from . import _cli
from .errors import ArgumentError, LibAzaharError, StateError
from .library import StateLibrary

__all__ = ["add_parser", "command_hunt"]


def add_parser(sub: Any) -> None:
    """Add ``hunt`` to ``sub`` (the subparsers action of ``_cli.build_parser``)."""
    from ._library_cli import _VerbParser
    text = "play an app at random from its saved states and report what breaks"
    parser = sub.add_parser("hunt", help=text, description=text)
    parser.__class__ = _VerbParser          # state names may stand behind an option, also before Python 3.12
    parser.add_argument("file", metavar="LIB.ini", help="a state library; its states are the start places")
    parser.add_argument("names", nargs="*", metavar="STATE", help="start only from these states")
    parser.add_argument("--sessions", type=int, default=24, metavar="N", help="random sessions (default 24)")
    parser.add_argument("--frames", type=int, default=3600, metavar="N", help="frames of a session (default 3600)")
    parser.add_argument("--seed", type=int, default=1, metavar="S", help="session i uses seed S+i (default 1)")
    parser.add_argument("--copies", type=int, default=2, metavar="N",
                        help="emulators at once, within the machine's slots (default 2)")
    parser.add_argument("--keys", metavar="A,B,...",
                        help="press only these buttons (default: all but HOME; on the Old 3DS also not ZL and ZR)")
    parser.add_argument("--model", choices=("old", "new", "both"),
                        help="the console, Old or New 3DS; both plays the same moves on each, New first")
    parser.add_argument("--no-touch", action="store_true", help="no taps and no drags")
    parser.add_argument("--map", action="store_true",
                        help="also write map.png, map.md and map.ini: the screens met, and the way to each")
    parser.add_argument("--elf", metavar="FILE", help="symbols (default: the .elf beside the app, when there is one)")
    parser.add_argument("--out", metavar="DIR", help="for the report and the findings (default: LIB-hunt beside LIB)")
    parser.add_argument("--replay", metavar="FOLDER", help="play one finding's folder once: exit 1 while it fails")
    parser.set_defaults(json=False)


def _keys(args: argparse.Namespace, old: bool) -> tuple:
    """The buttons of the hunt: ``--keys``, else all; a real Old 3DS has no ZL and ZR."""
    from . import hunt
    if args.keys is not None:
        return tuple(k for k in args.keys.upper().split(",") if k)
    return tuple(k for k in hunt.KEY_WEIGHTS if not (old and k in ("ZL", "ZR")))


def _run(args: argparse.Namespace, lib: StateLibrary, keys: tuple, say: Any) -> tuple:
    from . import hunt
    return hunt.hunt(lib, args.file, args.names, sessions=args.sessions, frames=args.frames, seed=args.seed,
                     copies=args.copies, keys=keys, touch=not args.no_touch, elf=args.elf, out=args.out, say=say,
                     map_screens=args.map)


def _both(args: argparse.Namespace, say: Any) -> int:
    """The same hunt on a New and then an Old 3DS; 1 when either found something or Old's states cannot be made."""
    from . import hunt
    new, old = StateLibrary(args.file, model="new"), StateLibrary(args.file, model="old")
    for is_old in (False, True):            # both folders before the first session
        folder = hunt._out_folder(Path(args.file), args.out, old=is_old)
        if args.map:
            hunt._no_map(folder)
    keys = _keys(args, old=True)            # equal lists for both
    say("hunting twice: on a New 3DS, then on an Old 3DS")
    new_count, new_folder = _run(args, new, keys, say)
    closing = [f"New 3DS: {new_count} finding(s); report: {new_folder / 'report.md'}"]
    failed = bool(new_count)
    try:
        for name in args.names or [row.name for row in old.status()]:
            old.path(name, make=True)
    except StateError as exc:
        closing.append(f"Old 3DS: not hunted: {exc}")
        failed = True
    else:
        old_count, old_folder = _run(args, old, keys, say)
        closing.append(f"Old 3DS: {old_count} finding(s); report: {old_folder / 'report.md'}. {hunt.OLD_SPEED}")
        failed = failed or bool(old_count)
    for line in closing:
        say(line)
    return _cli.EXIT_FAILED if failed else _cli.EXIT_OK


def command_hunt(args: argparse.Namespace) -> int:
    """Run ``hunt``; returns 0 (nothing found), 1 (findings) or the CLI's codes of an error."""
    from . import hunt
    say = lambda text: print(text, flush=True)                  # noqa: E731
    try:
        if args.replay is not None:
            if args.names:
                raise ArgumentError("--replay takes its state from the finding: name none")
            if args.model is not None:
                raise ArgumentError("--replay takes its console from the finding: give no --model")
            if args.map:
                raise ArgumentError("--replay plays one finding: give no --map")
            head, _ = hunt.read_finding(args.replay)
            lib = StateLibrary(args.file, model=head.get("model", "new"))       # no line: a New 3DS finding
            failing = hunt.replay(lib, args.replay, elf=args.elf, say=say)
            return _cli.EXIT_FAILED if failing else _cli.EXIT_OK
        if args.model == "both":
            return _both(args, say)
        lib = StateLibrary(args.file, model=args.model)
        count, _ = _run(args, lib, _keys(args, lib.model == "old"), say)
        return _cli.EXIT_FAILED if count else _cli.EXIT_OK
    except (LibAzaharError, OSError) as exc:
        return _cli._report_failure(args, exc, None)
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
