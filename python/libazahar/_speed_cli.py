"""``python -m libazahar speed``: the work each state's scene needs, kept and compared (docs/USING.md)."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from . import _cli, _memuse, _model, _paths, _speed
from ._scene import Build
from .errors import ArgumentError, LibAzaharError, StateError
from .library import _SUMS, StateLibrary, _system

__all__ = ["add_parser", "command_speed"]

_SAME = (("core_sha256", "another core"), ("system", "another system"), ("model", "another console"),
         ("frames", "another --frames"), ("steps", "other --steps"))


def add_parser(sub: Any) -> None:
    """Add ``speed`` to ``sub`` (the subparsers action of ``_cli.build_parser``)."""
    from ._library_cli import _VerbParser
    text = "how much work each saved scene needs in the emulator, and whether a build needs more"
    parser = sub.add_parser("speed", help=text, description=f"{text}. {_speed.SENTENCE}")
    parser.__class__ = _VerbParser
    parser.add_argument("file", metavar="LIB.ini", help="a state library; its states are the scenes")
    parser.add_argument("names", nargs="*", metavar="STATE", help="only these states")
    parser.add_argument("--app", metavar="FILE", help="this build in place of the library's app")
    parser.add_argument("--elf", type=Path, metavar="PATH",
                        help="the ELF of the app that runs: adds the heap and linear memory used at the end of the piece")
    parser.add_argument("--frames", type=_cli._positive_int, default=600, metavar="N",
                        help="frames of a scene (default 600)")
    parser.add_argument("--steps", metavar="FILE", help="input played in each scene (default: none)")
    parser.add_argument("--pixels", action="store_true",
                        help="count the pixels filled too (core lazpy.14; takes longer)")
    parser.add_argument("--save", metavar="FILE", help="write the numbers here (JSON)")
    parser.add_argument("--against", metavar="FILE", help="compare with numbers saved before; exit 1 when more")
    parser.add_argument("--limit", type=float, default=_speed.LIMIT, metavar="P", help="percent (default 5)")
    parser.add_argument("--model", choices=("old", "new"), help="the console, Old or New 3DS")
    parser.add_argument("--speedup", action="store_true",
                        help="the fast mode of a New 3DS (also speedup = yes in the library)")
    parser.add_argument("--strict", action="store_true", help="refuse what a console refuses (also strict = yes)")
    parser.add_argument("--times", metavar="NAMES", help=f"a console's times, {_model.TIMES_HELP} (also times = in the library)")
    parser.set_defaults(json=False)


def _read(path: Path, now: Dict[str, Any]) -> Dict[str, Any]:
    """The saved numbers, refused when they were measured otherwise."""
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        scenes = saved["scenes"]
        assert isinstance(scenes, dict)
    except (OSError, ValueError, KeyError, TypeError, AssertionError) as exc:
        raise ArgumentError(f"cannot read the numbers in {path}") from exc
    for key, what in _SAME:
        if saved.get(key) != now[key]:
            raise ArgumentError(f"{path} was measured with {what}: its numbers do not carry over. Run the old build "
                                f"again with --save")
    if saved.get("speedup", False) != now.get("speedup", False):        # no key: saved without the fast mode
        raise ArgumentError(f"{path} was measured with another speedup: its numbers do not carry over. Run the old "
                            "build again with --save")
    for key in ("strict", "times"):                                    # no key: saved without it
        if saved.get(key) != now.get(key):
            raise ArgumentError(f"{path} was measured with another {key}: its numbers do not carry over. Run the old "
                                "build again with --save")
    return saved


def command_speed(args: argparse.Namespace) -> int:
    """Run ``speed``; returns 0, 1 (a scene needs more than in ``--against``, or cannot be told from it) or the CLI's codes of an error."""
    say = lambda text: print(text, flush=True)                  # noqa: E731
    try:
        return _speed_of(args, say)
    except (LibAzaharError, OSError) as exc:
        return _cli._report_failure(args, exc, None)
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


def _speed_of(args: argparse.Namespace, say: Any) -> int:
    if not args.limit >= 0:                         # nan would never warn
        raise ArgumentError("--limit is a percent, 0 or more")
    file = Path(args.file)
    beside = file.parent / f"{file.stem}-speed"
    # another build gets states of its own: the library's are not made again under the user's feet
    strict, times = getattr(args, "strict", False), getattr(args, "times", None)
    own = ("-speedup" if args.speedup else "") + ("-strict" if strict else "") \
        + "".join(f"-{name}" for name in _model.times_of(times))
    states = beside / f"states{own}"                                # never over the library's own
    lib = StateLibrary(args.file, app=args.app, folder=states if args.app or own else None,
                       model=args.model, speedup=args.speedup, strict=strict, times=times)
    steps, frames, until = ("", args.frames, None) if args.steps is None \
        else _speed.read_steps(Path(args.steps), args.frames)
    now: Dict[str, Any] = {"note": _speed.SENTENCE, "system": _system(), "model": lib.model, "speedup": lib.speedup,
                           "core_sha256": _SUMS.sha(_paths.core_path()), "app": lib.app.name,
                           "frames": frames, "steps": hashlib.sha256(steps.encode()).hexdigest(), "scenes": {}}
    now.update({key: value for key, value in (("strict", getattr(lib, "strict", False) or None),
                                              ("times", getattr(lib, "times", None))) if value is not None})
    saved: Optional[Dict[str, Any]] = None if args.against is None else _read(Path(args.against), now)
    names = args.names or [row.name for row in lib.status()]
    failed = _speed.make_states(lib, names, say)
    if failed:
        raise StateError("; ".join(f"state {name} could not be made: {why}" for name, why in failed.items()))
    now["app_sha256"] = _SUMS.sha(lib.app)
    say(_speed.SENTENCE)
    worse, cut, flat, no_memory = [], [], [], []
    beside.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="work-", dir=beside))       # two runs on one library do not share it
    try:
        elf = getattr(args, "elf", None)
        memory = {} if elf is None else {"elf": elf}
        with Build(lib, work, **memory) as build:
            for name in names:
                scene, found, noise = _speed.measure(build, name, steps, frames, until=until, count=True,
                                                     pixels=getattr(args, "pixels", False),
                                                     **({"memory": True} if memory else {}))
                if scene.ended:
                    raise StateError(f"scene {name}: the app stopped ({scene.ended})")
                now["scenes"][name] = dict(found, noise=noise)
                if memory and getattr(scene, "memory", None) is None:   # a stand-in scene of a test may have none
                    no_memory.append(name)
                old = None if saved is None else saved["scenes"].get(name)
                say(f"{name}: {_speed.line(found, old)}")
                say(f"  {_speed.limit_line(noise, args.limit)}")
                if old is not None:
                    keys = _speed.more(old, found, old.get("noise", {}), noise, args.limit)
                    if keys:
                        worse.append(name)
                        say(f"  MORE in {name}: {_speed.names_of(keys)}")
                        if set(keys) & set(_speed.NEW_PICTURES):
                            say(f"  {_speed.FEWER_PICTURES}")
                    elif found.get("cut") or old.get("cut"):
                        cut.append(name)
                    if not found.get("draws") and not old.get("draws"):
                        flat.append(name)
                    unjudged = _speed.not_judged(old, found)
                    if unjudged:
                        say(f"  not judged: {_speed.names_of(unjudged)} in {name}")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if no_memory:
        say(f"no memory figures in {', '.join(no_memory)}: a name is missing from the ELF or the app's memory could "
            f"not be read; {_memuse.WRONG_ELF}")
    if saved is not None:
        missing = [name for name in names if name not in saved["scenes"]]
        if missing:
            say(f"not in {args.against}, not compared: {', '.join(missing)}")
        unrun = [name for name in saved["scenes"] if name not in names]
        if unrun:
            say(f"in {args.against}, not run now: {', '.join(unrun)}")
        say(f"{len(worse)} of {len(names) - len(missing)} scene(s) need more")
        if flat:
            say(f"{len(flat)} scene(s) have no draws to compare: {', '.join(flat)}")
        if cut:
            say(f"cannot tell for {', '.join(cut)}: the draw list was full, so a rise may be hidden")
    if args.save is not None:
        part = Path(f"{args.save}.part")
        part.write_text(json.dumps(now, indent=1), encoding="utf-8")
        part.replace(args.save)
        say(f"saved: {args.save}")
    return _cli.EXIT_FAILED if worse or cut else _cli.EXIT_OK
