"""``python -m libazahar hot``: the ticks each function takes in a stretch of frames, saved and compared
(docs/USING.md)."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import _cli, _hot, _model, _pace, _paths
from .emulator import Emulator
from .errors import ArgumentError, LibAzaharError

__all__ = ["add_parser", "command_hot", "compare"]

SMALL = 0.005                       # a change under this part of a frame is summed, not listed
_SAME = (("format", "another file format"), ("times", "other --times"), ("model", "another console"),
         ("clock", "another clock"))


def add_parser(sub: Any) -> None:
    """Add ``hot`` to ``sub`` (the subparsers action of ``_cli.build_parser``)."""
    from ._library_cli import _VerbParser
    text = "which functions take the emulated time, and which of them a build made slower"
    parser = sub.add_parser("hot", help=text, description=f"{text}. {_hot.NOT_CONSOLE_TIME}")
    parser.__class__ = _VerbParser
    parser.add_argument("app", metavar="APP", help="the app to run")
    parser.add_argument("--elf", required=True, metavar="FILE", help="the app's ELF file: it names the functions")
    parser.add_argument("--skip", type=_cli._positive_int, metavar="N", help="frames run before the counting starts")
    parser.add_argument("--frames", type=_cli._positive_int, default=600, metavar="N", help="frames counted (default 600)")
    parser.add_argument("--script", type=Path, metavar="FILE", help="input of the counted frames (an --inputs script)")
    parser.add_argument("--rows", type=_cli._positive_int, default=20, metavar="N", help="lines of the table (default 20)")
    parser.add_argument("--save", metavar="FILE", help="write the numbers here (JSON)")
    parser.add_argument("--against", metavar="FILE", help="compare with numbers saved before; exit 1 when one is slower")
    parser.add_argument("--state", type=Path, metavar="P", help="boot from this savestate")
    parser.add_argument("--sd-seed", type=Path, metavar="DIR", help="a folder placed on the SD card")
    parser.add_argument("--model", choices=("old", "new"), help="the console, Old or New 3DS")
    parser.add_argument("--speedup", action="store_true", help="the fast mode of a New 3DS")
    parser.add_argument("--times", metavar="NAMES", help=f"a console's times, {_model.TIMES_HELP}")
    parser.set_defaults(json=False)


def _read(path: Path) -> Dict[str, Any]:
    """A file ``Hot.save`` wrote; ArgumentError for anything else."""
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        if not all(isinstance(row["function"], str) and isinstance(row["ticks"], int) for row in saved["rows"]):
            raise ValueError("a row is not a function and its ticks")
        if not isinstance(saved["frames"], int) or saved["frames"] < 1:
            raise ValueError("no frames were counted")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ArgumentError(f"cannot read the numbers in {path}: {exc}") from exc
    return saved


def _refuse_a_mix(old: Dict[str, Any], new: Dict[str, Any], path: str) -> None:
    for key, what in _SAME:
        if old.get(key) != new[key]:
            raise ArgumentError(f"{path} was measured with {what}: its numbers do not carry over. Run the old build "
                                "again with --save")


def _a_frame(saved: Dict[str, Any]) -> Dict[str, float]:
    """Each function's ticks a frame, its cores and threads added."""
    sums: Dict[str, int] = {}
    for row in saved["rows"]:
        sums[row["function"]] = sums.get(row["function"], 0) + row["ticks"]
    return {name: ticks / saved["frames"] for name, ticks in sums.items()}


def compare(old: Dict[str, Any], new: Dict[str, Any]) -> Tuple[str, bool]:
    """The changes in ticks a frame as text, the largest first, and whether a listed function got slower."""
    before, after = _a_frame(old), _a_frame(new)
    changes = {name: after.get(name, 0.0) - before.get(name, 0.0) for name in {*before, *after}}
    listed = sorted((name for name, change in changes.items() if abs(change) >= SMALL * _pace.TICKS_PER_FRAME),
                    key=lambda name: (-changes[name], name))
    width = max([16, *(len(name) for name in listed)])
    lines = [f"{'function':<{width}}  {'was':>13}  {'now':>13}  {'change':>14}"]
    for name in listed:
        mark = "  new" if name not in before else "  gone" if name not in after else ""
        lines.append(f"{name:<{width}}  {round(before.get(name, 0)):>13,}  {round(after.get(name, 0)):>13,}"
                     f"  {round(changes[name]):>+14,}{mark}")
    small = [change for name, change in changes.items() if name not in listed and change]
    if small:
        lines.append(f"smaller changes ({len(small)}): {round(sum(small)):+,} ticks a frame together")
    lines.append(_hot.NOT_CONSOLE_TIME)
    return "\n".join(lines), any(changes[name] > 0 for name in listed)


def command_hot(args: argparse.Namespace) -> int:
    """Run ``hot``; returns 0, 1 (a function got slower than in ``--against``) or the CLI's codes of an error."""
    say = lambda text: print(text, flush=True)                  # noqa: E731
    try:
        return _hot_of(args, say)
    except (LibAzaharError, OSError) as exc:
        return _cli._report_failure(args, exc, None)
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


def _boot_kwargs(args: argparse.Namespace) -> Dict[str, Any]:
    kwargs: Dict[str, Any] = {"elf": args.elf, "state": args.state, "sd_seed": args.sd_seed}
    if args.model is not None:
        kwargs["model"] = args.model
    if args.speedup:
        kwargs["speedup"] = True
    if args.times is not None:
        kwargs["times"] = args.times
    kwargs["after_end"] = "stay"            # an app that ends while counting leaves its counts to be read
    return kwargs


def _hot_of(args: argparse.Namespace, say: Callable[[str], None]) -> int:
    inputs = _cli.parse_script(args.script) if args.script else []
    old: Optional[Dict[str, Any]] = None if args.against is None else _read(Path(args.against))
    with tempfile.TemporaryDirectory(prefix="lazpy-hot-") as work:
        with Emulator(args.app, Path(work) / "work", **_boot_kwargs(args)) as emu:
            if args.skip:
                emu.run(args.skip)
            emu.hot.start()
            result = emu.run(args.frames, inputs=inputs)
            emu.hot.stop()
            now = emu.hot.saved()
            table = _hot.table_text(emu.hot.spots()[:args.rows])
    found: List[str] = [table]
    if result.stopped_by in ("app_ended", "app_crashed"):
        how = "ended" if result.stopped_by == "app_ended" else "crashed"
        found.append(f"the app {how} while the frames were counted: the table is of what ran before")
    worse = False
    if old is not None:
        _refuse_a_mix(old, now, args.against)
        text, worse = compare(old, now)
        found.append(f"against {args.against}:\n{text}")
    say("\n".join(found))
    if args.save is not None:
        _paths.write_whole(Path(args.save), json.dumps(now, indent=1).encode("utf-8"))
        say(f"saved: {args.save}")
    return _cli.EXIT_FAILED if worse else _cli.EXIT_OK
