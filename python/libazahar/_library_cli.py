"""``python -m libazahar states``: list, make and path of a state library (docs/USING.md). Standard library only."""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from typing import Any

from . import _cli
from .errors import LibAzaharError, StateError
from .library import MadeState, StateLibrary

__all__ = ["add_parser", "command_states"]


class _VerbParser(argparse.ArgumentParser):
    """Takes state names behind an option too (``make FILE --app APP NAME``), which argparse before Python 3.12
    refuses: it settles ``[NAME ...]`` as empty right after FILE."""

    def parse_known_args(self, args: Any = None, namespace: Any = None) -> Any:
        space, rest = super().parse_known_args(args, namespace)
        if hasattr(space, "names"):
            space.names = [*(space.names or []), *(word for word in rest if not word.startswith("-"))]
            rest = [word for word in rest if word.startswith("-")]
        return space, rest


def add_parser(sub: Any) -> None:
    """Add the ``states`` subparser tree to ``sub`` (the subparsers action of ``_cli.build_parser``)."""
    states = sub.add_parser("states", help="a library of saved states: what is old, and make it again",
                            description="The states of one INI file (docs/USING.md).")
    verbs = states.add_subparsers(dest="verb", required=True, metavar="{list,make,path}", parser_class=_VerbParser)

    def verb(name: str, help_text: str, json_flag: bool = True) -> argparse.ArgumentParser:
        p = verbs.add_parser(name, help=help_text, description=help_text)
        p.add_argument("file", metavar="FILE", help="the INI file of the library")
        p.add_argument("--app", metavar="APP", help="the app file (wins over app = in FILE)")
        p.add_argument("--folder", metavar="DIR", help="where the states are kept (wins over folder = in FILE)")
        p.add_argument("--model", choices=("old", "new"), help="the console, Old or New 3DS (wins over model = in FILE)")
        p.add_argument("--speedup", action="store_true", help="the fast mode of a New 3DS, as speedup = yes in FILE")
        p.add_argument("--strict", action="store_true", help="refuse what a console refuses, as strict = yes in FILE")
        p.add_argument("--times", metavar="NAMES", help="a console's times, as times = NAMES in FILE (wins over it)")
        if json_flag:
            p.add_argument("--json", action="store_true", help="print one JSON object instead of lines")
        p.set_defaults(json=False)
        return p

    verb("list", "one line per state: fresh or old, why, what it shows (no emulator, nothing written)")
    make = verb("make", "make the states that are not fresh, parents first")
    make.add_argument("names", nargs="*", metavar="NAME", help="only these states and the parents they need")
    make.add_argument("--force", action="store_true", help="make the named states although they are fresh")
    path = verb("path", "print the state file of NAME; exit 1 when it is old", json_flag=False)
    path.add_argument("name", metavar="NAME")


def _list(args: argparse.Namespace, lib: StateLibrary) -> int:
    rows = lib.status()
    gone = lib._not_in_file()
    if args.json:
        states = [_cli.to_jsonable(row) for row in rows]
        print(json.dumps({"ok": True, "exit_code": _cli.EXIT_OK, "states": states, "not_in_the_file": gone}))
    else:
        for row in rows:
            middle = "fresh" if row.fresh else f"old  {row.why}"
            print(f"{row.name}  {middle}  {row.shows}")
        for name in gone:
            print(f"{name}  not in the file")
    return _cli.EXIT_OK


def _line(lib: StateLibrary, made: MadeState) -> str:
    text = f"{made.name} {made.result}"
    if made.why:
        text += f"  {made.why}"
    if made.picture_changed:
        picture = next(row.picture for row in lib.status() if row.name == made.name)
        text += f" (picture changed: look at {picture})"
    return text


def _make(args: argparse.Namespace, lib: StateLibrary) -> int:
    lib._on_wait = lambda text: print(text, file=sys.stderr, flush=True)
    report = None if args.json else lambda made: print(_line(lib, made), flush=True)
    done = lib.make(args.names or None, force=args.force, report=report)
    ok = all(made.result in ("made", "fresh") for made in done)
    code = _cli.EXIT_OK if ok else _cli.EXIT_FAILED
    if args.json:
        states = [dataclasses.asdict(made) for made in done]
        print(json.dumps({"ok": ok, "exit_code": code, "states": states}))
    return code


def command_states(args: argparse.Namespace) -> int:
    """Run one ``states`` verb; returns the exit code (0; 1 for a state that failed or is old; 2; 13)."""
    try:
        lib = StateLibrary(args.file, app=args.app, folder=args.folder, model=args.model, speedup=args.speedup,
                           strict=args.strict, times=args.times)
        if args.verb == "list":
            return _list(args, lib)
        if args.verb == "make":
            return _make(args, lib)
        try:
            print(lib.path(args.name))
        except StateError as exc:
            print(exc, file=sys.stderr)
            return _cli.EXIT_FAILED
        return _cli.EXIT_OK
    except (LibAzaharError, OSError) as exc:
        return _cli._report_failure(args, exc, None)
