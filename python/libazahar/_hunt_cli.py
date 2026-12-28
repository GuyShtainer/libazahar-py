"""``python -m libazahar hunt``: random play from the states of a library (docs/USING.md). Standard library only."""
from __future__ import annotations

import argparse
import sys
from typing import Any

from . import _cli
from .errors import ArgumentError, LibAzaharError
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
    parser.add_argument("--keys", metavar="A,B,...", help="press only these buttons (default: all but HOME)")
    parser.add_argument("--no-touch", action="store_true", help="no taps and no drags")
    parser.add_argument("--elf", metavar="FILE", help="symbols (default: the .elf beside the app, when there is one)")
    parser.add_argument("--out", metavar="DIR", help="for the report and the findings (default: LIB-hunt beside LIB)")
    parser.add_argument("--replay", metavar="FOLDER", help="play one finding's folder once: exit 1 while it fails")
    parser.set_defaults(json=False)


def command_hunt(args: argparse.Namespace) -> int:
    """Run ``hunt``; returns 0 (nothing found), 1 (findings) or the CLI's codes of an error."""
    from . import hunt
    say = lambda text: print(text, flush=True)                  # noqa: E731
    try:
        lib = StateLibrary(args.file)
        if args.replay is not None:
            if args.names:
                raise ArgumentError("--replay takes its state from the finding: name none")
            failing = hunt.replay(lib, args.replay, elf=args.elf, say=say)
            return _cli.EXIT_FAILED if failing else _cli.EXIT_OK
        keys = tuple(hunt.KEY_WEIGHTS) if args.keys is None else tuple(
            k for k in args.keys.upper().split(",") if k)
        count, folder = hunt.hunt(lib, args.file, args.names, sessions=args.sessions, frames=args.frames,
                                  seed=args.seed, copies=args.copies, keys=keys, touch=not args.no_touch,
                                  elf=args.elf, out=args.out, say=say)
        say(f"{count} finding(s); report: {folder / 'report.md'}")
        return _cli.EXIT_FAILED if count else _cli.EXIT_OK
    except (LibAzaharError, OSError) as exc:
        return _cli._report_failure(args, exc, None)
    except KeyboardInterrupt:
        print("interrupted: the report holds what was finished", file=sys.stderr)
        return 130
